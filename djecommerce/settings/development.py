from .base import *

DEBUG = True
ALLOWED_HOSTS = ['127.0.0.1']

# INSTALLED_APPS += [
#     'debug_toolbar'
# ]

# MIDDLEWARE += ['debug_toolbar.middleware.DebugToolbarMiddleware', ]

# # DEBUG TOOLBAR SETTINGS

# DEBUG_TOOLBAR_PANELS = [
#     'debug_toolbar.panels.versions.VersionsPanel',
#     'debug_toolbar.panels.timer.TimerPanel',
#     'debug_toolbar.panels.settings.SettingsPanel',
#     'debug_toolbar.panels.headers.HeadersPanel',
#     'debug_toolbar.panels.request.RequestPanel',
#     'debug_toolbar.panels.sql.SQLPanel',
#     'debug_toolbar.panels.staticfiles.StaticFilesPanel',
#     'debug_toolbar.panels.templates.TemplatesPanel',
#     'debug_toolbar.panels.cache.CachePanel',
#     'debug_toolbar.panels.signals.SignalsPanel',
#     'debug_toolbar.panels.logging.LoggingPanel',
#     'debug_toolbar.panels.redirects.RedirectsPanel',
# ]


def show_toolbar(request):
    return True


# DEBUG_TOOLBAR_CONFIG = {
#     'INTERCEPT_REDIRECTS': False,
#     'SHOW_TOOLBAR_CALLBACK': show_toolbar
# }

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.path.join(BASE_DIR, 'db.sqlite3'),
    }
}

# Email Backend - Use console for development (no SMTP needed)
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

STRIPE_PUBLIC_KEY = config('STRIPE_TEST_PUBLIC_KEY', default='')
STRIPE_SECRET_KEY = config('STRIPE_TEST_SECRET_KEY', default='')
if (
    (STRIPE_PUBLIC_KEY and not STRIPE_PUBLIC_KEY.startswith('pk_test_'))
    or (STRIPE_SECRET_KEY and not STRIPE_SECRET_KEY.startswith('sk_test_'))
):
    raise RuntimeError('Only Stripe test-mode keys are allowed.')
import sys



# Disable debug toolbar during tests
if "pytest" in sys.argv or "test" in sys.argv:
    INSTALLED_APPS = [
        app for app in INSTALLED_APPS
        if app != "debug_toolbar"
    ]

    MIDDLEWARE = [
        mw for mw in MIDDLEWARE
        if mw != "debug_toolbar.middleware.DebugToolbarMiddleware"
    ]