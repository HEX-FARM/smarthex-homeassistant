"""Gemeinsame Test-Hilfen."""

import copy
import json
from pathlib import Path

import pytest

pytest_plugins = "pytest_homeassistant_custom_component"

HOST = "192.0.2.10"
URL = f"http://{HOST}/api/status"
STATUS = json.loads((Path(__file__).parent / "fixtures" / "status.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """custom_components/ laden."""
    yield


@pytest.fixture
def status():
    """Frische Kopie des echten Status-JSON (Netzdaten neutralisiert)."""
    return copy.deepcopy(STATUS)
