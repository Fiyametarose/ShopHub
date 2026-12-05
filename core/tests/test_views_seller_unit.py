from unittest.mock import Mock, patch, MagicMock, PropertyMock
import pytest
from django.http import HttpRequest, HttpResponseRedirect, HttpResponse
from core.views_seller import (
    _require_seller,
    seller_dashboard,
    seller_products,
    seller_add_product,
    seller_edit_product,
    seller_delete_product,
    seller_toggle_product,
    seller_orders,
    seller_update_stock,
    seller_refunds,
    seller_refund_action,
    seller_update_order_status,
)


@pytest.fixture
def mock_request():
    req = Mock(spec=HttpRequest)
    req.user = Mock()
    req.user.is_authenticated = True
    req.user.username = "selleruser"
    req.method = "GET"
    req.POST = {}
    req.FILES = {}
    return req


@pytest.fixture(autouse=True)
def patch_messages():
    with patch("core.views_seller.messages") as mock:
        yield mock


class TestRequireSeller:
    def test_returns_profile_when_seller_exists(self, mock_request):
        with patch("core.views_seller.UserProfile") as mock_profile_cls:
            mock_profile = Mock()
            mock_profile.is_seller.return_value = True
            mock_request.user.userprofile = mock_profile
            result, redir = _require_seller(mock_request)
            assert result == mock_profile
            assert redir is None

    def test_creates_profile_if_missing(self, mock_request, patch_messages):
        with patch("core.views_seller.UserProfile") as mock_profile_cls:
            # Simulate UserProfile.DoesNotExist when accessing userprofile
            mock_profile_cls.DoesNotExist = type("DoesNotExist", (Exception,), {})
            prop = PropertyMock(side_effect=mock_profile_cls.DoesNotExist)
            type(mock_request.user).userprofile = prop

            new_profile = Mock()
            new_profile.is_seller.return_value = False
            mock_profile_cls.objects.create.return_value = new_profile

            result, redir = _require_seller(mock_request)
            assert result is None
            assert isinstance(redir, HttpResponseRedirect)
            patch_messages.warning.assert_called_once()

    def test_redirects_if_not_seller(self, mock_request, patch_messages):
        profile = Mock()
        profile.is_seller.return_value = False
        mock_request.user.userprofile = profile
        result, redir = _require_seller(mock_request)
        assert result is None
        assert isinstance(redir, HttpResponseRedirect)
        patch_messages.warning.assert_called_once()


   

class TestSellerProducts:
    def test_redirects_if_not_seller(self, mock_request):
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (None, HttpResponseRedirect("/"))
            response = seller_products(mock_request)
            assert isinstance(response, HttpResponseRedirect)

    def test_products_list(self, mock_request):
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            mock_qs = MagicMock()
            mock_qs.order_by.return_value = mock_qs
            with patch("core.views_seller.Item.objects.filter", return_value=mock_qs), \
                 patch("core.views_seller.render") as mock_render:
                mock_render.return_value = HttpResponse("OK")
                response = seller_products(mock_request)
                assert response.status_code == 200
                context = mock_render.call_args[0][2]
                assert context["products"] == mock_qs


class TestSellerAddProduct:
    def test_redirect_if_not_seller(self, mock_request):
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (None, HttpResponseRedirect("/"))
            response = seller_add_product(mock_request)
            assert isinstance(response, HttpResponseRedirect)

    def test_get(self, mock_request):
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            form_mock = Mock()
            with patch("core.views_seller.ProductForm", return_value=form_mock), \
                 patch("core.views_seller.render") as mock_render:
                mock_render.return_value = HttpResponse("OK")
                response = seller_add_product(mock_request)
                assert response.status_code == 200
                context = mock_render.call_args[0][2]
                assert context["form"] == form_mock

    def test_post_valid(self, mock_request, patch_messages):
        mock_request.method = "POST"
        mock_request.POST = {"title": "New", "price": "10"}
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            form = Mock()
            form.is_valid.return_value = True
            product = Mock()
            form.save.return_value = product
            with patch("core.views_seller.ProductForm", return_value=form), \
                 patch("core.views_seller.redirect") as mock_redirect:
                mock_redirect.return_value = HttpResponseRedirect("/seller/products/")
                response = seller_add_product(mock_request)
                assert isinstance(response, HttpResponseRedirect)
                product.seller = mock_request.user
                product.save.assert_called_once()
                patch_messages.success.assert_called_once()

    def test_post_invalid(self, mock_request):
        mock_request.method = "POST"
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            form = Mock()
            form.is_valid.return_value = False
            with patch("core.views_seller.ProductForm", return_value=form), \
                 patch("core.views_seller.render") as mock_render:
                mock_render.return_value = HttpResponse("OK")
                response = seller_add_product(mock_request)
                assert response.status_code == 200
                context = mock_render.call_args[0][2]
                assert context["form"] == form


