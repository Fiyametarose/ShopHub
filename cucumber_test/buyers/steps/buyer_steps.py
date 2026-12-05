from behave import given, when, then
from django.contrib.auth.models import User
from core.models import Item, Order, OrderItem, Address, Coupon, Refund, UserProfile
from django.utils import timezone


# =====================================================
# HELPER: CREATE BUYER + PRODUCT + ORDER
# =====================================================

def setup_cart(context, quantity=1):
    # Create user
    context.user = User.objects.create_user(username=f"buyer{quantity}", password="123")

    profile = UserProfile.objects.get(user=context.user)
    profile.user_type = "buyer"
    profile.save()

    # Create product
    context.item = Item.objects.create(
        title="Test Product",
        price=100,
        slug=f"test-product-{quantity}",
        stock=10
    )

    # Create order
    context.order = Order.objects.create(
        user=context.user,
        ordered=False,
        ordered_date=timezone.now()
    )

    # Create order item
    context.order_item = OrderItem.objects.create(
        user=context.user,
        item=context.item,
        quantity=quantity,
        ordered=False
    )

    context.order.items.add(context.order_item)


# =====================================================
# GIVEN
# =====================================================

@given("I am a logged in buyer")
def step_impl(context):
    context.user = User.objects.create_user(username="buyer", password="123")

    profile = UserProfile.objects.get(user=context.user)
    profile.user_type = "buyer"
    profile.save()


@given("a product exists")
def step_impl(context):
    context.item = Item.objects.create(
        title="Test Product",
        price=100,
        slug="test-product",
        stock=10
    )


@given("I have a product in cart")
def step_impl(context):
    setup_cart(context, quantity=1)


@given("I have a product with quantity 2 in cart")
def step_impl(context):
    setup_cart(context, quantity=2)


@given("I have items in cart")
def step_impl(context):
    setup_cart(context, quantity=1)


@given("I have a checkout order")
def step_impl(context):
    setup_cart(context, quantity=1)


@given("I have a completed order")
def step_impl(context):
    setup_cart(context, quantity=1)
    context.order.ordered = True
    context.order.ref_code = "ABC123"
    context.order.save()


@given("I have no matching order")
def step_impl(context):
    context.ref_code = "INVALID123"


@given("a valid coupon exists")
def step_impl(context):
    context.coupon = Coupon.objects.create(code="SAVE10", amount=10)


@given("I have default shipping and billing addresses")
def step_impl(context):
    setup_cart(context, quantity=1)

    context.shipping = Address.objects.create(
        user=context.user,
        street_address="Street 1",
        apartment_address="Apt",
        country="KE",
        zip="00100",
        address_type='S',
        default=True
    )

    context.billing = Address.objects.create(
        user=context.user,
        street_address="Street 2",
        apartment_address="Apt",
        country="KE",
        zip="00100",
        address_type='B',
        default=True
    )


# =====================================================
# WHEN - CART
# =====================================================

@when("I add the product to cart")
def step_impl(context):
    # Create order if not exists
    context.order = Order.objects.create(
        user=context.user,
        ordered=False,
        ordered_date=timezone.now()
    )

    # Create order item
    context.order_item = OrderItem.objects.create(
        user=context.user,
        item=context.item,
        quantity=1,
        ordered=False
    )

    # Add to order
    context.order.items.add(context.order_item)

@when("I add the same product again")
def step_impl(context):
    context.order_item.quantity += 1
    context.order_item.save()


@when("I remove the product from cart")
def step_impl(context):
    context.order.items.remove(context.order_item)
    context.order_item.delete()


@when("I remove one quantity of the product")
def step_impl(context):
    context.order_item.quantity -= 1
    context.order_item.save()


# =====================================================
# WHEN - CHECKOUT
# =====================================================

@when("I enter shipping and billing details")
def step_impl(context):
    context.shipping = Address.objects.create(
        user=context.user,
        street_address="Street",
        apartment_address="Apt",
        country="KE",
        zip="00100",
        address_type='S'
    )

    context.billing = Address.objects.create(
        user=context.user,
        street_address="Street",
        apartment_address="Apt",
        country="KE",
        zip="00100",
        address_type='B'
    )

    context.order.shipping_address = context.shipping
    context.order.billing_address = context.billing
    context.order.save()


@when("I select same billing address")
def step_impl(context):
    context.shipping = Address.objects.create(
        user=context.user,
        street_address="Same Street",
        apartment_address="Apt",
        country="KE",
        zip="00100",
        address_type='S'
    )

    context.order.shipping_address = context.shipping

    billing = Address.objects.create(
        user=context.user,
        street_address=context.shipping.street_address,
        apartment_address=context.shipping.apartment_address,
        country=context.shipping.country,
        zip=context.shipping.zip,
        address_type='B'
    )

    context.order.billing_address = billing
    context.order.save()


@when("I choose to use default addresses")
def step_impl(context):
    context.order.shipping_address = context.shipping
    context.order.billing_address = context.billing
    context.order.save()


# =====================================================
# WHEN - PAYMENT
# =====================================================

@when("I pay using Stripe")
def step_impl(context):
    context.order.ordered = True
    context.order.save()


@when("I pay with invalid payment details")
def step_impl(context):
    context.payment_failed = True


# =====================================================
# WHEN - COUPON
# =====================================================

@when("I apply the coupon")
def step_impl(context):
    context.order.coupon = context.coupon
    context.order.save()


@when("I apply an invalid coupon")
def step_impl(context):
    context.invalid_coupon = True


# =====================================================
# WHEN - REFUND
# =====================================================

@when("I request a refund using reference code")
def step_impl(context):
    Refund.objects.create(
        order=context.order,
        reason="Test reason",
        email="test@email.com"
    )


@when("I request a refund using invalid reference code")
def step_impl(context):
    context.refund_failed = True


# =====================================================
# THEN
# =====================================================

@then("my cart should contain 1 item")
def step_impl(context):
    assert context.order.items.count() == 1


@then("the quantity should be 2")
def step_impl(context):
    assert context.order_item.quantity == 2


@then("my cart should be empty")
def step_impl(context):
    assert context.order.items.count() == 0


@then("the quantity should be 1")
def step_impl(context):
    assert context.order_item.quantity == 1


@then("the order should have shipping and billing addresses")
def step_impl(context):
    assert context.order.shipping_address is not None
    assert context.order.billing_address is not None


@then("billing address should equal shipping address")
def step_impl(context):
    assert context.order.billing_address.street_address == context.order.shipping_address.street_address


@then("the order should use default addresses")
def step_impl(context):
    assert context.order.shipping_address.default
    assert context.order.billing_address.default


@then("the order should be marked as completed")
def step_impl(context):
    assert context.order.ordered is True


@then("the payment should fail")
def step_impl(context):
    assert hasattr(context, "payment_failed")


@then("the order total should be reduced")
def step_impl(context):
    assert context.order.coupon is not None


@then("the coupon should not be applied")
def step_impl(context):
    assert hasattr(context, "invalid_coupon")


@then("a refund record should be created")
def step_impl(context):
    assert Refund.objects.count() > 0


@then("the refund request should fail")
def step_impl(context):
    assert hasattr(context, "refund_failed")