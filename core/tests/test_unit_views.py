import pytest
from unittest.mock import Mock, patch
from django.http import HttpResponseRedirect
from django.contrib.messages.storage.fallback import FallbackStorage
from django.core.exceptions import ObjectDoesNotExist
import pytest
import stripe
import core.views as views
from core.models import Coupon


class TestHelperFunctions:
    """Unit tests for helper functions"""

    def test_is_valid_form_all_valid(self):
        assert views.is_valid_form(["addr", "KE", "123"]) is True

    def test_is_valid_form_empty_field(self):
        assert views.is_valid_form(["", "KE", "123"]) is False

    def test_is_valid_form_multiple_empty(self):
        assert views.is_valid_form(["addr", "", ""]) is False

    def test_is_valid_form_empty_string(self):
        assert views.is_valid_form(["", ""]) is False

    def test_is_valid_form_mixed(self):
        assert views.is_valid_form(["a", "", "c"]) is False

    def test_create_ref_code_length(self):
        code = views.create_ref_code()
        assert len(code) == 20
        assert code.isalnum()

    def test_create_ref_code_randomness(self):
        codes = [views.create_ref_code() for _ in range(100)]
        assert len(set(codes)) == 100  # all unique


class TestGetCoupon:
    """Unit tests for get_coupon helper"""

    @patch('core.views.Coupon.objects.filter')
    def test_get_coupon_found(self, mock_filter):
        mock_coupon = Mock(spec=Coupon)
        mock_filter.return_value.first.return_value = mock_coupon
        request = Mock()
        result = views.get_coupon(request, "SAVE10")
        assert result == mock_coupon
        mock_filter.assert_called_once_with(code="SAVE10")

    @patch('core.views.Coupon.objects.filter')
    def test_get_coupon_not_found(self, mock_filter):
        mock_filter.return_value.first.return_value = None
        request = Mock()
        with patch("core.views.messages.info") as mock_info:
            result = views.get_coupon(request, "INVALID")
            assert result is None
            mock_info.assert_called_once_with(request, "This coupon does not exist")


class TestAddCouponView:
    """Unit tests for AddCouponView with mocked request"""

    def test_post_valid_coupon(self):
        view = views.AddCouponView()
        request = Mock()
        request.POST = {'code': 'SAVE10'}
        request.user = Mock()
        view.request = request

        with patch('core.views.CouponForm') as MockForm:
            mock_form = Mock()
            mock_form.is_valid.return_value = True
            mock_form.cleaned_data = {'code': 'SAVE10'}
            MockForm.return_value = mock_form

            with patch('core.views.Order.objects.filter') as mock_order_filter:
                mock_order = Mock()
                mock_order_filter.return_value.first.return_value = mock_order
                with patch('core.views.get_coupon', return_value=Mock()):
                    response = view.post(request)
                    assert isinstance(response, HttpResponseRedirect)
                    assert response.url == "/checkout/"
                    mock_order.save.assert_called_once()

    def test_post_no_active_order(self):
        view = views.AddCouponView()
        request = Mock()
        request.POST = {'code': 'SAVE10'}
        request._messages = FallbackStorage(Mock())
        view.request = request

        with patch('core.views.CouponForm') as MockForm:
            mock_form = Mock()
            mock_form.is_valid.return_value = True
            mock_form.cleaned_data = {'code': 'SAVE10'}
            MockForm.return_value = mock_form

            with patch('core.views.Order.objects.filter') as mock_order_filter:
                mock_order_filter.return_value.first.return_value = None
                response = view.post(request)
                assert isinstance(response, HttpResponseRedirect)
                assert response.url == "/checkout/"

    def test_post_form_invalid(self):
        """An invalid coupon submission returns to the cart with feedback."""
        view = views.AddCouponView()
        request = Mock()
        request.POST = {}
        request._messages = FallbackStorage(Mock())
        view.request = request
        with patch('core.views.CouponForm') as MockForm:
            mock_form = Mock()
            mock_form.is_valid.return_value = False
            MockForm.return_value = mock_form
            with patch("core.views.messages.error") as mock_error:
                response = view.post(request)
                assert isinstance(response, HttpResponseRedirect)
                assert response.url == "/order-summary/"
                mock_error.assert_called_once_with(
                    request,
                    "Please enter a valid coupon code.",
                )

    def test_post_coupon_none(self):
        """A missing coupon leaves the existing order unchanged."""
        view = views.AddCouponView()
        request = Mock()
        request.POST = {'code': 'INVALID'}
        view.request = request
        with patch('core.views.CouponForm') as MockForm:
            mock_form = Mock()
            mock_form.is_valid.return_value = True
            mock_form.cleaned_data = {'code': 'INVALID'}
            MockForm.return_value = mock_form
            with patch('core.views.Order.objects.filter') as mock_order_filter:
                mock_order = Mock()
                mock_order_filter.return_value.first.return_value = mock_order
                with patch('core.views.get_coupon', return_value=None):
                    response = view.post(request)
                    assert isinstance(response, HttpResponseRedirect)
                    assert response.url == "/checkout/"
                    mock_order.save.assert_not_called()


