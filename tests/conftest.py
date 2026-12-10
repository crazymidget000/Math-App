import os

import pytest

# Playwright's sync API keeps an asyncio loop running in the test thread, which makes Django
# refuse ORM calls from that thread (SynchronousOnlyOperation). Browser tests read the test
# database directly, so allow it for the test process only. The app itself never sets this.
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")


@pytest.fixture(autouse=True)
def _plain_static_storage(settings):
    # The manifest storage used in deploys needs collectstatic to have run first.
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }


@pytest.fixture(autouse=True)
def _no_real_openrouter(settings, monkeypatch):
    # No test may reach OpenRouter: start unconfigured, and fail loudly on any unmocked call.
    # Tests that need a provider install their own fake `httpx.post` (see tests/test_tutor.py).
    settings.OPENROUTER_API_KEY = ""
    settings.OPENROUTER_MODEL = ""
    settings.AI_DAILY_HINT_LIMIT = 10

    def blocked(*args, **kwargs):
        raise AssertionError("Real OpenRouter call attempted in a test")

    monkeypatch.setattr("apps.tutor.client.httpx.post", blocked)
