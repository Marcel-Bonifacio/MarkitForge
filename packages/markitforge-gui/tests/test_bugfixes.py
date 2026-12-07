# SPDX-FileCopyrightText: 2026-present MarkitForge contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Regression tests for the job manager, host checks and LLM defaults."""

import threading
import time

from markitforge_gui._cli import _allowed_hosts, bind_socket
from markitforge_gui._jobs import JobManager
from markitforge_gui._llm import LLMSettings


def test_cancel_during_start_never_flips_back_to_running():
    """cancel() racing the worker's start must leave the job cancelled."""
    for _ in range(50):
        manager = JobManager(workers=1)
        release = threading.Event()

        def work(job):
            release.wait(2)
            return {"ok": True}

        job = manager.submit("x", work)
        manager.cancel(job.id)
        release.set()
        deadline = time.monotonic() + 5
        while job.status not in ("done", "cancelled") and time.monotonic() < deadline:
            time.sleep(0.005)
        assert job.status == "cancelled"
        manager.shutdown(grace=0.1)


def test_shutdown_waits_briefly_for_running_jobs():
    manager = JobManager(workers=1)
    cleaned = []

    def work(job):
        while not job.cancel_event.wait(0.01):
            pass
        from markitforge import ConversionCancelled

        raise ConversionCancelled()

    job = manager.submit("x", work, cleanup=lambda: cleaned.append(1))
    time.sleep(0.05)
    manager.shutdown(grace=2)
    assert cleaned == [1]
    assert job.status == "cancelled"


def test_wildcard_host_allows_this_machines_lan_address():
    allowed = _allowed_hosts("0.0.0.0")
    assert "127.0.0.1" in allowed
    # Whatever address routes out must be accepted, when the machine has one.
    import socket

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("10.255.255.255", 1))
            lan = sock.getsockname()[0]
    except OSError:
        return
    assert lan in allowed


def test_localhost_binds_ipv4_first():
    sock = bind_socket("localhost", 0)
    try:
        assert sock.family.name == "AF_INET"
    finally:
        sock.close()


def test_llm_settings_honour_environment_and_prompt(monkeypatch):
    monkeypatch.setenv("MARKITFORGE_LLM_MODEL", "env-model")
    monkeypatch.setenv("MARKITFORGE_LLM_BASE_URL", "http://127.0.0.1:9999/v1")
    settings = LLMSettings({"model": "file-model", "prompt": "Describe briefly."})
    assert settings.model == "env-model"
    assert settings.base_url == "http://127.0.0.1:9999/v1"
    assert settings.prompt == "Describe briefly."
