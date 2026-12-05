import os

from decouple import config

from .base import *


DEBUG = False
SECRET_KEY = config('SECRET_KEY', default='')
if not SECRET_KEY:
    raise RuntimeError('The public demo requires a generated SECRET_KEY.')

RENDER_EXTERNAL_HOSTNAME = os.environ.get('RENDER_EXTERNAL_HOSTNAME', '')
ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver']
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': config(
            'DATABASE_PATH',
            default=os.path.join(BASE_DIR, 'demo.sqlite3'),
        ),
    }
}

SHOPHUB_DEMO_MODE = True
STRIPE_PUBLIC_KEY = ''
STRIPE_SECRET_KEY = ''
EMAIL_BACKEND = 'django.core.mail.backends.dummy.EmailBackend'

MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')
STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = bool(RENDER_EXTERNAL_HOSTNAME)
SESSION_COOKIE_SECURE = bool(RENDER_EXTERNAL_HOSTNAME)
CSRF_COOKIE_SECURE = bool(RENDER_EXTERNAL_HOSTNAME)
CSRF_TRUSTED_ORIGINS = (
    [f'https://{RENDER_EXTERNAL_HOSTNAME}']
    if RENDER_EXTERNAL_HOSTNAME
    else []
)
SECURE_HSTS_SECONDS = 31536000 if RENDER_EXTERNAL_HOSTNAME else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = bool(RENDER_EXTERNAL_HOSTNAME)
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
