from django.conf import settings
from django.http import HttpResponseForbidden, HttpResponseNotAllowed


class ReadOnlyDemoMiddleware:
    disabled_paths = (
        '/accounts/',
        '/admin/',
        '/add-coupon/',
        '/add-to-cart/',
        '/become-seller/',
        '/checkout/',
        '/order-summary/',
        '/orders/',
        '/payment/',
        '/profile/',
        '/remove-from-cart/',
        '/remove-item-from-cart/',
        '/request-refund/',
        '/seller/',
    )
    allowed_methods = ('GET', 'HEAD', 'OPTIONS')

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not getattr(settings, 'SHOPHUB_DEMO_MODE', False):
            return self.get_response(request)

        if request.path.startswith(self.disabled_paths):
            return HttpResponseForbidden(
                'This route is unavailable in the read-only public demo.'
            )

        if request.method not in self.allowed_methods:
            return HttpResponseNotAllowed(
                self.allowed_methods,
                'The public demo accepts read-only requests.',
            )

        return self.get_response(request)
