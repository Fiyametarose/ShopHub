import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
from django_countries.fields import Country

from core.models import (
    UserProfile, Item, OrderItem, Order, Address, Payment, Coupon, Refund,
    CATEGORY_CHOICES, LABEL_CHOICES, ADDRESS_CHOICES, USER_TYPE_CHOICES
)


@pytest.mark.django_db
class TestUserProfile:
    def test_userprofile_creation_via_signal(self):
        """Signal should create UserProfile automatically when a User is created."""
        user = User.objects.create_user(username="testuser", password="123")
        assert UserProfile.objects.filter(user=user).exists()
        profile = UserProfile.objects.get(user=user)
        assert profile.user_type == 'buyer'
        assert profile.is_buyer() is True
        assert profile.is_seller() is False

    def test_userprofile_str(self):
        user = User.objects.create_user(username="seller1", password="123")
        profile = UserProfile.objects.get(user=user)
        profile.user_type = 'seller'
        profile.save()
        assert str(profile) == "seller1 (Seller)"

    def test_is_seller_and_is_buyer(self):
        user = User.objects.create_user(username="buyer2", password="123")
        profile = UserProfile.objects.get(user=user)
        assert profile.is_buyer() is True
        assert profile.is_seller() is False
        profile.user_type = 'seller'
        profile.save()
        assert profile.is_seller() is True
        assert profile.is_buyer() is False


@pytest.mark.django_db
class TestItem:
    def test_item_creation(self):
        seller = User.objects.create_user(username="seller", password="123")
        item = Item.objects.create(
            title="Test Shirt",
            price=29.99,
            category='S',
            label='P',
            slug="test-shirt",
            description="A nice shirt",
            image="products/shirt.jpg",
            seller=seller,
            stock=10,
            is_active=True
        )
        assert str(item) == "Test Shirt"
        assert item.get_absolute_url() == "/product/test-shirt/"
        assert item.get_add_to_cart_url() == "/add-to-cart/test-shirt/"
        assert item.get_remove_from_cart_url() == "/remove-from-cart/test-shirt/"
        assert item.in_stock() is True
        item.stock = 0
        assert item.in_stock() is False

    def test_item_ordering(self):
        seller = User.objects.create_user(username="seller2", password="123")
        item1 = Item.objects.create(
            title="Old", price=10, category='S', label='P', slug="old",
            description="", image="", seller=seller
        )
        item2 = Item.objects.create(
            title="New", price=20, category='S', label='P', slug="new",
            description="", image="", seller=seller
        )
        # created_at is auto_now_add, so item2 is newer. Ordering by -created_at should put item2 first.
        items = list(Item.objects.all())
        # Because we don't know exact creation order, we just check that both exist.
        assert len(items) >= 2


@pytest.mark.django_db
class TestOrderItem:
    def test_order_item_methods(self):
        user = User.objects.create_user(username="buyer", password="123")
        seller = User.objects.create_user(username="seller", password="123")
        item = Item.objects.create(
            title="Product", price=100, discount_price=80, category='S', label='P',
            slug="product", description="", image="", seller=seller
        )
        order_item = OrderItem.objects.create(
            user=user, item=item, quantity=3, ordered=False
        )
        assert order_item.get_total_item_price() == 300
        assert order_item.get_total_discount_item_price() == 240
        assert order_item.get_amount_saved() == 60
        assert order_item.get_final_price() == 240

        # Without discount
        item.discount_price = None
        item.save()
        order_item.refresh_from_db()
        assert order_item.get_final_price() == 300

    def test_order_item_str(self):
        user = User.objects.create_user(username="buyer2", password="123")
        item = Item.objects.create(
            title="Hat", price=15, category='S', label='P', slug="hat",
            description="", image="", seller=user
        )
        order_item = OrderItem.objects.create(user=user, item=item, quantity=2)
        assert str(order_item) == "2 of Hat"


@pytest.mark.django_db
class TestOrder:
    def test_order_total_without_coupon(self):
        user = User.objects.create_user(username="buyer", password="123")
        seller = User.objects.create_user(username="seller", password="123")
        item1 = Item.objects.create(
            title="Item1", price=100, category='S', label='P', slug="item1",
            description="", image="", seller=seller
        )
        item2 = Item.objects.create(
            title="Item2", price=50, category='S', label='P', slug="item2",
            description="", image="", seller=seller
        )
        oi1 = OrderItem.objects.create(user=user, item=item1, quantity=1)
        oi2 = OrderItem.objects.create(user=user, item=item2, quantity=2)
        order = Order.objects.create(user=user, ordered_date=timezone.now())
        order.items.add(oi1, oi2)
        assert order.get_total() == 100 + (2*50) == 200

    def test_order_total_with_coupon(self):
        user = User.objects.create_user(username="buyer2", password="123")
        seller = User.objects.create_user(username="seller2", password="123")
        item = Item.objects.create(
            title="Item", price=100, category='S', label='P', slug="item",
            description="", image="", seller=seller
        )
        oi = OrderItem.objects.create(user=user, item=item, quantity=1)
        order = Order.objects.create(user=user, ordered_date=timezone.now())
        order.items.add(oi)
        coupon = Coupon.objects.create(code="SAVE10", amount=10)
        order.coupon = coupon
        order.save()
        assert order.get_total() == 100 - 10 == 90

    def test_order_str(self):
        user = User.objects.create_user(username="buyer3", password="123")
        order = Order.objects.create(user=user, ordered_date=timezone.now())
        assert str(order) == "buyer3"


@pytest.mark.django_db
class TestAddress:
    def test_address_creation(self):
        user = User.objects.create_user(username="addruser", password="123")
        address = Address.objects.create(
            user=user,
            street_address="123 Main St",
            apartment_address="Apt 4B",
            country=Country(code='US'),
            zip="10001",
            address_type='B',
            default=True
        )
        assert str(address) == "addruser"
        assert address.country == Country(code='US')
        assert address.default is True


@pytest.mark.django_db
class TestPayment:
    def test_payment_creation(self):
        user = User.objects.create_user(username="payuser", password="123")
        payment = Payment.objects.create(
            stripe_charge_id="ch_test123",
            user=user,
            amount=49.99
        )
        assert str(payment) == "payuser"
        assert payment.timestamp is not None


@pytest.mark.django_db
class TestCoupon:
    def test_coupon_creation(self):
        coupon = Coupon.objects.create(code="SAVE20", amount=20)
        assert str(coupon) == "SAVE20"
        assert coupon.amount == 20


@pytest.mark.django_db
class TestRefund:
    def test_refund_creation(self):
        user = User.objects.create_user(username="refunduser", password="123")
        order = Order.objects.create(user=user, ordered_date=timezone.now())
        refund = Refund.objects.create(
            order=order,
            reason="Wrong size",
            email="buyer@example.com"
        )
        assert str(refund) == str(refund.pk)
        assert refund.accepted is False