import pytest
from django.test import Client
from django.contrib.auth.models import User
from django.utils import timezone
from django.utils.text import slugify
from django.contrib.messages import get_messages

from core.models import Item, Order, OrderItem, UserProfile, Refund
from core.forms_enhanced import ProductForm


@pytest.mark.django_db
class TestSellerViews:
    def setup_method(self):
        self.client = Client()

        # Get valid choices from ProductForm
        form = ProductForm()
        self.valid_category = list(form.fields['category'].choices)[0][0]
        self.valid_label = list(form.fields['label'].choices)[0][0]

        # Create seller user
        self.seller = User.objects.create_user(username="seller", password="123")
        profile = UserProfile.objects.get(user=self.seller)
        profile.user_type = "seller"
        profile.store_name = "Test Store"
        profile.save()

        # Create buyer user
        self.buyer = User.objects.create_user(username="buyer", password="123")
        buyer_profile = UserProfile.objects.get(user=self.buyer)
        buyer_profile.user_type = "buyer"
        buyer_profile.save()

        now = timezone.now()
        self.item1 = Item.objects.create(
            title="Seller Product 1", price=100, slug="seller-product-1", stock=10,
            is_active=True, seller=self.seller, created_at=now - timezone.timedelta(hours=1),
            category=self.valid_category, label=self.valid_label
        )
        self.item2 = Item.objects.create(
            title="Seller Product 2", price=50, slug="seller-product-2", stock=0,
            is_active=False, seller=self.seller, created_at=now,
            category=self.valid_category, label=self.valid_label
        )

        # Create a completed order containing seller's items
        self.order = Order.objects.create(
            user=self.buyer, ordered=True, ordered_date=now, ref_code="TEST123"
        )
        self.oi1 = OrderItem.objects.create(
            user=self.buyer, item=self.item1, ordered=True, quantity=2
        )
        self.oi2 = OrderItem.objects.create(
            user=self.buyer, item=self.item2, ordered=True, quantity=1
        )
        self.order.items.add(self.oi1, self.oi2)

        # Incomplete order (should not appear in seller orders)
        self.incomplete_order = Order.objects.create(
            user=self.buyer, ordered=False, ordered_date=now
        )
        self.incomplete_oi = OrderItem.objects.create(
            user=self.buyer, item=self.item1, ordered=False, quantity=1
        )
        self.incomplete_order.items.add(self.incomplete_oi)

    def login_seller(self):
        self.client.login(username="seller", password="123")

    def login_buyer(self):
        self.client.login(username="buyer", password="123")

    # --------------------------------------------------------------------------
    # seller_dashboard
    # --------------------------------------------------------------------------
    def test_seller_dashboard_access_denied_for_buyer(self):
        self.login_buyer()
        response = self.client.get("/seller/dashboard/")
        assert response.status_code == 302

    def test_seller_dashboard_success(self):
        self.login_seller()
        response = self.client.get("/seller/dashboard/")
        assert response.status_code == 200
        assert response.context['total_products'] == 2
        assert response.context['active_products'] == 1
        assert response.context['out_of_stock'] == 1
        assert response.context['total_sales'] == 250
        assert response.context['total_orders'] == 1
        assert response.context['monthly_revenue'] == 250
        assert response.context['monthly_orders'] == 1
        assert len(response.context['recent_products']) == 2
        assert len(response.context['recent_orders']) == 1

    # --------------------------------------------------------------------------
    # seller_products
    # --------------------------------------------------------------------------
    def test_seller_products_access_denied_for_buyer(self):
        self.login_buyer()
        response = self.client.get("/seller/products/")
        assert response.status_code == 302

    def test_seller_products_list(self):
        self.login_seller()
        response = self.client.get("/seller/products/")
        assert response.status_code == 200
        products = response.context['products']
        assert len(products) == 2
        titles = [p.title for p in products]
        assert "Seller Product 1" in titles
        assert "Seller Product 2" in titles

    # --------------------------------------------------------------------------
    # seller_add_product
    # --------------------------------------------------------------------------
    def test_seller_add_product_get(self):
        self.login_seller()
        response = self.client.get("/seller/products/add/")
        assert response.status_code == 200
        assert 'form' in response.context

    def test_seller_add_product_post_valid(self):
        self.login_seller()
        title = "New Product"
        slug = slugify(title)
        data = {
            'title': title,
            'slug': slug,
            'price': '99.99',
            'stock': '5',
            'is_active': 'on',
            'description': 'A great product',
            'category': self.valid_category,
            'label': self.valid_label,
        }
        response = self.client.post("/seller/products/add/", data, follow=True)
        assert response.status_code == 200
        messages = list(get_messages(response.wsgi_request))
        assert any('added successfully' in str(m) for m in messages)
        product = Item.objects.filter(seller=self.seller, title=title).first()
        assert product is not None
        assert float(product.price) == 99.99

    def test_seller_add_product_post_invalid(self):
        self.login_seller()
        response = self.client.post("/seller/products/add/", {'title': ''})
        assert response.status_code == 200
        assert response.context['form'].errors

    # --------------------------------------------------------------------------
    # seller_edit_product
    # --------------------------------------------------------------------------
    def test_seller_edit_product_get(self):
        self.login_seller()
        response = self.client.get(f"/seller/products/edit/{self.item1.slug}/")
        assert response.status_code == 200
        assert response.context['product'] == self.item1

    def test_seller_edit_product_post_valid(self):
        self.login_seller()
        data = {
            'title': 'Updated Title',
            'slug': self.item1.slug,
            'price': '150',
            'stock': '20',
            'is_active': 'on',
            'description': 'Updated description',
            'category': self.item1.category,
            'label': self.item1.label,
        }
        response = self.client.post(f"/seller/products/edit/{self.item1.slug}/", data, follow=True)
        assert response.status_code == 200
        messages = list(get_messages(response.wsgi_request))
        assert any('updated' in str(m) for m in messages)
        self.item1.refresh_from_db()
        assert self.item1.title == 'Updated Title'
        assert self.item1.price == 150

    def test_seller_edit_product_post_invalid(self):
        self.login_seller()
        response = self.client.post(f"/seller/products/edit/{self.item1.slug}/", {'title': ''})
        assert response.status_code == 200
        assert response.context['form'].errors

    def test_seller_edit_product_not_owned(self):
        other_seller = User.objects.create_user(username="other", password="123")
        other_profile = UserProfile.objects.get(user=other_seller)
        other_profile.user_type = "seller"
        other_profile.save()
        other_item = Item.objects.create(
            title="Other", price=10, slug="other", seller=other_seller,
            category=self.valid_category, label=self.valid_label
        )
        self.login_seller()
        response = self.client.get(f"/seller/products/edit/{other_item.slug}/")
        assert response.status_code == 404

    # --------------------------------------------------------------------------
    # seller_delete_product
    # --------------------------------------------------------------------------
    def test_seller_delete_product_get(self):
        self.login_seller()
        response = self.client.get(f"/seller/products/delete/{self.item1.slug}/")
        assert response.status_code == 200
        assert response.context['product'] == self.item1

    def test_seller_delete_product_post(self):
        self.login_seller()
        response = self.client.post(f"/seller/products/delete/{self.item1.slug}/", follow=True)
        assert response.status_code == 200
        messages = list(get_messages(response.wsgi_request))
        assert any('deleted' in str(m) for m in messages)
        assert not Item.objects.filter(id=self.item1.id).exists()

    def test_seller_delete_product_not_owned(self):
        other_seller = User.objects.create_user(username="other2", password="123")
        other_profile = UserProfile.objects.get(user=other_seller)
        other_profile.user_type = "seller"
        other_profile.save()
        other_item = Item.objects.create(
            title="Other2", price=10, slug="other2", seller=other_seller,
            category=self.valid_category, label=self.valid_label
        )
        self.login_seller()
        response = self.client.get(f"/seller/products/delete/{other_item.slug}/")
        assert response.status_code == 404

    # --------------------------------------------------------------------------
    # seller_toggle_product
    # --------------------------------------------------------------------------
    def test_seller_toggle_product(self):
        self.login_seller()
        assert self.item1.is_active is True
        response = self.client.post(f"/seller/products/toggle/{self.item1.slug}/", follow=True)
        assert response.status_code == 200
        messages = list(get_messages(response.wsgi_request))
        assert any('deactivated' in str(m) for m in messages)
        self.item1.refresh_from_db()
        assert self.item1.is_active is False

        response = self.client.post(f"/seller/products/toggle/{self.item1.slug}/", follow=True)
        messages = list(get_messages(response.wsgi_request))
        assert any('activated' in str(m) for m in messages)
        self.item1.refresh_from_db()
        assert self.item1.is_active is True

    def test_seller_toggle_product_not_owned(self):
        other_seller = User.objects.create_user(username="other3", password="123")
        other_profile = UserProfile.objects.get(user=other_seller)
        other_profile.user_type = "seller"
        other_profile.save()
        other_item = Item.objects.create(
            title="Other3", price=10, slug="other3", seller=other_seller,
            category=self.valid_category, label=self.valid_label
        )
        self.login_seller()
        response = self.client.post(f"/seller/products/toggle/{other_item.slug}/")
        assert response.status_code == 404

    # --------------------------------------------------------------------------
    # seller_orders
    # --------------------------------------------------------------------------
    def test_seller_orders_access_denied_for_buyer(self):
        self.login_buyer()
        response = self.client.get("/seller/orders/")
        assert response.status_code == 302

    def test_seller_orders_success(self):
        self.login_seller()
        response = self.client.get("/seller/orders/")
        assert response.status_code == 200
        orders_with_items = response.context['orders_with_items']
        assert len(orders_with_items) == 1
        order_data = orders_with_items[0]
        assert order_data['order'] == self.order
        assert len(order_data['items']) == 2
        assert order_data['revenue'] == 250

    # --------------------------------------------------------------------------
    # seller_update_stock
    # --------------------------------------------------------------------------
    def test_seller_update_stock_increase(self):
        self.login_seller()
        response = self.client.post(f"/seller/products/stock/{self.item1.slug}/", {'action': 'increase', 'amount': '5'}, follow=True)
        assert response.status_code == 200
        messages = list(get_messages(response.wsgi_request))
        assert any('Stock updated' in str(m) for m in messages)
        self.item1.refresh_from_db()
        assert self.item1.stock == 15

    def test_seller_update_stock_decrease(self):
        self.login_seller()
        response = self.client.post(f"/seller/products/stock/{self.item1.slug}/", {'action': 'decrease', 'amount': '3'}, follow=True)
        assert response.status_code == 200
        self.item1.refresh_from_db()
        assert self.item1.stock == 7

    def test_seller_update_stock_set(self):
        self.login_seller()
        response = self.client.post(f"/seller/products/stock/{self.item1.slug}/", {'action': 'set', 'amount': '42'}, follow=True)
        assert response.status_code == 200
        self.item1.refresh_from_db()
        assert self.item1.stock == 42

    def test_seller_update_stock_invalid_amount(self):
        self.login_seller()
        response = self.client.post(f"/seller/products/stock/{self.item1.slug}/", {'action': 'increase', 'amount': 'abc'}, follow=True)
        assert response.status_code == 200
        self.item1.refresh_from_db()
        assert self.item1.stock == 11

    def test_seller_update_stock_not_owned(self):
        other_seller = User.objects.create_user(username="other4", password="123")
        other_profile = UserProfile.objects.get(user=other_seller)
        other_profile.user_type = "seller"
        other_profile.save()
        other_item = Item.objects.create(
            title="Other4", price=10, slug="other4", seller=other_seller,
            category=self.valid_category, label=self.valid_label
        )
        self.login_seller()
        response = self.client.post(f"/seller/products/stock/{other_item.slug}/", {'action': 'increase', 'amount': '1'})
        assert response.status_code == 404

    def test_require_seller_creates_profile_on_missing(self):
        new_user = User.objects.create_user(username="noprofile", password="123")
        UserProfile.objects.filter(user=new_user).delete()
        self.client.login(username="noprofile", password="123")
        response = self.client.get("/seller/dashboard/")
        assert response.status_code == 302
        assert UserProfile.objects.filter(user=new_user).exists()

    # --------------------------------------------------------------------------
    # seller_refunds
    # --------------------------------------------------------------------------
    def test_seller_refunds_with_requests(self):
        self.login_seller()
        refund = Refund.objects.create(
            order=self.order,
            reason="Damaged product",
            email=self.buyer.email
        )
        response = self.client.get("/seller/refunds/")
        assert response.status_code == 200
        assert len(response.context['refunds']) == 1
        assert response.context['refunds'][0] == refund

        # --------------------------------------------------------------------------
        # seller_refund_action
        # --------------------------------------------------------------------------
      
    def test_seller_refund_action_approve(self):
        self.login_seller()
        # Create a new order with only one item from this seller (to avoid duplicate rows)
        single_item_order = Order.objects.create(
            user=self.buyer, ordered=True, ordered_date=timezone.now(), ref_code="SINGLE1"
        )
        single_oi = OrderItem.objects.create(
            user=self.buyer, item=self.item1, ordered=True, quantity=2
        )
        single_item_order.items.add(single_oi)
        
        refund = Refund.objects.create(
            order=single_item_order,
            reason="Wrong size",
            email=self.buyer.email
        )
        response = self.client.post(
            f"/seller/refunds/{refund.pk}/action/",
            {'action': 'approve'},
            follow=True
        )
        assert response.status_code == 200
        messages = list(get_messages(response.wsgi_request))
        assert any('approved' in str(m).lower() for m in messages)
        refund.refresh_from_db()
        assert refund.accepted is True
        single_item_order.refresh_from_db()
        assert single_item_order.refund_granted is True
        assert single_item_order.refund_requested is False
        self.item1.refresh_from_db()
        assert self.item1.stock == 12  # 10 + 2

    def test_seller_refund_action_decline(self):
        self.login_seller()
        single_item_order = Order.objects.create(
            user=self.buyer, ordered=True, ordered_date=timezone.now(), ref_code="SINGLE2"
        )
        single_oi = OrderItem.objects.create(
            user=self.buyer, item=self.item1, ordered=True, quantity=1
        )
        single_item_order.items.add(single_oi)
        
        refund = Refund.objects.create(
            order=single_item_order,
            reason="Not satisfied",
            email=self.buyer.email
        )
        response = self.client.post(
            f"/seller/refunds/{refund.pk}/action/",
            {'action': 'decline'},
            follow=True
        )
        assert response.status_code == 200
        messages = list(get_messages(response.wsgi_request))
        assert any('declined' in str(m).lower() for m in messages)
        refund.refresh_from_db()
        assert refund.accepted is False
        single_item_order.refresh_from_db()
        assert single_item_order.refund_requested is False
        self.item1.refresh_from_db()
        assert self.item1.stock == 10  # unchanged

    def test_seller_refund_action_not_owned(self):
        other_seller = User.objects.create_user(username="other_seller", password="123")
        other_profile = UserProfile.objects.get(user=other_seller)
        other_profile.user_type = "seller"
        other_profile.save()
        other_item = Item.objects.create(
            title="Other Product", price=200, slug="other-product", stock=5,
            seller=other_seller, category=self.valid_category, label=self.valid_label
        )
        other_order = Order.objects.create(
            user=self.buyer, ordered=True, ordered_date=timezone.now(), ref_code="OTHER"
        )
        other_oi = OrderItem.objects.create(
            user=self.buyer, item=other_item, ordered=True, quantity=1
        )
        other_order.items.add(other_oi)
        refund = Refund.objects.create(
            order=other_order, reason="Faulty", email=self.buyer.email
        )
        self.login_seller()
        response = self.client.post(f"/seller/refunds/{refund.pk}/action/", {'action': 'approve'})
        assert response.status_code == 404

    def test_seller_refund_action_invalid_method(self):
        self.login_seller()
        single_item_order = Order.objects.create(
            user=self.buyer, ordered=True, ordered_date=timezone.now(), ref_code="SINGLE3"
        )
        single_oi = OrderItem.objects.create(
            user=self.buyer, item=self.item1, ordered=True, quantity=1
        )
        single_item_order.items.add(single_oi)
        refund = Refund.objects.create(
            order=single_item_order, reason="Test", email=self.buyer.email
        )
        response = self.client.get(f"/seller/refunds/{refund.pk}/action/")
        assert response.status_code == 302
        assert response.url == "/seller/refunds/"

    # --------------------------------------------------------------------------
    # seller_update_order_status (fixed to use a single-item order)
    # --------------------------------------------------------------------------
    def test_seller_update_order_status_access_denied_for_buyer(self):
        self.login_buyer()
        # Create a single-item order for the status test
        single_order = Order.objects.create(
            user=self.buyer, ordered=True, ordered_date=timezone.now(), ref_code="STATUS1"
        )
        single_oi = OrderItem.objects.create(
            user=self.buyer, item=self.item1, ordered=True, quantity=1
        )
        single_order.items.add(single_oi)
        response = self.client.post(f"/seller/orders/{single_order.pk}/status/", {'status': 'shipped'})
        assert response.status_code == 302

    def test_seller_update_order_status_valid(self):
        self.login_seller()
        single_order = Order.objects.create(
            user=self.buyer, ordered=True, ordered_date=timezone.now(), ref_code="STATUS2"
        )
        single_oi = OrderItem.objects.create(
            user=self.buyer, item=self.item1, ordered=True, quantity=1
        )
        single_order.items.add(single_oi)
        
        assert single_order.order_status == 'processing'
        assert single_order.being_delivered is False
        assert single_order.received is False

        response = self.client.post(
            f"/seller/orders/{single_order.pk}/status/",
            {'status': 'shipped'},
            follow=True
        )
        assert response.status_code == 200
        messages = list(get_messages(response.wsgi_request))
        assert any('updated' in str(m).lower() for m in messages)
        single_order.refresh_from_db()
        assert single_order.order_status == 'shipped'
        assert single_order.being_delivered is True
        assert single_order.received is False

        response = self.client.post(
            f"/seller/orders/{single_order.pk}/status/",
            {'status': 'delivered'},
            follow=True
        )
        single_order.refresh_from_db()
        assert single_order.order_status == 'delivered'
        assert single_order.being_delivered is True
        assert single_order.received is True

    def test_seller_update_order_status_invalid_status(self):
        self.login_seller()
        single_order = Order.objects.create(
            user=self.buyer, ordered=True, ordered_date=timezone.now(), ref_code="STATUS3"
        )
        single_oi = OrderItem.objects.create(
            user=self.buyer, item=self.item1, ordered=True, quantity=1
        )
        single_order.items.add(single_oi)
        
        response = self.client.post(
            f"/seller/orders/{single_order.pk}/status/",
            {'status': 'invalid_status'},
            follow=True
        )
        assert response.status_code == 200
        messages = list(get_messages(response.wsgi_request))
        assert any('invalid' in str(m).lower() for m in messages)
        single_order.refresh_from_db()
        assert single_order.order_status == 'processing'

    def test_seller_update_order_status_not_owned(self):
        other_seller = User.objects.create_user(username="other_seller2", password="123")
        other_profile = UserProfile.objects.get(user=other_seller)
        other_profile.user_type = "seller"
        other_profile.save()
        other_item = Item.objects.create(
            title="Other Item", price=300, slug="other-item", seller=other_seller,
            category=self.valid_category, label=self.valid_label
        )
        other_order = Order.objects.create(
            user=self.buyer, ordered=True, ordered_date=timezone.now(), ref_code="OTHER2"
        )
        other_oi = OrderItem.objects.create(
            user=self.buyer, item=other_item, ordered=True, quantity=1
        )
        other_order.items.add(other_oi)
        self.login_seller()
        response = self.client.post(
            f"/seller/orders/{other_order.pk}/status/",
            {'status': 'shipped'}
        )
        assert response.status_code == 404
    # --------------------------------------------------------------------------
    # Edge cases
    # --------------------------------------------------------------------------
    def test_seller_orders_empty(self):
        self.order.items.clear()
        self.order.delete()
        self.incomplete_order.items.clear()
        self.incomplete_order.delete()
        self.login_seller()
        response = self.client.get("/seller/orders/")
        assert response.status_code == 200
        assert len(response.context['orders_with_items']) == 0

    def test_seller_dashboard_no_sales(self):
        OrderItem.objects.filter(item__seller=self.seller).delete()
        self.login_seller()
        response = self.client.get("/seller/dashboard/")
        assert response.status_code == 200
        assert response.context['total_sales'] == 0
        assert response.context['total_orders'] == 0
        assert response.context['monthly_revenue'] == 0
        assert response.context['monthly_orders'] == 0
        
        # --------------------------------------------------------------------------
