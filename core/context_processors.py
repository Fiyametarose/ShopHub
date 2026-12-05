from django.conf import settings


def shophub_demo_mode(request):
    return {'SHOPHUB_DEMO_MODE': getattr(settings, 'SHOPHUB_DEMO_MODE', False)}