class TestSellerEditProduct:
    def test_redirect_if_not_seller(self, mock_request):
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (None, HttpResponseRedirect("/"))
            response = seller_edit_product(mock_request, "test-slug")
            assert isinstance(response, HttpResponseRedirect)

    def test_get(self, mock_request):
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            product = Mock()
            with patch("core.views_seller.get_object_or_404", return_value=product), \
                 patch("core.views_seller.ProductForm", return_value=Mock()), \
                 patch("core.views_seller.render") as mock_render:
                mock_render.return_value = HttpResponse("OK")
                response = seller_edit_product(mock_request, "test-slug")
                assert response.status_code == 200

    def test_post_valid(self, mock_request, patch_messages):
        mock_request.method = "POST"
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            product = Mock()
            with patch("core.views_seller.get_object_or_404", return_value=product):
                form = Mock()
                form.is_valid.return_value = True
                with patch("core.views_seller.ProductForm", return_value=form), \
                     patch("core.views_seller.redirect") as mock_redirect:
                    mock_redirect.return_value = HttpResponseRedirect("/seller/products/")
                    response = seller_edit_product(mock_request, "test-slug")
                    assert isinstance(response, HttpResponseRedirect)
                    form.save.assert_called_once()
                    patch_messages.success.assert_called_once()

    def test_post_invalid(self, mock_request):
        mock_request.method = "POST"
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            product = Mock()
            with patch("core.views_seller.get_object_or_404", return_value=product):
                form = Mock()
                form.is_valid.return_value = False
                with patch("core.views_seller.ProductForm", return_value=form), \
                     patch("core.views_seller.render") as mock_render:
                    mock_render.return_value = HttpResponse("OK")
                    response = seller_edit_product(mock_request, "test-slug")
                    assert response.status_code == 200


class TestSellerDeleteProduct:
    def test_redirect_if_not_seller(self, mock_request):
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (None, HttpResponseRedirect("/"))
            response = seller_delete_product(mock_request, "slug")
            assert isinstance(response, HttpResponseRedirect)

    def test_get(self, mock_request):
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            product = Mock()
            with patch("core.views_seller.get_object_or_404", return_value=product), \
                 patch("core.views_seller.render") as mock_render:
                mock_render.return_value = HttpResponse("OK")
                response = seller_delete_product(mock_request, "slug")
                assert response.status_code == 200
                context = mock_render.call_args[0][2]
                assert context["product"] == product

    def test_post(self, mock_request, patch_messages):
        mock_request.method = "POST"
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            product = Mock()
            product.title = "Test"
            with patch("core.views_seller.get_object_or_404", return_value=product), \
                 patch("core.views_seller.redirect") as mock_redirect:
                mock_redirect.return_value = HttpResponseRedirect("/seller/products/")
                response = seller_delete_product(mock_request, "slug")
                assert isinstance(response, HttpResponseRedirect)
                product.delete.assert_called_once()
                patch_messages.success.assert_called_once()


class TestSellerToggleProduct:
    def test_redirect_if_not_seller(self, mock_request):
        mock_request.method = "POST"
        mock_request.path = "/seller/products/toggle/slug/"
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (None, HttpResponseRedirect("/"))
            response = seller_toggle_product(mock_request, "slug")
            assert isinstance(response, HttpResponseRedirect)

    def test_toggle_active_to_inactive(self, mock_request, patch_messages):
        mock_request.method = "POST"
        mock_request.path = "/seller/products/toggle/slug/"
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            product = Mock()
            product.is_active = True
            product.title = "Test"
            with patch("core.views_seller.get_object_or_404", return_value=product), \
                 patch("core.views_seller.redirect") as mock_redirect:
                mock_redirect.return_value = HttpResponseRedirect("/seller/products/")
                response = seller_toggle_product(mock_request, "slug")
                assert response.status_code == 302
                product.save.assert_called_once()
                assert product.is_active is False
                patch_messages.success.assert_called_with(mock_request, '"Test" deactivated.')

    def test_toggle_inactive_to_active(self, mock_request, patch_messages):
        mock_request.method = "POST"
        mock_request.path = "/seller/products/toggle/slug/"
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            product = Mock()
            product.is_active = False
            product.title = "Test"
            with patch("core.views_seller.get_object_or_404", return_value=product), \
                 patch("core.views_seller.redirect") as mock_redirect:
                mock_redirect.return_value = HttpResponseRedirect("/seller/products/")
                response = seller_toggle_product(mock_request, "slug")
                assert product.is_active is True
                patch_messages.success.assert_called_with(mock_request, '"Test" activated.')


