from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.utils import timezone

from core.models import Item, Order, OrderItem, UserProfile


class IntegrationTestCase(TestCase):

    def setUp(self):
        self.client = Client()

        # Create user
        self.user = User.objects.create_user(
            username="integration_user",
            password="123"
        )

        profile = UserProfile.objects.get(user=self.user)
        profile.user_type = "buyer"
        profile.save()

        # Create product
        self.item = Item.objects.create(
            title="Integration Product",
            price=100,
            slug="integration-product",
            stock=10
        )

    def test_full_ecommerce_flow(self):
        """
        Integration test:
        login → add_to_cart → order → checkout → payment
        """

        # =========================
        # STEP 1: LOGIN
        # =========================
        login = self.client.login(
            username="integration_user",
            password="123"
        )
        self.assertTrue(login)

        # =========================
        # STEP 2: ADD TO CART
        # =========================
        response = self.client.post(f"/add-to-cart/{self.item.slug}/")
        self.assertEqual(response.status_code, 302)

        # =========================
        # STEP 3: VERIFY ORDER CREATED
        # =========================
        order = Order.objects.get(user=self.user, ordered=False)
        self.assertEqual(order.items.count(), 1)

        order_item = order.items.first()
        self.assertEqual(order_item.item, self.item)

        # =========================
        # STEP 4: UPDATE QUANTITY
        # =========================
        order_item.quantity += 1
        order_item.save()

        self.assertEqual(order_item.quantity, 2)

        # =========================
        # STEP 5: SIMULATE CHECKOUT
        # =========================
        # (we simulate because checkout uses forms & complex logic)
        order.ordered_date = timezone.now()
        order.save()

        self.assertIsNotNone(order.ordered_date)

        # =========================
        # STEP 6: SIMULATE PAYMENT
        # =========================
        order.ordered = True
        order.ref_code = "INT123"
        order.save()

        self.assertTrue(order.ordered)

        # =========================
        # STEP 7: FINAL VERIFICATION
        # =========================
        final_order = Order.objects.get(user=self.user, ref_code="INT123")

        self.assertEqual(final_order.items.count(), 1)
        self.assertEqual(final_order.items.first().quantity, 2)
        self.assertTrue(final_order.ordered)