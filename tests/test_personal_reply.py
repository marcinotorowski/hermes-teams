"""Regression: Teams rejects threaded replies in 1:1 chats (400). A reply in a personal chat must
be sent flat, and a channel reply must keep its thread."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from hermes_teams import adapter as teams_adapter


def _adapter_with_ref(chat_id: str, conv_type: str):
    adapter = teams_adapter.TeamsAdapter.__new__(teams_adapter.TeamsAdapter)
    adapter._conv_refs = {chat_id: SimpleNamespace(conversation=SimpleNamespace(conversation_type=conv_type))}
    adapter._sent_ids = []
    adapter._app = SimpleNamespace(
        reply=AsyncMock(return_value=SimpleNamespace(id="threaded-1")),
        send=AsyncMock(return_value=SimpleNamespace(id="flat-1")))
    return adapter


def test_personal_chat_detected():
    adapter = _adapter_with_ref("a:dm", "personal")
    assert adapter._is_personal_chat("a:dm") is True


def test_channel_chat_not_personal():
    adapter = _adapter_with_ref("19:chan@thread.tacv2", "channel")
    assert adapter._is_personal_chat("19:chan@thread.tacv2") is False


def test_unknown_chat_not_personal():
    adapter = _adapter_with_ref("a:dm", "personal")
    assert adapter._is_personal_chat("a:unknown") is False


@pytest.mark.asyncio
async def test_dm_reply_is_sent_flat_not_threaded():
    adapter = _adapter_with_ref("a:dm", "personal")
    result = await adapter.send("a:dm", "hello", reply_to="1794669680667")
    adapter._app.reply.assert_not_awaited()
    adapter._app.send.assert_awaited()
    assert result.success is True


@pytest.mark.asyncio
async def test_channel_reply_still_threaded():
    adapter = _adapter_with_ref("19:chan@thread.tacv2", "channel")
    await adapter.send("19:chan@thread.tacv2", "hello", reply_to="1794669680667")
    adapter._app.reply.assert_awaited()
