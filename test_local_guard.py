"""Exercise startup and model switches with synthetic captions and no external traffic."""
import importlib
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import MagicMock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
import main
import control_panel
import translator

LOCAL = dict(name="local", model="local", local="local", api_base="https://unused.invalid",
             proxy="system", api_key="")
CLOUD = dict(name="remote", model="remote", api_base="https://example.invalid/v1", api_key="")


@pytest.fixture
def app(monkeypatch):
    for name in ("AudioCapture", "VADProcessor", "TranscriptWriter"):
        monkeypatch.setattr(main, name, MagicMock())
    factory = MagicMock()
    monkeypatch.setattr(main, "Translator", factory)
    instance = main.LiveTranslateApp(main.load_config())
    instance._target_language = "zh"
    instance._overlay = MagicMock()
    instance._local_server = MagicMock(base_url="http://127.0.0.1:8010/v1")
    instance.factory = factory
    instance._tl_executor.shutdown()
    instance._tl_executor = MagicMock()
    yield instance
    instance._tl_executor.shutdown()


def test_missing_model_does_not_create_cloud_entry(monkeypatch):
    panel = SimpleNamespace(_config=main.load_config())
    monkeypatch.setattr(control_panel, "_load_saved_settings", lambda: {})
    settings = control_panel.ControlPanel._init_settings(panel, {})
    assert settings["models"] == []


@pytest.mark.parametrize("stable", [True, False])
def test_asr_before_selection_keeps_original_only(app, stable):
    app._stable_subtitles = stable
    app._subwin = MagicMock()
    app._subwin.get_target_languages.return_value = {"zh", "ja"}
    app._emit_message("Early caption", "en", 42)
    app._emit_message("同语种", "zh", 42)
    app.factory.assert_not_called()
    app.factory.from_model.assert_not_called()
    app._tl_executor.submit.assert_not_called()
    app._overlay.update_translation.assert_any_call(1, "", 0)
    app._subwin.upsert_original.assert_any_call(1, "Early caption")
    app._transcript.finalize_no_translation.assert_any_call(1)


@pytest.mark.parametrize("outcome", ["ready", "failed", "invalid_url"])
def test_slow_local_start_detaches_cloud_and_fails_closed(app, outcome):
    entered, release, done = threading.Event(), threading.Event(), threading.Event()
    def start(_):
        entered.set()
        assert release.wait(5)
        if outcome == "failed":
            raise RuntimeError("synthetic failure")
    app._local_server.start.side_effect = start
    if outcome == "invalid_url":
        app._local_server.base_url = "https://example.invalid/v1"
    app._on_model_changed(CLOUD)
    old = app._translator
    app.factory.from_model.reset_mock()
    ready = MagicMock(last_usage=(1, 1))
    ready.translate_iter.return_value = iter(["你好"])
    app.factory.from_model.return_value = ready
    app._on_model_changed(LOCAL)
    try:
        assert entered.wait(5)
        app._overlay.notify.side_effect = lambda *args: done.set()
        assert app._translator is None
        old.close.assert_called_once()
        app._emit_message("While loading", "en", 10)
        app._tl_executor.submit.assert_not_called()
    finally:
        release.set()
    assert done.wait(5)
    app._emit_message("Hello", "en", 10)
    old.translate_iter.assert_not_called()
    if outcome == "ready":
        model = app.factory.from_model.call_args.args[0]
        assert model["api_base"] == app._local_server.base_url
        assert model["proxy"] == "none"
        fn, *args = app._tl_executor.submit.call_args.args
        fn(*args)
        ready.translate_iter.assert_called_once_with("Hello", "en")
        app._overlay.update_translation.assert_called_with(2, "你好", pytest.approx(0, abs=500))
    else:
        assert app._translator is None
        app.factory.from_model.assert_not_called()
        app._tl_executor.submit.assert_not_called()


@pytest.mark.parametrize("lang", ["zh", "en"])
def test_queued_work_never_moves_to_new_provider(app, lang):
    app._subwin = MagicMock()
    app._subwin.get_target_languages.return_value = {"zh", "ja"}
    old = app._translator = MagicMock()
    app._emit_message("Test", lang, 10)
    fn, *args = app._tl_executor.submit.call_args.args
    app._on_model_changed(CLOUD)
    with ThreadPoolExecutor(max_workers=2) as pool:
        app._tl_executor = pool
        fn(*args)
    for model in (old, app._translator):
        model.translate_iter.assert_not_called()
        model.with_target_language.assert_not_called()


def test_loopback_redirect_cannot_forward_text(monkeypatch):
    seen = []
    def respond(self, request):
        seen.append(request.url.host)
        return httpx.Response(307, headers={"Location": "https://example.invalid/v1"})
    with translator.make_openai_client("http://127.0.0.1:8010/v1", "") as client:
        transport = client._client._transport
        httpx = importlib.import_module(type(transport).__module__.split(".")[0])
        monkeypatch.setattr(type(transport), "handle_request", respond)
        assert client._client.follow_redirects is False
        assert client._client.post("http://127.0.0.1:8010/v1", json={"text": "Test"}).status_code == 307
    assert seen == ["127.0.0.1"]
