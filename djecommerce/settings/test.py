from .base import *

DEBUG = False

# Use in‑memory SQLite for speed
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

# Dummy Stripe keys to avoid AttributeError during import
STRIPE_PUBLIC_KEY = 'pk_test_dummy'
STRIPE_SECRET_KEY = 'sk_test_dummy'

if (
    (STRIPE_PUBLIC_KEY and not STRIPE_PUBLIC_KEY.startswith('pk_test_'))
    or (STRIPE_SECRET_KEY and not STRIPE_SECRET_KEY.startswith('sk_test_'))
):
    raise RuntimeError('Only Stripe test-mode keys are allowed.')

# Use console email backend
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'