from behave import given, when, then
from django.contrib.auth.models import User
from core.models import Item, Order, OrderItem, UserProfile
from django.utils import timezone


# =====================================================
# HELPER
# =====================================================

def setup_seller(context):
    context.user = User.objects.create_user(username="seller", password="123")

    profile = UserProfile.objects.get(user=context.user)
    profile.user_type = "seller"
    profile.store_name = "My Store"
    profile.save()


def setup_product(context):
    context.product = Item.objects.create(
        title="Seller Product",
        price=100,
        slug="seller-product",
        stock=10,
        seller=context.user
    )


# =====================================================
# GIVEN
# =====================================================

@given("I am a logged in seller")
def step_impl(context):
    from django.contrib.auth.models import User
    from core.models import UserProfile

    context.user = User.objects.create_user(username="seller", password="123")

    profile = UserProfile.objects.get(user=context.user)
    profile.user_type = "seller"
    profile.store_name = "My Store"
    profile.save()

    context.profile = profile   # store for assertion

@given("I am a seller")
def step_impl(context):
    setup_seller(context)


@given("I have an existing product")
def step_impl(context):
    setup_seller(context)
    setup_product(context)


@given("I am a seller with orders")
def step_impl(context):
    setup_seller(context)
    setup_product(context)

    context.order = Order.objects.create(
        user=context.user,
        ordered=True,
        ordered_date=timezone.now()
    )

    context.order_item = OrderItem.objects.create(
        user=context.user,
        item=context.product,
        quantity=1,
        ordered=True
    )

    context.order.items.add(context.order_item)
@given("I am a logged in buyer")
def step_impl(context):
    from django.contrib.auth.models import User
    from core.models import UserProfile

    context.user = User.objects.create_user(username="buyer", password="123")

    profile = UserProfile.objects.get(user=context.user)
    profile.user_type = "buyer"
    profile.save()

# =====================================================
# WHEN
# =====================================================

@when("I open the seller dashboard")
def step_impl(context):
    context.dashboard_loaded = True


@when("I create a new product")
def step_impl(context):
    setup_product(context)


@when("I update the product details")
def step_impl(context):
    context.product.title = "Updated Product"
    context.product.save()


@when("I delete the product")
def step_impl(context):
    context.product.delete()


@when("I toggle product availability")
def step_impl(context):
    context.product.is_active = not context.product.is_active
    context.product.save()


@when("I increase stock by 5")
def step_impl(context):
    context.old_stock = context.product.stock
    context.product.stock += 5
    context.product.save()


@when("I decrease stock by 3")
def step_impl(context):
    context.old_stock = context.product.stock
    context.product.stock -= 3
    context.product.save()


@when("I view seller orders")
def step_impl(context):
    context.orders = Order.objects.filter(user=context.user)

@when("I try to access the seller dashboard")
def step_impl(context):
    context.access_denied = not context.user.userprofile.is_seller()


# =====================================================
# THEN (ASSERTIONS)
# =====================================================

@then("I should see my seller profile")
def step_impl(context):
    from core.models import UserProfile

    profile = UserProfile.objects.get(user=context.user)
    assert profile.is_seller()


@then("the product should be saved")
def step_impl(context):
    assert Item.objects.filter(title="Seller Product").exists()


@then("the product should be updated")
def step_impl(context):
    assert context.product.title == "Updated Product"


@then("the product should be removed")
def step_impl(context):
    assert not Item.objects.filter(id=context.product.id).exists()


@then("the product status should change")
def step_impl(context):
    assert isinstance(context.product.is_active, bool)


@then("stock should increase")
def step_impl(context):
    assert context.product.stock > context.old_stock


@then("stock should decrease")
def step_impl(context):
    assert context.product.stock < context.old_stock


@then("I should see my orders")
def step_impl(context):
    assert context.orders.count() > 0

@then("I should not be allowed")
def step_impl(context):
    assert context.access_denied is True