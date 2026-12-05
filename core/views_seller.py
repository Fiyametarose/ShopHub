
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.utils import timezone
from django.views.decorators.http import require_POST
from datetime import timedelta

from .models import Item, Order, OrderItem, UserProfile, Refund
from .forms_enhanced import ProductForm


def _require_seller(request):
    """
    Returns (profile, None) if seller, else (None, redirect_response).
    Creates profile if missing.
    """
    try:
        profile = request.user.userprofile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)

    if not profile.is_seller():
        messages.warning(request, 'You need a seller account to access this page.')
        return None, redirect('core:home')

    return profile, None


@login_required
def seller_dashboard(request):
    """Main seller dashboard — fixed ORM queries."""
    profile, redir = _require_seller(request)
    if redir:
        return redir

    # ── Products ──────────────────────────────────────────────────────────
    seller_products_qs = Item.objects.filter(seller=request.user)
    total_products  = seller_products_qs.count()
    active_products = seller_products_qs.filter(is_active=True).count()
    out_of_stock    = seller_products_qs.filter(stock=0).count()

    # ── Revenue & Orders ──────────────────────────────────────────────────
    # OrderItem has a direct FK to Item, but Order→OrderItem is M2M.
    # Safest path: Order.objects.filter(ordered=True, items__item__seller=...)
    seller_orders_qs = Order.objects.filter(
        ordered=True,
        items__item__seller=request.user,
    ).distinct().order_by('-ordered_date')

    total_orders = seller_orders_qs.count()

    # Revenue = sum of get_final_price() for each order_item belonging to seller
    seller_order_items = OrderItem.objects.filter(
        item__seller=request.user,
        ordered=True,
    ).select_related('item')

    total_sales = sum(oi.get_final_price() for oi in seller_order_items)

    # ── Recent data ───────────────────────────────────────────────────────
    recent_products = seller_products_qs.order_by('-created_at')[:5]
    recent_orders   = seller_orders_qs[:8]

    # ── Monthly stats (last 30 days) ─────────────────────────────────────
    thirty_days_ago = timezone.now() - timedelta(days=30)
    monthly_order_items = seller_order_items.filter(
        item__created_at__gte=thirty_days_ago   # approximation; order date via order
    )
    # Better: filter by the order's ordered_date
    monthly_orders_qs = seller_orders_qs.filter(ordered_date__gte=thirty_days_ago)
    monthly_revenue = sum(
        oi.get_final_price()
        for order in monthly_orders_qs
        for oi in order.items.filter(item__seller=request.user, ordered=True)
    )

    context = {
        'profile':          profile,
        'total_products':   total_products,
        'active_products':  active_products,
        'out_of_stock':     out_of_stock,
        'total_sales':      total_sales,
        'total_orders':     total_orders,
        'recent_products':  recent_products,
        'recent_orders':    recent_orders,
        'monthly_revenue':  monthly_revenue,
        'monthly_orders':   monthly_orders_qs.count(),
    }
    return render(request, 'seller/dashboard.html', context)


@login_required
def seller_products(request):
    profile, redir = _require_seller(request)
    if redir:
        return redir

    products = Item.objects.filter(seller=request.user).order_by('-created_at')
    return render(request, 'seller/products.html', {'products': products})


@login_required
def seller_add_product(request):
    profile, redir = _require_seller(request)
    if redir:
        return redir

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.seller = request.user
            product.save()
            messages.success(request, f'Product "{product.title}" added successfully!')
            return redirect('core:seller-products')
    else:
        form = ProductForm()

    return render(request, 'seller/product_form.html', {
        'form': form,
        'title': 'Add New Product',
    })


@login_required
def seller_edit_product(request, slug):
    profile, redir = _require_seller(request)
    if redir:
        return redir

    product = get_object_or_404(Item, slug=slug, seller=request.user)

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, f'Product "{product.title}" updated!')
            return redirect('core:seller-products')
    else:
        form = ProductForm(instance=product)

    return render(request, 'seller/product_form.html', {
        'form': form,
        'product': product,
        'title': 'Edit Product',
    })


@login_required
def seller_delete_product(request, slug):
    profile, redir = _require_seller(request)
    if redir:
        return redir

    product = get_object_or_404(Item, slug=slug, seller=request.user)

    if request.method == 'POST':
        title = product.title
        product.delete()
        messages.success(request, f'Product "{title}" deleted.')
        return redirect('core:seller-products')

    return render(request, 'seller/product_confirm_delete.html', {'product': product})


