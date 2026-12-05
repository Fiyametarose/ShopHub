import pytest
from django.contrib.auth.models import User
from core.adapters import AccountAdapter
from core.models import UserProfile


class DummyRequest:
    def __init__(self, post_data=None, user=None):
        self.POST = post_data or {}
        self.user = user


class DummyForm:
    cleaned_data = {
        "username": "test",
        "email": "test@test.com",
        "password1": "123456"
    }


@pytest.mark.django_db
class TestAccountAdapter:

    def test_save_user_buyer_default(self):
        adapter = AccountAdapter()

        user = User(username="buyer_user")

        request = DummyRequest(post_data={})

        user = adapter.save_user(request, user, form=DummyForm(), commit=True)

        profile = UserProfile.objects.get(user=user)

        assert profile.user_type == "buyer"

    def test_save_user_seller_full(self):
        adapter = AccountAdapter()

        user = User(username="seller_user")

        request = DummyRequest(post_data={
            "user_role": "seller",
            "store_name": "My Store",
            "store_description": "Desc"
        })

        user = adapter.save_user(request, user, form=DummyForm(), commit=True)

        profile = UserProfile.objects.get(user=user)

        assert profile.user_type == "seller"
        assert profile.store_name == "My Store"
        assert profile.store_description == "Desc"

    def test_save_user_seller_without_store_name(self):
        adapter = AccountAdapter()

        user = User(username="seller_no_name")

        request = DummyRequest(post_data={
            "user_role": "seller",
            "store_description": "Only desc"
        })

        user = adapter.save_user(request, user, form=DummyForm(), commit=True)

        profile = UserProfile.objects.get(user=user)

        assert profile.user_type == "seller"
        assert profile.store_name == "" or profile.store_name is None

    def test_save_user_seller_without_description(self):
        adapter = AccountAdapter()

        user = User(username="seller_no_desc")

        request = DummyRequest(post_data={
            "user_role": "seller",
            "store_name": "Store Only"
        })

        user = adapter.save_user(request, user, form=DummyForm(), commit=True)

        profile = UserProfile.objects.get(user=user)

        assert profile.user_type == "seller"
        assert profile.store_name == "Store Only"

    def test_save_user_existing_profile(self):
        adapter = AccountAdapter()

        user = User.objects.create_user(username="existing", password="123")

        # profile already exists from signal
        request = DummyRequest(post_data={
            "user_role": "seller",
            "store_name": "Existing Store"
        })

        user = adapter.save_user(request, user, form=DummyForm(), commit=True)

        profile = UserProfile.objects.get(user=user)

        assert profile.store_name == "Existing Store"

    def test_redirect_seller(self):
        adapter = AccountAdapter()

        user = User.objects.create_user(username="seller", password="123")

        # FORCE correct relation update
        user.userprofile.user_type = "seller"
        user.userprofile.save()

        request = DummyRequest(user=user)

        url = adapter.get_login_redirect_url(request)

        assert url == "/seller/dashboard/"

    def test_redirect_buyer(self):
        adapter = AccountAdapter()

        user = User.objects.create_user(username="buyer", password="123")

        user.userprofile.user_type = "buyer"
        user.userprofile.save()

        request = DummyRequest(user=user)

        url = adapter.get_login_redirect_url(request)

        assert url == "/"

    def test_redirect_exception(self):
        adapter = AccountAdapter()

        user = User.objects.create_user(username="no_profile", password="123")

        request = DummyRequest(user=user)

        url = adapter.get_login_redirect_url(request)

        assert url == "/"
def test_redirect_no_userprofile_attr():
    adapter = AccountAdapter()

    class BrokenUser:
        pass

    request = DummyRequest(user=BrokenUser())

    url = adapter.get_login_redirect_url(request)

    assert url == "/"