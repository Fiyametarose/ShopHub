import dj_database_url

from .base import *

# Publication remains blocked; this only makes a future deploy fail closed.
DEBUG = False
SECRET_KEY = config('SECRET_KEY', default='')
if not SECRET_KEY:
    raise RuntimeError('SECRET_KEY must be configured outside source control.')

ALLOWED_HOSTS = [
    host.strip()
    for host in config('ALLOWED_HOSTS', default='').split(',')
    if host.strip()
]
if not ALLOWED_HOSTS:
    raise RuntimeError('ALLOWED_HOSTS must be configured for production.')

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

DATABASE_URL = config('DATABASE_URL', default='')
if not DATABASE_URL:
    raise RuntimeError('DATABASE_URL must point to a PostgreSQL database.')

DATABASES = {
    'default': dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=600,
        ssl_require=True,
    )
}
if DATABASES['default']['ENGINE'] != 'django.db.backends.postgresql':
    raise RuntimeError('Production requires PostgreSQL; SQLite is development-only.')

STRIPE_PUBLIC_KEY = config('STRIPE_TEST_PUBLIC_KEY', default='')
STRIPE_SECRET_KEY = config('STRIPE_TEST_SECRET_KEY', default='')

if (
    (STRIPE_PUBLIC_KEY and not STRIPE_PUBLIC_KEY.startswith('pk_test_'))
    or (STRIPE_SECRET_KEY and not STRIPE_SECRET_KEY.startswith('sk_test_'))
):
    raise RuntimeError('Only Stripe test-mode keys are allowed.')

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in config('CSRF_TRUSTED_ORIGINS', default='').split(',')
    if origin.strip()
]