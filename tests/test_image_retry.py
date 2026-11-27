"""Inbound image download: transient errors are retried, persistent ones return None."""
import os
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

if not os.environ.get("HERMES_TEST_SOURCE"):
    pytest.skip("Use scripts/test_with_hermes.py with the actual Hermes runtime", allow_module_level=True)

from hermes_teams import adapter as adapter_module
from hermes_teams.adapter import TeamsAdapter

URL = "https://smba.trafficmanager.net/emea/tenant/v3/attachments/abc/views/original"
ATT = SimpleNamespace(content_url=URL, content_type="image/png", name="shot.png", content=None)


def fake(fetch):
    return SimpleNamespace(_fetch_attachment_bytes=fetch)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(adapter_module.asyncio, "sleep", AsyncMock())


async def test_retry_succeeds_after_connect_error(monkeypatch):
    fetch = AsyncMock(side_effect=[httpx.ConnectError("boom"), b"png-bytes"])
    cached = SimpleNamespace(path="/cache/shot.png", media_type="image/png")
    monkeypatch.setattr(adapter_module, "cache_media_bytes_async", AsyncMock(return_value=cached))
    result = await TeamsAdapter._cache_attachment(fake(fetch), ATT)
    assert result == ("/cache/shot.png", "image/png", "image")
    assert fetch.await_count == 2


async def test_gives_up_after_max_attempts():
    fetch = AsyncMock(side_effect=httpx.ConnectError("boom"))
    assert await TeamsAdapter._cache_attachment(fake(fetch), ATT) is None
    assert fetch.await_count == adapter_module._IMAGE_DOWNLOAD_ATTEMPTS