# Missing access-denied tests (cover redir returns)
# --------------------------------------------------------------------------
    def test_seller_add_product_access_denied_for_buyer(self):
        self.login_buyer()
        response = self.client.get("/seller/products/add/")
        assert response.status_code == 302

    def test_seller_edit_product_access_denied_for_buyer(self):
        self.login_buyer()
        response = self.client.get(f"/seller/products/edit/{self.item1.slug}/")
        assert response.status_code == 302

    def test_seller_delete_product_access_denied_for_buyer(self):
        self.login_buyer()
        response = self.client.get(f"/seller/products/delete/{self.item1.slug}/")
        assert response.status_code == 302

    def test_seller_toggle_product_access_denied_for_buyer(self):
        self.login_buyer()
        response = self.client.post(f"/seller/products/toggle/{self.item1.slug}/")
        assert response.status_code == 302

    def test_seller_update_stock_access_denied_for_buyer(self):
        self.login_buyer()
        response = self.client.post(f"/seller/products/stock/{self.item1.slug}/", {'action': 'increase', 'amount': '1'})
        assert response.status_code == 302

    def test_seller_refunds_access_denied_for_buyer(self):
        self.login_buyer()
        response = self.client.get("/seller/refunds/")
        assert response.status_code == 302

    def test_seller_refund_action_access_denied_for_buyer(self):
        self.login_buyer()
        # Create a refund first (needs a seller, but buyer can't access anyway)
        single_order = Order.objects.create(user=self.buyer, ordered=True, ordered_date=timezone.now(), ref_code="DENY")
        single_oi = OrderItem.objects.create(user=self.buyer, item=self.item1, ordered=True, quantity=1)
        single_order.items.add(single_oi)
        refund = Refund.objects.create(order=single_order, reason="test", email=self.buyer.email)
        response = self.client.post(f"/seller/refunds/{refund.pk}/action/", {'action': 'approve'})
        assert response.status_code == 302