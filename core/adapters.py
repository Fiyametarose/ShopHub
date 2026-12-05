from allauth.account.adapter import DefaultAccountAdapter
from .models import UserProfile


class AccountAdapter(DefaultAccountAdapter):
    """
    Custom allauth adapter.
    Handles seller/buyer role + store details at signup.
    The post_save signal on User already creates a bare UserProfile,
    so we get_or_create here to avoid IntegrityError.
    """

    def save_user(self, request, user, form, commit=True):
        user = super().save_user(request, user, form, commit=commit)

        role             = request.POST.get('user_role', 'buyer')
        store_name       = request.POST.get('store_name', '').strip()
        store_description = request.POST.get('store_description', '').strip()

        # get_or_create is safe even if the signal already created it
        profile, _ = UserProfile.objects.get_or_create(user=user)

        profile.user_type = 'seller' if role == 'seller' else 'buyer'
        if role == 'seller' and store_name:
            profile.store_name = store_name
        if role == 'seller' and store_description:
            profile.store_description = store_description

        profile.save()
        return user

    def get_login_redirect_url(self, request):
        """Sellers → dashboard, buyers → home."""
        try:
            if request.user.userprofile.is_seller():
                return '/seller/dashboard/'
        except Exception:
            pass
        return '/'
