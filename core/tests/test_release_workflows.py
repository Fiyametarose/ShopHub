import pytest
from unittest.mock import patch
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client, override_settings
from io import StringIO

from core.models import Item, Order, OrderItem, UserProfile


pytestmark = pytest.mark.django_db


@pytest.fixture
def buyer():
    user = User.objects.create_user(username='release-buyer', password='test-password')
    profile = UserProfile.objects.get(user=user)
    profile.user_type = 'buyer'
    profile.save()
    return user


@pytest.fixture
def seller():
    user = User.objects.create_user(username='release-seller', password='test-password')
    profile = UserProfile.objects.get(user=user)
    profile.user_type = 'seller'
    profile.save()
    return user


@pytest.fixture
def product(seller):
    return Item.objects.create(
        title='Demo Product',
        price=25,
        discount_price=None,
        category='S',
        label='P',
        slug='demo-product',
        description='Demonstration catalogue item',
        stock=3,
        is_active=True,
        seller=seller,
    )


def test_buyer_cart_add_update_and_remove(buyer, product):
    client = Client()
    client.login(username='release-buyer', password='test-password')

    assert client.get(product.get_add_to_cart_url()).status_code == 405
    assert client.post(product.get_add_to_cart_url()).status_code == 302
    order = Order.objects.get(user=buyer, ordered=False)
    item = OrderItem.objects.get(user=buyer, item=product, ordered=False)
    assert item.quantity == 1
    assert order.items.filter(pk=item.pk).exists()

    assert client.post(product.get_add_to_cart_url()).status_code == 302
    item.refresh_from_db()
    assert item.quantity == 2

    assert client.post(product.get_remove_from_cart_url()).status_code == 302
    assert not OrderItem.objects.filter(user=buyer, item=product, ordered=False).exists()


def test_inactive_product_cannot_be_added(buyer, product):
    product.is_active = False
    product.save()
    client = Client()
    client.login(username='release-buyer', password='test-password')

    assert client.post(product.get_add_to_cart_url()).status_code == 404
    assert not Order.objects.filter(user=buyer, ordered=False).exists()


def test_seller_can_manage_only_owned_product(seller, buyer, product):
    client = Client()
    client.login(username='release-seller', password='test-password')

    assert client.get(f'/seller/products/toggle/{product.slug}/').status_code == 405
    response = client.post(f'/seller/products/toggle/{product.slug}/')
    assert response.status_code == 302
    product.refresh_from_db()
    assert not product.is_active

    response = client.post(
        f'/seller/products/stock/{product.slug}/',
        {'action': 'set', 'amount': '9'},
    )
    assert response.status_code == 302
    product.refresh_from_db()
    assert product.stock == 9

    other = User.objects.create_user(username='other-seller', password='test-password')
    other_profile = UserProfile.objects.get(user=other)
    other_profile.user_type = 'seller'
    other_profile.save()
    other_product = Item.objects.create(
        title='Other Product', price=10, category='S', label='P',
        slug='other-product', description='Other seller item',
        stock=1, seller=other,
    )

    assert client.get(f'/seller/products/edit/{other_product.slug}/').status_code == 404


def test_buyer_and_anonymous_permissions(buyer, product):
    client = Client()
    assert client.get('/checkout/').status_code == 302

    client.login(username='release-buyer', password='test-password')
    assert client.get('/seller/dashboard/').status_code == 302


def test_cart_post_requires_csrf_token(buyer, product):
    client = Client(enforce_csrf_checks=True)
    client.login(username='release-buyer', password='test-password')
    page = client.get(product.get_absolute_url())
    assert page.status_code == 200
    assert b'csrfmiddlewaretoken' in page.content

    url = product.get_add_to_cart_url()
    assert client.post(url).status_code == 403
    csrf_token = client.cookies['csrftoken'].value
    assert client.post(url, HTTP_X_CSRFTOKEN=csrf_token).status_code == 302


def test_invalid_refund_form_is_rendered(buyer):
    client = Client()
    client.login(username='release-buyer', password='test-password')

    response = client.post('/request-refund/', {})
    assert response.status_code == 200
    assert response.context['form'].errors


def test_invalid_coupon_form_redirects_with_feedback(buyer):
    client = Client()
    client.login(username='release-buyer', password='test-password')

    response = client.post('/add-coupon/', {})
    assert response.status_code == 302
    assert response.url == '/order-summary/'
    assert list(response.wsgi_request._messages)[0].message == 'Please enter a valid coupon code.'


def test_public_demo_allows_catalog_reads_but_blocks_accounts_and_writes(buyer, product):
    client = Client()

    with override_settings(SHOPHUB_DEMO_MODE=True):
        home = client.get('/')
        assert home.status_code == 200
        assert b'Read-only browsing' in home.content
        assert b'Create Free Account' not in home.content

        product_page = client.get(product.get_absolute_url())
        assert product_page.status_code == 200
        assert b'Read-only catalog preview' in product_page.content
        assert b'Sign In to Buy' not in product_page.content

        for path in (
            '/accounts/signup/',
            '/checkout/',
            '/order-summary/',
            '/payment/stripe/',
            '/seller/dashboard/',
        ):
            assert client.get(path).status_code == 403

        with patch('core.views.stripe.Charge.create') as stripe_charge:
            assert client.post('/payment/stripe/').status_code == 403
            stripe_charge.assert_not_called()

        assert client.post(product.get_add_to_cart_url()).status_code == 403

    assert not Order.objects.filter(user=buyer, ordered=False).exists()


@pytest.mark.parametrize(
    'command_name',
    ('populate_dummy_data', 'populate_vendor_data'),
)
def test_seed_commands_do_not_print_demo_credentials_or_card_details(
    command_name, tmp_path, settings
):
    settings.MEDIA_ROOT = str(tmp_path)
    output = StringIO()

    call_command(command_name, stdout=output)

    text = output.getvalue().lower()
    assert 'password:' not in text
    assert 'demo123' not in text
    assert 'buyer123' not in text
    assert '4242 4242 4242 4242' not in text
    assert all(not user.has_usable_password() for user in User.objects.all())
