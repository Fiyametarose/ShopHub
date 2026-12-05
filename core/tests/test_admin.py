import pytest
from django.contrib.admin.sites import AdminSite
from django.contrib.auth.models import User
from django.utils import timezone

from core.admin import OrderAdmin, AddressAdmin, make_refund_accepted
from core.models import Order, Address, UserProfile, Item, OrderItem, Payment, Coupon, Refund


@pytest.mark.django_db
class TestAdminRegistration:
    def test_models_registered(self):
        """Verify that all expected models are registered in admin."""
        from django.contrib import admin as django_admin
        admin_site = django_admin.site

        models = [Item, OrderItem, Order, Payment, Coupon, Refund, Address, UserProfile]
        for model in models:
            assert admin_site.is_registered(model), f"{model.__name__} not registered"


@pytest.mark.django_db
class TestOrderAdmin:
    def setup_method(self):
        self.admin_site = AdminSite()
        self.order_admin = OrderAdmin(Order, self.admin_site)
        # Create a user and an order with refund_requested=True
        self.user = User.objects.create_user(username="testuser", password="123")
        UserProfile.objects.get_or_create(user=self.user)  # ensure profile exists
        self.order = Order.objects.create(
            user=self.user,
            ordered=True,
            ordered_date=timezone.now(),
            refund_requested=True,
            refund_granted=False
        )

    def test_make_refund_accepted_action(self):
        """Test that the custom admin action updates refund_requested and refund_granted."""
        queryset = Order.objects.filter(pk=self.order.pk)
        make_refund_accepted(None, None, queryset)
        self.order.refresh_from_db()
        assert self.order.refund_requested is False
        assert self.order.refund_granted is True

    def test_order_admin_list_display(self):
        expected_fields = [
            'user', 'ordered', 'being_delivered', 'received',
            'refund_requested', 'refund_granted', 'shipping_address',
            'billing_address', 'payment', 'coupon'
        ]
        assert self.order_admin.list_display == expected_fields

    def test_order_admin_list_display_links(self):
        expected_links = ['user', 'shipping_address', 'billing_address', 'payment', 'coupon']
        assert self.order_admin.list_display_links == expected_links

    def test_order_admin_list_filter(self):
        expected_filters = [
            'ordered', 'being_delivered', 'received',
            'refund_requested', 'refund_granted'
        ]
        assert self.order_admin.list_filter == expected_filters

    def test_order_admin_search_fields(self):
        assert self.order_admin.search_fields == ['user__username', 'ref_code']

    def test_order_admin_actions_includes_custom_action(self):
        assert make_refund_accepted in self.order_admin.actions


@pytest.mark.django_db
class TestAddressAdmin:
    def setup_method(self):
        self.admin_site = AdminSite()
        self.address_admin = AddressAdmin(Address, self.admin_site)

    def test_address_admin_list_display(self):
        expected = [
            'user', 'street_address', 'apartment_address',
            'country', 'zip', 'address_type', 'default'
        ]
        assert self.address_admin.list_display == expected

    def test_address_admin_list_filter(self):
        expected = ['default', 'address_type', 'country']
        assert self.address_admin.list_filter == expected

    def test_address_admin_search_fields(self):
        assert self.address_admin.search_fields == ['user', 'street_address', 'apartment_address', 'zip']
    