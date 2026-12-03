"""All benchmark checks must be offline, including subprocess-free core probes."""

from unittest.mock import Mock

import pytest


@pytest.fixture(autouse=True)
def forbid_network(monkeypatch):
    """Every regression check must stay offline, even if provider code changes."""
    import socket

    monkeypatch.setattr(
        socket.socket,
        "connect",
        Mock(side_effect=AssertionError("Network forbidden in offline tests")),
    )
    monkeypatch.setattr(
        socket.socket,
        "connect_ex",
        Mock(side_effect=AssertionError("Network forbidden in offline tests")),
    )
