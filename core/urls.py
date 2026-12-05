from django.urls import path
from .views import (
    ItemDetailView,
    CheckoutView,
    HomeView,
    OrderSummaryView,
    add_to_cart,
    remove_from_cart,
    remove_single_item_from_cart,
    PaymentView,
    AddCouponView,
    RequestRefundView,
    SearchView,
    ProfileView,
    OrderHistoryView,
    become_seller,
)
from .views_seller import (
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

app_name = 'core'

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('checkout/', CheckoutView.as_view(), name='checkout'),
    path('order-summary/', OrderSummaryView.as_view(), name='order-summary'),
    path('product/<slug>/', ItemDetailView.as_view(), name='product'),
    path('add-to-cart/<slug>/', add_to_cart, name='add-to-cart'),
    path('add-coupon/', AddCouponView.as_view(), name='add-coupon'),
    path('remove-from-cart/<slug>/', remove_from_cart, name='remove-from-cart'),
    path('remove-item-from-cart/<slug>/', remove_single_item_from_cart,
         name='remove-single-item-from-cart'),
    path('payment/<payment_option>/', PaymentView.as_view(), name='payment'),
    path('request-refund/', RequestRefundView.as_view(), name='request-refund'),
    # New features
    path('search/', SearchView.as_view(), name='search'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('orders/', OrderHistoryView.as_view(), name='order-history'),
    path('become-seller/', become_seller, name='become-seller'),
    # Seller URLs
    path('seller/dashboard/', seller_dashboard, name='seller-dashboard'),
    path('seller/products/', seller_products, name='seller-products'),
    path('seller/products/add/', seller_add_product, name='seller-add-product'),
    path('seller/products/edit/<slug:slug>/', seller_edit_product, name='seller-edit-product'),
    path('seller/products/delete/<slug:slug>/', seller_delete_product, name='seller-delete-product'),
    path('seller/products/toggle/<slug:slug>/', seller_toggle_product, name='seller-toggle-product'),
    path('seller/orders/', seller_orders, name='seller-orders'),
    path('seller/products/stock/<slug:slug>/', seller_update_stock, name='seller-update-stock'),
    path('seller/refunds/', seller_refunds, name='seller-refunds'),
    path('seller/refunds/<int:refund_id>/action/', seller_refund_action, name='seller-refund-action'),
    path('seller/orders/<int:order_id>/status/', seller_update_order_status, name='seller-update-order-status'),
    
]
