from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from core.models import Item, OrderItem, Order, Coupon
from django.utils import timezone
from django.core.files.base import ContentFile
import random
import io
from PIL import Image, ImageDraw, ImageFont

User = get_user_model()


class Command(BaseCommand):
    help = 'Populate database with dummy e-commerce data'

    def create_placeholder_image(self, color, text):
        """Create a simple placeholder image"""
        img = Image.new('RGB', (400, 400), color=color)
        draw = ImageDraw.Draw(img)
        
        # Add text to image
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
        except:
            font = ImageFont.load_default()
        
        # Center the text
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        position = ((400 - text_width) / 2, (400 - text_height) / 2)
        
        draw.text(position, text, fill='white', font=font)
        
        # Save to bytes
        img_io = io.BytesIO()
        img.save(img_io, format='PNG')
        img_io.seek(0)
        
        return ContentFile(img_io.read(), name=f'{text.lower().replace(" ", "_")}.png')

    def handle(self, *args, **kwargs):
        self.stdout.write('Creating dummy data...')

        # Create demo users
        users_data = [
            {'username': 'demo', 'email': 'demo@example.com'},
            {'username': 'john', 'email': 'john@example.com'},
            {'username': 'jane', 'email': 'jane@example.com'},
        ]

        users = []
        for user_data in users_data:
            user, created = User.objects.get_or_create(
                username=user_data['username'],
                email=user_data['email']
            )
            user.set_unusable_password()
            user.save(update_fields=['password'])
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created user: {user.username}'))
            users.append(user)

        # Create coupons
        coupons_data = [
            {'code': 'WELCOME10', 'amount': 10.00},
            {'code': 'SAVE20', 'amount': 20.00},
            {'code': 'SPRING15', 'amount': 15.00},
        ]

        for coupon_data in coupons_data:
            coupon, created = Coupon.objects.get_or_create(
                code=coupon_data['code'],
                defaults={'amount': coupon_data['amount']}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created coupon: {coupon.code}'))

        # Create products
        products_data = [
            # Shirts
            {
                'title': 'Classic White Shirt',
                'price': 49.99,
                'discount_price': 39.99,
                'category': 'S',
                'label': 'P',
                'slug': 'classic-white-shirt',
                'description': 'A timeless classic white shirt made from premium cotton. Perfect for any occasion.',
                'color': '#FFFFFF'
            },
            {
                'title': 'Blue Denim Shirt',
                'price': 59.99,
                'discount_price': None,
                'category': 'S',
                'label': 'S',
                'slug': 'blue-denim-shirt',
                'description': 'Stylish denim shirt with a modern fit. Great for casual outings.',
                'color': '#4A90E2'
            },
            {
                'title': 'Black Formal Shirt',
                'price': 69.99,
                'discount_price': 54.99,
                'category': 'S',
                'label': 'D',
                'slug': 'black-formal-shirt',
                'description': 'Elegant black shirt for formal events and business meetings.',
                'color': '#2C3E50'
            },
            {
                'title': 'Striped Casual Shirt',
                'price': 44.99,
                'discount_price': None,
                'category': 'S',
                'label': 'P',
                'slug': 'striped-casual-shirt',
                'description': 'Comfortable striped shirt perfect for everyday wear.',
                'color': '#E74C3C'
            },
            {
                'title': 'Linen Summer Shirt',
                'price': 55.99,
                'discount_price': 45.99,
                'category': 'S',
                'label': 'S',
                'slug': 'linen-summer-shirt',
                'description': 'Breathable linen shirt ideal for hot summer days.',
                'color': '#F39C12'
            },
            
            # Sport wear
            {
                'title': 'Running Track Jacket',
                'price': 79.99,
                'discount_price': 64.99,
                'category': 'SW',
                'label': 'P',
                'slug': 'running-track-jacket',
                'description': 'Lightweight jacket designed for runners. Features moisture-wicking technology.',
                'color': '#9B59B6'
            },
            {
                'title': 'Yoga Pants',
                'price': 54.99,
                'discount_price': None,
                'category': 'SW',
                'label': 'S',
                'slug': 'yoga-pants',
                'description': 'Flexible and comfortable yoga pants with high waistband.',
                'color': '#1ABC9C'
            },
            {
                'title': 'Performance T-Shirt',
                'price': 29.99,
                'discount_price': 24.99,
                'category': 'SW',
                'label': 'D',
                'slug': 'performance-tshirt',
                'description': 'Quick-dry performance t-shirt for intense workouts.',
                'color': '#3498DB'
            },
            {
                'title': 'Athletic Shorts',
                'price': 39.99,
                'discount_price': None,
                'category': 'SW',
                'label': 'P',
                'slug': 'athletic-shorts',
                'description': 'Comfortable athletic shorts with breathable fabric.',
                'color': '#E67E22'
            },
            {
                'title': 'Sports Hoodie',
                'price': 69.99,
                'discount_price': 59.99,
                'category': 'SW',
                'label': 'S',
                'slug': 'sports-hoodie',
                'description': 'Cozy sports hoodie perfect for warm-ups and cool-downs.',
                'color': '#95A5A6'
            },
            
            # Outwear
            {
                'title': 'Winter Parka',
                'price': 149.99,
                'discount_price': 119.99,
                'category': 'OW',
                'label': 'P',
                'slug': 'winter-parka',
                'description': 'Warm winter parka with fur-lined hood and multiple pockets.',
                'color': '#34495E'
            },
            {
                'title': 'Leather Jacket',
                'price': 199.99,
                'discount_price': None,
                'category': 'OW',
                'label': 'D',
                'slug': 'leather-jacket',
                'description': 'Classic leather jacket with premium quality leather.',
                'color': '#7F8C8D'
            },
            {
                'title': 'Rain Windbreaker',
                'price': 89.99,
                'discount_price': 74.99,
                'category': 'OW',
                'label': 'S',
                'slug': 'rain-windbreaker',
                'description': 'Waterproof windbreaker perfect for rainy days.',
                'color': '#16A085'
            },
            {
                'title': 'Denim Jacket',
                'price': 79.99,
                'discount_price': None,
                'category': 'OW',
                'label': 'P',
                'slug': 'denim-jacket',
                'description': 'Timeless denim jacket that never goes out of style.',
                'color': '#2980B9'
            },
            {
                'title': 'Bomber Jacket',
                'price': 109.99,
                'discount_price': 89.99,
                'category': 'OW',
                'label': 'D',
                'slug': 'bomber-jacket',
                'description': 'Stylish bomber jacket with ribbed cuffs and hem.',
                'color': '#C0392B'
            },
        ]

        items = []
        for product_data in products_data:
            color = product_data.pop('color')
            item, created = Item.objects.get_or_create(
                slug=product_data['slug'],
                defaults=product_data
            )
            
            if created:
                # Create and attach placeholder image
                img = self.create_placeholder_image(color, product_data['title'][:15])
                item.image.save(f"{product_data['slug']}.png", img, save=True)
                self.stdout.write(self.style.SUCCESS(f'Created product: {item.title}'))
            
            items.append(item)

        # Create carts with items for demo users
        demo_user = users[0]  # demo user
        
        # Create an active order (cart) for demo user
        order, created = Order.objects.get_or_create(
            user=demo_user,
            ordered=False,
            defaults={'ordered_date': timezone.now()}
        )
        
        if created or order.items.count() == 0:
            # Add random items to cart
            cart_items = random.sample(items, min(5, len(items)))
            
            for item in cart_items:
                order_item, _ = OrderItem.objects.get_or_create(
                    item=item,
                    user=demo_user,
                    ordered=False,
                    defaults={'quantity': random.randint(1, 3)}
                )
                order.items.add(order_item)
            
            order.save()
            self.stdout.write(self.style.SUCCESS(f'Created cart for {demo_user.username} with {len(cart_items)} items'))

        # Create another user with cart
        john_user = users[1]
        order2, created = Order.objects.get_or_create(
            user=john_user,
            ordered=False,
            defaults={'ordered_date': timezone.now()}
        )
        
        if created or order2.items.count() == 0:
            cart_items = random.sample(items, min(3, len(items)))
            
            for item in cart_items:
                order_item, _ = OrderItem.objects.get_or_create(
                    item=item,
                    user=john_user,
                    ordered=False,
                    defaults={'quantity': random.randint(1, 2)}
                )
                order2.items.add(order_item)
            
            order2.save()
            self.stdout.write(self.style.SUCCESS(f'Created cart for {john_user.username} with {len(cart_items)} items'))

        self.stdout.write(self.style.SUCCESS('Successfully populated dummy data!'))
        self.stdout.write(
            self.style.WARNING('Seeded accounts have unusable passwords; no demo logins are provided.')
        )
        self.stdout.write(self.style.WARNING('\nCoupon Codes:'))
        self.stdout.write('WELCOME10 - $10 off')
        self.stdout.write('SAVE20 - $20 off')
        self.stdout.write('SPRING15 - $15 off')
