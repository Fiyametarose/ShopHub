import random

from django.conf import settings
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from core.models import Item, OrderItem, Order, Coupon, UserProfile
from django.utils import timezone
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw
from io import BytesIO

User = get_user_model()


class Command(BaseCommand):
    help = 'Populate database with multi-vendor e-commerce dummy data'

    def create_placeholder_image(self, text):
        image = Image.new('RGB', (600, 600), '#E2E8F0')
        draw = ImageDraw.Draw(image)
        label = 'DEMO PLACEHOLDER'
        draw.rectangle((0, 0, 599, 599), outline='#64748B', width=4)
        draw.text((300, 275), label, fill='#334155', anchor='mm')
        draw.text((300, 320), text[:35], fill='#334155', anchor='mm')
        output = BytesIO()
        image.save(output, format='PNG')
        return ContentFile(output.getvalue())

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS('Creating enhanced multi-vendor dummy data...'))

        # Create buyer users
        buyers_data = [
            {'username': 'buyer1', 'email': 'buyer1@example.com', 'first_name': 'John', 'last_name': 'Doe'},
            {'username': 'buyer2', 'email': 'buyer2@example.com', 'first_name': 'Jane', 'last_name': 'Smith'},
            {'username': 'alice', 'email': 'alice@example.com', 'first_name': 'Alice', 'last_name': 'Johnson'},
        ]

        buyers = []
        for buyer_data in buyers_data:
            user, created = User.objects.get_or_create(
                username=buyer_data['username'],
                email=buyer_data['email'],
                defaults={
                    'first_name': buyer_data['first_name'],
                    'last_name': buyer_data['last_name']
                }
            )
            user.set_unusable_password()
            user.save(update_fields=['password'])
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created buyer: {user.username}'))
            
            # Ensure UserProfile exists and set as buyer
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.user_type = 'buyer'
            profile.save()
            buyers.append(user)

        # Create seller users
        sellers_data = [
            {
                'username': 'seller1',
                'email': 'seller1@example.com',
                'first_name': 'Fashion',
                'last_name': 'Store',
                'store_name': 'Fashion Hub',
                'store_description': 'Your one-stop shop for trendy fashion'
            },
            {
                'username': 'seller2',
                'email': 'seller2@example.com',
                'first_name': 'Sports',
                'last_name': 'World',
                'store_name': 'Active Lifestyle',
                'store_description': 'Premium sportswear and activewear'
            },
            {
                'username': 'seller3',
                'email': 'seller3@example.com',
                'first_name': 'Outdoor',
                'last_name': 'Gear',
                'store_name': 'Adventure Outfitters',
                'store_description': 'Quality outdoor clothing and gear'
            },
        ]

        sellers = []
        for seller_data in sellers_data:
            user, created = User.objects.get_or_create(
                username=seller_data['username'],
                email=seller_data['email'],
                defaults={
                    'first_name': seller_data['first_name'],
                    'last_name': seller_data['last_name']
                }
            )
            user.set_unusable_password()
            user.save(update_fields=['password'])
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created seller: {user.username}'))
            
            # Ensure UserProfile exists and set as seller
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.user_type = 'seller'
            profile.store_name = seller_data['store_name']
            profile.store_description = seller_data['store_description']
            profile.save()
            sellers.append(user)

        # Create coupons
        coupons_data = [
            {'code': 'WELCOME10', 'amount': 10.00},
            {'code': 'SAVE20', 'amount': 20.00},
            {'code': 'SPRING15', 'amount': 15.00},
            {'code': 'MEGA50', 'amount': 50.00},
        ]

        for coupon_data in coupons_data:
            coupon, created = Coupon.objects.get_or_create(
                code=coupon_data['code'],
                defaults={'amount': coupon_data['amount']}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created coupon: {coupon.code}'))

        # Enhanced products use self-generated demonstration placeholders.
        products_data = [
            # SHIRTS (Category 'S') - Seller 1
            {
                'title': 'Classic White Oxford Shirt',
                'price': 49.99,
                'discount_price': 39.99,
                'category': 'S',
                'label': 'P',
                'slug': 'classic-white-oxford-shirt',
                'description': 'A timeless classic white Oxford shirt made from 100% premium cotton. Perfect for business meetings or casual outings. Features button-down collar and chest pocket.',
                'stock': 50,
                'seller': sellers[0]
            },
            {
                'title': 'Navy Blue Formal Shirt',
                'price': 59.99,
                'discount_price': None,
                'category': 'S',
                'label': 'S',
                'slug': 'navy-blue-formal-shirt',
                'description': 'Elegant navy blue formal shirt with modern slim fit. Wrinkle-resistant fabric perfect for professionals. Includes mother of pearl buttons.',
                'stock': 35,
                'seller': sellers[0]
            },
            {
                'title': 'Denim Casual Shirt',
                'price': 44.99,
                'discount_price': 34.99,
                'category': 'S',
                'label': 'D',
                'slug': 'denim-casual-shirt',
                'description': 'Versatile denim shirt perfect for casual weekends. Medium wash with vintage buttons. Comfortable and durable.',
                'stock': 40,
                'seller': sellers[0]
            },
            {
                'title': 'Striped Business Shirt',
                'price': 54.99,
                'discount_price': None,
                'category': 'S',
                'label': 'P',
                'slug': 'striped-business-shirt',
                'description': 'Professional striped shirt with a modern fit. Blue and white stripes add subtle style to your business wardrobe.',
                'stock': 30,
                'seller': sellers[0]
            },
            {
                'title': 'Linen Summer Shirt',
                'price': 64.99,
                'discount_price': 54.99,
                'category': 'S',
                'label': 'S',
                'slug': 'linen-summer-shirt',
                'description': 'Breathable linen shirt perfect for hot summer days. Natural fabric keeps you cool and comfortable. Available in light beige.',
                'stock': 25,
                'seller': sellers[0]
            },

            # SPORT WEAR (Category 'SW') - Seller 2
            {
                'title': 'Performance Running Shorts',
                'price': 34.99,
                'discount_price': 27.99,
                'category': 'SW',
                'label': 'P',
                'slug': 'performance-running-shorts',
                'description': 'Lightweight running shorts with moisture-wicking technology. Built-in compression liner and multiple pockets for essentials.',
                'stock': 60,
                'seller': sellers[1]
            },
            {
                'title': 'Athletic Training Pants',
                'price': 54.99,
                'discount_price': None,
                'category': 'SW',
                'label': 'S',
                'slug': 'athletic-training-pants',
                'description': 'Flexible training pants designed for high-intensity workouts. Tapered fit with ankle zippers for easy on/off.',
                'stock': 45,
                'seller': sellers[1]
            },
            {
                'title': 'Compression Workout Shirt',
                'price': 39.99,
                'discount_price': 32.99,
                'category': 'SW',
                'label': 'D',
                'slug': 'compression-workout-shirt',
                'description': 'Compression fit shirt that supports muscles during intense training. Quick-dry fabric with UV protection.',
                'stock': 55,
                'seller': sellers[1]
            },
            {
                'title': 'Yoga Leggings Pro',
                'price': 49.99,
                'discount_price': None,
                'category': 'SW',
                'label': 'P',
                'slug': 'yoga-leggings-pro',
                'description': 'High-waisted yoga leggings with four-way stretch. Non-see-through fabric and hidden pocket for phone.',
                'stock': 40,
                'seller': sellers[1]
            },
            {
                'title': 'Sports Hoodie Elite',
                'price': 69.99,
                'discount_price': 59.99,
                'category': 'SW',
                'label': 'S',
                'slug': 'sports-hoodie-elite',
                'description': 'Premium sports hoodie with fleece lining. Perfect for warm-ups and cool-downs. Features kangaroo pocket and adjustable hood.',
                'stock': 35,
                'seller': sellers[1]
            },

            # OUTWEAR (Category 'OW') - Seller 3
            {
                'title': 'Winter Parka Coat',
                'price': 199.99,
                'discount_price': 159.99,
                'category': 'OW',
                'label': 'P',
                'slug': 'winter-parka-coat',
                'description': 'Heavy-duty winter parka with synthetic down insulation. Water-resistant outer shell and fur-trimmed hood. Multiple pockets for storage.',
                'stock': 20,
                'seller': sellers[2]
            },
            {
                'title': 'Leather Bomber Jacket',
                'price': 249.99,
                'discount_price': None,
                'category': 'OW',
                'label': 'D',
                'slug': 'leather-bomber-jacket',
                'description': 'Genuine leather bomber jacket with quilted lining. Classic design that never goes out of style. Available in black and brown.',
                'stock': 15,
                'seller': sellers[2]
            },
            {
                'title': 'Waterproof Rain Jacket',
                'price': 89.99,
                'discount_price': 74.99,
                'category': 'OW',
                'label': 'S',
                'slug': 'waterproof-rain-jacket',
                'description': 'Fully waterproof rain jacket with sealed seams. Lightweight and packable design. Adjustable hood and cuffs.',
                'stock': 50,
                'seller': sellers[2]
            },
            {
                'title': 'Denim Trucker Jacket',
                'price': 79.99,
                'discount_price': None,
                'category': 'OW',
                'label': 'P',
                'slug': 'denim-trucker-jacket',
                'description': 'Classic denim trucker jacket with vintage wash. Durable construction with button closure. Perfect layering piece.',
                'stock': 30,
                'seller': sellers[2]
            },
            {
                'title': 'Windbreaker Track Jacket',
                'price': 64.99,
                'discount_price': 54.99,
                'category': 'OW',
                'label': 'S',
                'slug': 'windbreaker-track-jacket',
                'description': 'Lightweight windbreaker perfect for outdoor activities. Wind and water resistant. Comes with storage pouch.',
                'stock': 40,
                'seller': sellers[2]
            },
        ]

        items = []
        for product_data in products_data:
            product_data.pop('image_url', None)
            seller = product_data.pop('seller')
            
            item, created = Item.objects.get_or_create(
                slug=product_data['slug'],
                defaults={**product_data, 'seller': seller}
            )
            
            if created and not getattr(settings, 'SHOPHUB_DEMO_MODE', False):
                item.image.save(
                    f"{product_data['slug']}.png",
                    self.create_placeholder_image(product_data['title']),
                    save=True,
                )
                self.stdout.write(self.style.SUCCESS(f'Created product: {item.title} (Seller: {seller.username})'))
            
            items.append(item)

        # Create shopping carts for buyers
        buyer1 = buyers[0]
        order1, created = Order.objects.get_or_create(
            user=buyer1,
            ordered=False,
            defaults={'ordered_date': timezone.now()}
        )
        
        if created or order1.items.count() == 0:
            cart_items = random.sample(items, min(5, len(items)))
            
            for item in cart_items:
                order_item, _ = OrderItem.objects.get_or_create(
                    item=item,
                    user=buyer1,
                    ordered=False,
                    defaults={'quantity': random.randint(1, 3)}
                )
                order1.items.add(order_item)
            
            order1.save()
            self.stdout.write(self.style.SUCCESS(f'Created cart for {buyer1.username} with {len(cart_items)} items'))

        buyer2 = buyers[1]
        order2, created = Order.objects.get_or_create(
            user=buyer2,
            ordered=False,
            defaults={'ordered_date': timezone.now()}
        )
        
        if created or order2.items.count() == 0:
            cart_items = random.sample(items, min(3, len(items)))
            
            for item in cart_items:
                order_item, _ = OrderItem.objects.get_or_create(
                    item=item,
                    user=buyer2,
                    ordered=False,
                    defaults={'quantity': random.randint(1, 2)}
                )
                order2.items.add(order_item)
            
            order2.save()
            self.stdout.write(self.style.SUCCESS(f'Created cart for {buyer2.username} with {len(cart_items)} items'))

        self.stdout.write(self.style.SUCCESS('\n=== SETUP COMPLETE ==='))
        self.stdout.write(
            self.style.WARNING('Seeded accounts have unusable passwords; no demo logins are provided.')
        )

        self.stdout.write(self.style.WARNING('\n🎫 COUPON CODES:'))
        self.stdout.write('WELCOME10 - $10 off')
        self.stdout.write('SAVE20 - $20 off')
        self.stdout.write('SPRING15 - $15 off')
        self.stdout.write('MEGA50 - $50 off')
