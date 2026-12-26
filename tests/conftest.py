"""Fail closed on accidental network I/O in Python tests."""

import logging
import socket

import pytest


@pytest.fixture(autouse=True)
def offline_test(monkeypatch):
    attempted = []

    def block(*args, **kwargs):
        attempted.append(True)
        raise AssertionError("Unexpected network I/O; mock the transport")

    monkeypatch.setattr(socket, "getaddrinfo", block)
    monkeypatch.setattr(socket.socket, "connect", block)
    monkeypatch.setattr(socket.socket, "connect_ex", block)
    try:
        yield
    finally:
        logger = logging.getLogger()
        for handler in list(logger.handlers):
            if getattr(handler, "_added_by_configure_logging", False):
                logger.removeHandler(handler)
                handler.close()
        assert not attempted, "Unexpected network I/O was attempted"