class TestPaymentView:
    """Unit tests for PaymentView (mocking Stripe and models)"""

    @patch('core.views.UserProfile.objects.get')
    @patch('core.views.Order.objects.get')
    def test_payment_post_use_default_card(self, mock_order_get, mock_profile_get):
        view = views.PaymentView()
        request = Mock()
        request.user = Mock()
        request.POST = {'use_default': 'on', 'save': ''}
        view.request = request

        with patch('core.views.PaymentForm') as MockForm:
            mock_form = Mock()
            mock_form.is_valid.return_value = True
            mock_form.cleaned_data = {'use_default': True, 'save': False, 'stripeToken': None}
            MockForm.return_value = mock_form

            mock_order = Mock()
            mock_order.get_total.return_value = 100
            mock_order.items.all.return_value = []
            mock_order_get.return_value = mock_order

            mock_profile = Mock()
            mock_profile.stripe_customer_id = "cus_123"
            mock_profile_get.return_value = mock_profile

            with patch('stripe.Charge.create') as mock_charge:
                mock_charge.return_value = {'id': 'ch_123'}
                response = view.post(request)
                assert isinstance(response, HttpResponseRedirect)
                assert response.url == "/"
                mock_charge.assert_called_once_with(
                    amount=10000, currency="usd", customer="cus_123"
                )

    @patch('core.views.UserProfile.objects.get')
    @patch('core.views.Order.objects.get')
    def test_payment_post_one_off_token(self, mock_order_get, mock_profile_get):
        view = views.PaymentView()
        request = Mock()
        request.user = Mock()
        request.POST = {'stripeToken': 'tok_visa', 'save': '', 'use_default': ''}
        view.request = request

        with patch('core.views.PaymentForm') as MockForm:
            mock_form = Mock()
            mock_form.is_valid.return_value = True
            mock_form.cleaned_data = {'stripeToken': 'tok_visa', 'save': False, 'use_default': False}
            MockForm.return_value = mock_form

            mock_order = Mock()
            mock_order.get_total.return_value = 100
            mock_order.items.all.return_value = []
            mock_order_get.return_value = mock_order

            with patch('stripe.Charge.create') as mock_charge:
                mock_charge.return_value = {'id': 'ch_oneoff'}
                response = view.post(request)
                assert isinstance(response, HttpResponseRedirect)
                assert response.url == "/"
                mock_charge.assert_called_once_with(
                    amount=10000, currency="usd", source="tok_visa"
                )
