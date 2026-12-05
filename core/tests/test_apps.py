import pytest
from django.apps import apps


@pytest.mark.django_db
class TestCoreAppConfig:
    def test_core_config_name(self):
        """Test that CoreConfig is properly registered."""
        config = apps.get_app_config('core')
        assert config.name == 'core'

    def test_core_config_module(self):
        """Direct import to cover apps.py lines."""
        from core.apps import CoreConfig
        # The class is defined in apps.py; instantiating it isn't needed,
        # but the import itself executes the module.
        assert CoreConfig.__module__ == 'core.apps'