class TestSellerOrders:
    def test_redirect_if_not_seller(self, mock_request):
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (None, HttpResponseRedirect("/"))
            response = seller_orders(mock_request)
            assert isinstance(response, HttpResponseRedirect)

    def test_orders_success(self, mock_request):
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)

            order1 = Mock()
            order1.pk = 1
            seller_items_qs1 = MagicMock()
            seller_items_qs1.select_related.return_value = seller_items_qs1
            oi1 = Mock()
            oi1.get_final_price.return_value = 100
            oi2 = Mock()
            oi2.get_final_price.return_value = 50
            seller_items_qs1.__iter__.return_value = iter([oi1, oi2])
            order1.items.filter.return_value = seller_items_qs1

            order2 = Mock()
            order2.pk = 2
            seller_items_qs2 = MagicMock()
            seller_items_qs2.select_related.return_value = seller_items_qs2
            oi3 = Mock()
            oi3.get_final_price.return_value = 200
            seller_items_qs2.__iter__.return_value = iter([oi3])
            order2.items.filter.return_value = seller_items_qs2

            order_qs = MagicMock()
            order_qs.__iter__.return_value = iter([order1, order2])
            order_qs.distinct.return_value = order_qs
            order_qs.order_by.return_value = order_qs
            order_qs.select_related.return_value = order_qs

            with patch("core.views_seller.Order.objects.filter", return_value=order_qs), \
                 patch("core.views_seller.render") as mock_render:
                mock_render.return_value = HttpResponse("OK")
                response = seller_orders(mock_request)
                assert response.status_code == 200
                context = mock_render.call_args[0][2]
                orders_with_items = context["orders_with_items"]
                assert len(orders_with_items) == 2
                assert orders_with_items[0]["revenue"] == 150
                assert orders_with_items[1]["revenue"] == 200


class TestSellerUpdateStock:
    def test_redirect_if_not_seller(self, mock_request):
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (None, HttpResponseRedirect("/"))
            response = seller_update_stock(mock_request, "slug")
            assert isinstance(response, HttpResponseRedirect)

    def test_increase(self, mock_request, patch_messages):
        mock_request.method = "POST"
        mock_request.POST = {"action": "increase", "amount": "5"}
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            product = Mock()
            product.stock = 10
            with patch("core.views_seller.get_object_or_404", return_value=product), \
                 patch("core.views_seller.redirect") as mock_redirect:
                mock_redirect.return_value = HttpResponseRedirect("/seller/products/")
                response = seller_update_stock(mock_request, "slug")
                assert product.stock == 15
                product.save.assert_called_once()
                patch_messages.success.assert_called_once_with(mock_request, "Stock updated to 15.")

    def test_decrease(self, mock_request):
        mock_request.method = "POST"
        mock_request.POST = {"action": "decrease", "amount": "3"}
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            product = Mock()
            product.stock = 10
            with patch("core.views_seller.get_object_or_404", return_value=product), \
                 patch("core.views_seller.redirect") as mock_redirect:
                mock_redirect.return_value = HttpResponseRedirect("/seller/products/")
                response = seller_update_stock(mock_request, "slug")
                assert product.stock == 7

    def test_set(self, mock_request):
        mock_request.method = "POST"
        mock_request.POST = {"action": "set", "amount": "42"}
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            product = Mock()
            with patch("core.views_seller.get_object_or_404", return_value=product), \
                 patch("core.views_seller.redirect") as mock_redirect:
                mock_redirect.return_value = HttpResponseRedirect("/seller/products/")
                response = seller_update_stock(mock_request, "slug")
                assert product.stock == 42


