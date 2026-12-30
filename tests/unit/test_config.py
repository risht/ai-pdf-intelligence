from app.core.config import settings


def test_application_settings_are_loaded():
    assert settings.APP_NAME
    assert settings.APP_VERSION
    assert isinstance(settings.DEBUG, bool)


def test_data_directories_are_configured():
    assert settings.INPUT_DIR
    assert settings.OUTPUT_DIR