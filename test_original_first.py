"""Run against patched LiveTranslate v1.0.2 from its source directory."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

import paths
from subtitle_overlay import SubtitleOverlay


def test_original_first():
    app = QApplication.instance() or QApplication([])
    overlay = SubtitleOverlay()
    try:
        overlay.resize(600, 240)
        overlay._on_update_tentative("Hold on")
        assert overlay._tentative._sub.text() == "Hold on"
        assert overlay._tentative._main.isHidden()
        overlay._on_update_tentative("")
        overlay._on_add_message(1, "10:00:00", "Hold on.", "en", 60)
        msg = overlay._messages[1]
        assert msg._sub.text() == "Hold on."
        assert msg._main.text() == "..."
        assert msg.layout().indexOf(msg._sub) < msg.layout().indexOf(msg._main)
        overlay._on_update_streaming(1, "等")
        assert msg._main.text() == "等"
        overlay._on_update_translation(1, "等一下。", 100)
        overlay._on_add_message(2, "10:00:02", "Look at that!", "en", 80)
        overlay._on_update_translation(2, "快看！", 90)
        overlay.show()
        app.processEvents()
        assert msg._main.text() == "等一下。"
        assert msg._sub.text() == "Hold on."
        for item in overlay._messages.values():
            assert item._sub.isVisible() and item._main.isVisible()
            assert item._sub.geometry().bottom() < item._main.geometry().top()
        assert overlay._msg_layout.indexOf(msg) < overlay._msg_layout.indexOf(overlay._messages[2])
    finally:
        overlay.close()


def test_portable_data_path(monkeypatch, tmp_path):
    monkeypatch.setattr(paths.sys, "frozen", True, raising=False)
    for folder in ("current", "original-first"):
        monkeypatch.setattr(paths.sys, "executable", str(tmp_path / folder / "LiveTranslate.exe"))
        assert paths.app_data_dir() == tmp_path.resolve() / "data"