class TestSellerRefunds:
    def test_redirect_if_not_seller(self, mock_request):
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (None, HttpResponseRedirect("/"))
            response = seller_refunds(mock_request)
            assert isinstance(response, HttpResponseRedirect)

    def test_refunds_list(self, mock_request):
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            refund_qs = MagicMock()
            refund_qs.distinct.return_value = refund_qs
            refund_qs.select_related.return_value = refund_qs
            refund_qs.order_by.return_value = refund_qs
            with patch("core.views_seller.Refund.objects.filter", return_value=refund_qs), \
                 patch("core.views_seller.render") as mock_render:
                mock_render.return_value = HttpResponse("OK")
                response = seller_refunds(mock_request)
                assert response.status_code == 200
                context = mock_render.call_args[0][2]
                assert context["refunds"] == refund_qs


class TestSellerRefundAction:
    def test_redirect_if_not_seller(self, mock_request):
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (None, HttpResponseRedirect("/"))
            response = seller_refund_action(mock_request, 1)
            assert isinstance(response, HttpResponseRedirect)

    def test_approve(self, mock_request, patch_messages):
        mock_request.method = "POST"
        mock_request.POST = {"action": "approve"}
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)

            refund = Mock()
            refund.pk = 1
            refund.order = Mock()
            oi1 = Mock()
            oi1.item = Mock()
            oi1.item.stock = 5
            oi1.quantity = 2
            oi2 = Mock()
            oi2.item = Mock()
            oi2.item.stock = 3
            oi2.quantity = 1
            items_qs = MagicMock()
            items_qs.__iter__.return_value = iter([oi1, oi2])
            refund.order.items.filter.return_value = items_qs

            with patch("core.views_seller.get_object_or_404", return_value=refund), \
                 patch("core.views_seller.redirect") as mock_redirect:
                mock_redirect.return_value = HttpResponseRedirect("/seller/refunds/")
                response = seller_refund_action(mock_request, 1)
                assert refund.accepted is True
                refund.order.refund_granted = True
                refund.order.refund_requested = False
                refund.order.save.assert_called()
                assert oi1.item.stock == 7
                assert oi2.item.stock == 4
                patch_messages.success.assert_called_once()

    def test_decline(self, mock_request, patch_messages):
        mock_request.method = "POST"
        mock_request.POST = {"action": "decline"}
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            refund = Mock()
            refund.order = Mock()
            with patch("core.views_seller.get_object_or_404", return_value=refund), \
                 patch("core.views_seller.redirect") as mock_redirect:
                mock_redirect.return_value = HttpResponseRedirect("/seller/refunds/")
                response = seller_refund_action(mock_request, 1)
                assert refund.accepted is False
                refund.order.refund_requested = False
                refund.order.save.assert_called()
                patch_messages.info.assert_called_once()


class TestSellerUpdateOrderStatus:
    def test_redirect_if_not_seller(self, mock_request):
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (None, HttpResponseRedirect("/"))
            response = seller_update_order_status(mock_request, 1)
            assert isinstance(response, HttpResponseRedirect)

    def test_valid_status(self, mock_request, patch_messages):
        mock_request.method = "POST"
        mock_request.POST = {"status": "shipped"}
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            order = Mock()
            order.STATUS_CHOICES = [("processing", ""), ("shipped", ""), ("delivered", "")]
            with patch("core.views_seller.get_object_or_404", return_value=order), \
                 patch("core.views_seller.redirect") as mock_redirect:
                mock_redirect.return_value = HttpResponseRedirect("/seller/orders/")
                response = seller_update_order_status(mock_request, 1)
                assert order.order_status == "shipped"
                order.being_delivered = True
                order.received = False
                order.save.assert_called_once()
                patch_messages.success.assert_called_once()

    def test_invalid_status(self, mock_request, patch_messages):
        mock_request.method = "POST"
        mock_request.POST = {"status": "invalid"}
        profile = Mock()
        with patch("core.views_seller._require_seller") as mock_require:
            mock_require.return_value = (profile, None)
            order = Mock()
            order.STATUS_CHOICES = [("processing", "")]
            with patch("core.views_seller.get_object_or_404", return_value=order), \
                 patch("core.views_seller.redirect") as mock_redirect:
                mock_redirect.return_value = HttpResponseRedirect("/seller/orders/")
                response = seller_update_order_status(mock_request, 1)
                order.save.assert_not_called()
                patch_messages.error.assert_called_once()