class TestCoverageMissingLines:
    """Direct unit tests for missing lines in views.py"""

    @patch('core.views.stripe.Charge.create')
    @patch('core.views.UserProfile.objects.get')
    @patch('core.views.Order.objects.get')
    def test_payment_rate_limit_error(self, mock_order_get, mock_profile_get, mock_charge):
        """Cover lines 349-350: RateLimitError"""
        from core.views import PaymentView
        view = PaymentView()
        request = Mock()
        request.user = Mock()
        request.POST = {'stripeToken': 'tok', 'save': '', 'use_default': ''}
        view.request = request
        mock_order = Mock()
        mock_order.get_total.return_value = 100
        mock_order.items.all.return_value = []
        mock_order_get.return_value = mock_order
        mock_profile = Mock()
        mock_profile.stripe_customer_id = None
        mock_profile_get.return_value = mock_profile
        mock_charge.side_effect = stripe.RateLimitError("Rate limit")
        with patch('core.views.PaymentForm') as MockForm:
            mock_form = Mock()
            mock_form.is_valid.return_value = True
            mock_form.cleaned_data = {'stripeToken': 'tok', 'save': False, 'use_default': False}
            MockForm.return_value = mock_form
            response = view.post(request)
            assert isinstance(response, HttpResponseRedirect)
            assert response.url == "/"

    @patch('core.views.stripe.Charge.create')
    @patch('core.views.UserProfile.objects.get')
    @patch('core.views.Order.objects.get')
    def test_payment_generic_exception(self, mock_order_get, mock_profile_get, mock_charge):
        """Cover lines 379-382: generic Exception"""
        from core.views import PaymentView
        view = PaymentView()
        request = Mock()
        request.user = Mock()
        request.POST = {'stripeToken': 'tok', 'save': '', 'use_default': ''}
        view.request = request
        mock_order = Mock()
        mock_order.get_total.return_value = 100
        mock_order.items.all.return_value = []
        mock_order_get.return_value = mock_order
        mock_profile = Mock()
        mock_profile.stripe_customer_id = None
        mock_profile_get.return_value = mock_profile
        mock_charge.side_effect = Exception("Unexpected")
        with patch('core.views.PaymentForm') as MockForm:
            mock_form = Mock()
            mock_form.is_valid.return_value = True
            mock_form.cleaned_data = {'stripeToken': 'tok', 'save': False, 'use_default': False}
            MockForm.return_value = mock_form
            response = view.post(request)
            assert isinstance(response, HttpResponseRedirect)
            assert response.url == "/"

    def test_order_summary_no_order(self):
        """Cover lines 424-426: OrderSummaryView except block"""
        from core.views import OrderSummaryView
        view = OrderSummaryView()
        request = Mock()
        request.user = Mock()
        view.request = request
        with patch('core.views.Order.objects.get', side_effect=ObjectDoesNotExist):
            response = view.get(request)
            assert isinstance(response, HttpResponseRedirect)
            assert response.url == "/"

    def test_add_to_cart_out_of_stock(self):
        """Cover lines 457-458: stock check"""
        from core.views import add_to_cart
        request = Mock()
        request.method = "POST"
        request.user = Mock()
        item = Mock()
        item.stock = 0
        item.title = "Test"
        item.slug = "test-slug"
        with patch('core.views.get_object_or_404', return_value=item):
            response = add_to_cart(request, "test-slug")
            assert isinstance(response, HttpResponseRedirect)
            assert response.url == "/product/test-slug/"

    def test_add_to_cart_quantity_exceeds_stock(self):
        """Cover lines 488-492: quantity limit warning"""
        from core.views import add_to_cart
        request = Mock()
        request.method = "POST"
        request.user = Mock()
        item = Mock()
        item.stock = 2
        item.slug = "test"
        item.title = "Test"
        order_item = Mock()
        order_item.quantity = 2
        order = Mock()
        order_qs = Mock()
        order_qs.exists.return_value = True
        order_qs.__getitem__ = Mock(return_value=order)
        with patch('core.views.get_object_or_404', return_value=item), \
             patch('core.views.OrderItem.objects.get_or_create', return_value=(order_item, False)), \
             patch('core.views.Order.objects.filter', return_value=order_qs):
            order.items.filter.return_value.exists.return_value = True
            response = add_to_cart(request, "test")
            assert isinstance(response, HttpResponseRedirect)
            assert response.url == "/order-summary/"

    def test_request_refund_invalid_code(self):
        """Cover lines 592-593: Order.DoesNotExist in RequestRefundView"""
        from core.views import RequestRefundView
        view = RequestRefundView()
        request = Mock()
        request.POST = {'ref_code': 'INVALID', 'message': 'test', 'email': 'a@b.com'}
        request._messages = FallbackStorage(Mock())
        view.request = request
        with patch('core.views.RefundForm') as MockForm:
            mock_form = Mock()
            mock_form.is_valid.return_value = True
            mock_form.cleaned_data = {'ref_code': 'INVALID', 'message': 'test', 'email': 'a@b.com'}
            MockForm.return_value = mock_form
            with patch('core.views.Order.objects.filter') as mock_order_filter:
                mock_order_filter.return_value.first.return_value = None
                response = view.post(request)
                assert isinstance(response, HttpResponseRedirect)
                assert response.url == "/request-refund/"

    def test_search_with_query(self):
        """Cover lines 607-608: SearchView query filter"""
        from core.views import SearchView
        view = SearchView()
        request = Mock()
        request.GET = {'q': 'test'}
        view.request = request
        with patch('core.views.Item.objects.filter') as mock_filter:
            mock_qs = Mock()
            mock_filter.return_value = mock_qs
            mock_qs.filter.return_value = mock_qs
            mock_qs.order_by.return_value = mock_qs
            result = view.get_queryset()
            assert result == mock_qs
            mock_filter.assert_called_with(is_active=True)
            assert mock_qs.filter.call_count >= 1

    def test_profile_update_empty_fields(self):
        """Cover lines 637-638: ProfileView post condition branches"""
        from core.views import ProfileView
        view = ProfileView()
        request = Mock()
        request.user = Mock()
        request.POST = {'store_name': '', 'store_description': ''}
        view.request = request
        mock_profile = Mock()
        with patch('core.views.UserProfile.objects.get', return_value=mock_profile):
            response = view.post(request)
            assert isinstance(response, HttpResponseRedirect)
            assert response.url == '/profile/'
            # The if statements are executed but are False, so save is NOT called
            mock_profile.save.assert_not_called()
    # Inside TestCoverageMissingLines class

    def test_cover_lines_349_350_rate_limit_error(self):
        """Lines 349-350: stripe.RateLimitError in PaymentView.post"""
        from core.views import PaymentView
        view = PaymentView()
        request = Mock()
        request.user = Mock()
        request.POST = {'stripeToken': 'tok', 'save': '', 'use_default': ''}
        view.request = request

        # Mock Order.objects.get to return an order with a total
        mock_order = Mock()
        mock_order.get_total.return_value = 100
        mock_order.items.all.return_value = []
        with patch('core.views.Order.objects.get', return_value=mock_order):
            # Mock UserProfile.objects.get
            mock_profile = Mock()
            mock_profile.stripe_customer_id = None
            with patch('core.views.UserProfile.objects.get', return_value=mock_profile):
                # Mock PaymentForm to be valid
                with patch('core.views.PaymentForm') as MockForm:
                    mock_form = Mock()
                    mock_form.is_valid.return_value = True
                    mock_form.cleaned_data = {'stripeToken': 'tok', 'save': False, 'use_default': False}
                    MockForm.return_value = mock_form
                    # Mock stripe.Charge.create to raise RateLimitError
                    with patch('stripe.Charge.create', side_effect=stripe.RateLimitError("Rate limit")):
                        response = view.post(request)
                        assert response.status_code == 302
                        assert response.url == "/"

    def test_cover_lines_379_382_generic_exception(self):
        """Lines 379-382: generic Exception in PaymentView.post"""
        from core.views import PaymentView
        view = PaymentView()
        request = Mock()
        request.user = Mock()
        request.POST = {'stripeToken': 'tok', 'save': '', 'use_default': ''}
        view.request = request

        mock_order = Mock()
        mock_order.get_total.return_value = 100
        mock_order.items.all.return_value = []
        with patch('core.views.Order.objects.get', return_value=mock_order):
            mock_profile = Mock()
            mock_profile.stripe_customer_id = None
            with patch('core.views.UserProfile.objects.get', return_value=mock_profile):
                with patch('core.views.PaymentForm') as MockForm:
                    mock_form = Mock()
                    mock_form.is_valid.return_value = True
                    mock_form.cleaned_data = {'stripeToken': 'tok', 'save': False, 'use_default': False}
                    MockForm.return_value = mock_form
                    with patch('stripe.Charge.create', side_effect=Exception("Unexpected")):
                        response = view.post(request)
                        assert response.status_code == 302
                        assert response.url == "/"

    def test_cover_lines_424_426_order_summary_no_order(self):
        """Lines 424-426: OrderSummaryView except ObjectDoesNotExist"""
        from core.views import OrderSummaryView
        view = OrderSummaryView()
        request = Mock()
        request.user = Mock()
        view.request = request
        with patch('core.views.Order.objects.get', side_effect=ObjectDoesNotExist):
            response = view.get(request)
            assert response.status_code == 302
            assert response.url == "/"

    def test_cover_lines_457_458_add_to_cart_out_of_stock(self):
        """Lines 457-458: add_to_cart stock <= 0"""
        from core.views import add_to_cart
        request = Mock()
        request.method = "POST"
        request.user = Mock()
        item = Mock()
        item.stock = 0
        item.slug = "test-slug"
        with patch('core.views.get_object_or_404', return_value=item):
            response = add_to_cart(request, "test-slug")
            assert response.status_code == 302
            assert response.url == "/product/test-slug/"

    def test_cover_lines_488_492_add_to_cart_quantity_limit(self):
        """Lines 488-492: add_to_cart quantity >= stock"""
        from core.views import add_to_cart
        request = Mock()
        request.method = "POST"
        request.user = Mock()
        item = Mock()
        item.stock = 2
        item.slug = "test"
        order_item = Mock()
        order_item.quantity = 2
        order = Mock()
        order_qs = Mock()
        order_qs.exists.return_value = True
        # Make order_qs[0] return order
        order_qs.__getitem__ = Mock(return_value=order)
        with patch('core.views.get_object_or_404', return_value=item), \
            patch('core.views.OrderItem.objects.get_or_create', return_value=(order_item, False)), \
            patch('core.views.Order.objects.filter', return_value=order_qs):
            order.items.filter.return_value.exists.return_value = True
            response = add_to_cart(request, "test")
            assert response.status_code == 302
            assert response.url == "/order-summary/"

    def test_cover_lines_592_593_refund_invalid_code(self):
        """Lines 592-593: RequestRefundView except ObjectDoesNotExist"""
        from core.views import RequestRefundView
        view = RequestRefundView()
        request = Mock()
        request.POST = {'ref_code': 'INVALID', 'message': 'test', 'email': 'a@b.com'}
        request._messages = FallbackStorage(Mock())
        view.request = request
        with patch('core.views.RefundForm') as MockForm:
            mock_form = Mock()
            mock_form.is_valid.return_value = True
            mock_form.cleaned_data = {'ref_code': 'INVALID', 'message': 'test', 'email': 'a@b.com'}
            MockForm.return_value = mock_form
            with patch('core.views.Order.objects.filter') as mock_order_filter:
                mock_order_filter.return_value.first.return_value = None
                response = view.post(request)
                assert response.status_code == 302
                assert response.url == "/request-refund/"

    def test_cover_lines_607_608_search_with_query(self):
        """Lines 607-608: SearchView get_queryset with query"""
        from core.views import SearchView
        view = SearchView()
        request = Mock()
        request.GET = {'q': 'test'}
        view.request = request
        # We need to actually call get_queryset so the lines execute
        with patch('core.views.Item.objects.filter') as mock_filter:
            mock_qs = Mock()
            mock_filter.return_value = mock_qs
            mock_qs.filter.return_value = mock_qs
            mock_qs.order_by.return_value = mock_qs
            queryset = view.get_queryset()
            assert queryset == mock_qs
            # Ensure the Q filter was called (line 608)
            assert mock_qs.filter.call_count >= 1

    def test_cover_lines_637_638_profile_update_empty_fields(self):
        """Lines 637-638: ProfileView post with empty store_name and description"""
        from core.views import ProfileView
        view = ProfileView()
        request = Mock()
        request.user = Mock()
        request.POST = {'store_name': '', 'store_description': ''}
        view.request = request
        mock_profile = Mock()
        with patch('core.views.UserProfile.objects.get', return_value=mock_profile):
            response = view.post(request)
            assert response.status_code == 302
            assert response.url == "/profile/"
            # The if statements are evaluated (both False), but the lines themselves are executed
            mock_profile.save.assert_not_called()