@login_required
@require_POST
def seller_toggle_product(request, slug):
    profile, redir = _require_seller(request)
    if redir:
        return redir

    product = get_object_or_404(Item, slug=slug, seller=request.user)
    product.is_active = not product.is_active
    product.save()
    status = 'activated' if product.is_active else 'deactivated'
    messages.success(request, f'"{product.title}" {status}.')
    return redirect('core:seller-products')


@login_required
def seller_orders(request):
    profile, redir = _require_seller(request)
    if redir:
        return redir

    # All completed orders that contain at least one of the seller's items
    orders = Order.objects.filter(
        ordered=True,
        items__item__seller=request.user,
    ).distinct().order_by('-ordered_date').select_related('user')

    # For each order, get only this seller's items
    orders_with_items = []
    for order in orders:
        seller_items = order.items.filter(
            item__seller=request.user,
            ordered=True,
        ).select_related('item')
        order_revenue = sum(oi.get_final_price() for oi in seller_items)
        orders_with_items.append({
            'order': order,
            'items': seller_items,
            'revenue': order_revenue,
        })

    return render(request, 'seller/orders.html', {
        'orders_with_items': orders_with_items,
        'steps': [
            ('processing', 'Processing', 'cog'),
            ('confirmed',  'Confirmed',  'check-circle'),
            ('packed',     'Packed',     'box'),
            ('shipped',    'Shipped',    'truck'),
            ('delivered',  'Delivered',  'home'),
        ],
    })


@login_required
def seller_update_stock(request, slug):
    profile, redir = _require_seller(request)
    if redir:
        return redir

    product = get_object_or_404(Item, slug=slug, seller=request.user)

    if request.method == 'POST':
        action = request.POST.get('action', '')
        try:
            amount = max(0, int(request.POST.get('amount', 1)))
        except (ValueError, TypeError):
            amount = 1

        if action == 'increase':
            product.stock += amount
        elif action == 'decrease':
            product.stock = max(0, product.stock - amount)
        elif action == 'set':
            product.stock = amount

        product.save()
        messages.success(request, f'Stock updated to {product.stock}.')

    return redirect('core:seller-products')
    

@login_required
def seller_refunds(request):
    """List all refund requests for the seller's products."""
    profile, redir = _require_seller(request)
    if redir:
        return redir

    # Refunds on orders that contain this seller's items
    refunds = Refund.objects.filter(
        order__items__item__seller=request.user,
        order__ordered=True,
    ).distinct().select_related('order', 'order__user').order_by('-id')

    return render(request, 'seller/refunds.html', {'refunds': refunds})


@login_required
def seller_refund_action(request, refund_id):
    """Approve or decline a refund request."""
    profile, redir = _require_seller(request)
    if redir:
        return redir

    refund = get_object_or_404(
        Refund,
        pk=refund_id,
        order__items__item__seller=request.user,
        order__ordered=True,
    )

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'approve':
            refund.accepted = True
            refund.save()
            refund.order.refund_granted = True
            refund.order.refund_requested = False
            refund.order.save()
            # Restore stock for seller's items in this order
            for order_item in refund.order.items.filter(item__seller=request.user, ordered=True):
                order_item.item.stock += order_item.quantity
                order_item.item.save()
            messages.success(request, f'Refund #{refund.pk} approved. Stock restored.')
        elif action == 'decline':
            refund.accepted = False
            refund.save()
            refund.order.refund_requested = False
            refund.order.save()
            messages.info(request, f'Refund #{refund.pk} declined.')

    return redirect('core:seller-refunds')


@login_required
def seller_update_order_status(request, order_id):
    """Seller advances the status of an order containing their products."""
    profile, redir = _require_seller(request)
    if redir:
        return redir

    order = get_object_or_404(
        Order,
        pk=order_id,
        ordered=True,
        items__item__seller=request.user,
    )

    if request.method == 'POST':
        new_status = request.POST.get('status', '').strip()
        valid = [s for s, _ in Order.STATUS_CHOICES]
        if new_status in valid:
            order.order_status = new_status
            # Keep legacy boolean fields in sync so buyer-facing templates work
            order.being_delivered = new_status in ('shipped', 'delivered')
            order.received        = new_status == 'delivered'
            order.save()
            messages.success(request, f'Order #{order.ref_code} status updated to "{new_status.title()}".')
        else:
            messages.error(request, 'Invalid status.')

    return redirect('core:seller-orders')
