"""Contract tests: fail when the installed microsoft-teams-apps lacks a symbol the adapter uses.

Mocks hide SDK API drift (the removed ``App.activity_sender`` passed the fake-based tests), so
these tests import the real SDK and check each binding the adapter depends on.
"""
from __future__ import annotations

import importlib
import inspect

import pytest

pytest.importorskip("microsoft_teams.apps")

from hermes_teams import adapter as teams_adapter  # noqa: E402


def test_every_declared_sdk_symbol_exists():
    for module_name, names in teams_adapter._SDK_IMPORTS.items():
        module = importlib.import_module(module_name)
        for name in names:
            assert hasattr(module, name), f"{module_name}.{name} missing from installed SDK"


def test_send_or_update_activity_signature_matches_adapter_call():
    from microsoft_teams.apps.activity_send import send_or_update_activity

    params = list(inspect.signature(send_or_update_activity).parameters)
    # The adapter calls send_or_update_activity(api, activity, conv_ref)
    assert params[:3] == ["api", "activity", "ref"]


def test_check_requirements_binds_real_sdk():
    assert teams_adapter.check_teams_requirements() is True
    assert teams_adapter.send_or_update_activity is not None
