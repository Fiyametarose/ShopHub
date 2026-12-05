from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='order_status',
            field=models.CharField(
                choices=[
                    ('processing', 'Processing'),
                    ('confirmed',  'Confirmed'),
                    ('packed',     'Packed'),
                    ('shipped',    'Shipped'),
                    ('delivered',  'Delivered'),
                ],
                default='processing',
                max_length=20,
            ),
        ),
    ]
