"""Run against patched LiveTranslate v1.0.2 from its source directory."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QSize, Qt
from PySide6.QtGui import QMouseEvent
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


def _drag(window, point, delta):
    grip = window.childAt(point)
    start = window.mapToGlobal(point)
    left = Qt.MouseButton.LeftButton
    none = Qt.MouseButton.NoButton
    for kind, cursor, button, held in [
        (QEvent.Type.MouseButtonPress, start, left, left),
        (QEvent.Type.MouseMove, start + delta, none, left),
        (QEvent.Type.MouseButtonRelease, start + delta, left, none),
    ]:
        event = QMouseEvent(kind, QPointF(grip.mapFromGlobal(cursor)), QPointF(cursor),
                            button, held, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(grip, event)


@pytest.mark.parametrize("dx,dy", [
    (-1, -1), (0, -1), (1, -1), (-1, 0),
    (1, 0), (-1, 1), (0, 1), (1, 1),
])
def test_border_drag_and_restore(dx, dy):
    app = QApplication.instance() or QApplication([])
    overlay = SubtitleOverlay()
    restored = SubtitleOverlay()
    saved = []
    try:
        overlay.restore_geometry(100, 100, 440, 240)
        overlay.show()
        app.processEvents()
        overlay.flush_pending()
        overlay.position_changed.connect(lambda: saved.append(overlay.geometry()))
        pointer = QPoint(220 + dx * 217, 120 + dy * 117)
        # An edge ignores movement parallel to it.
        _drag(overlay, pointer, QPoint(37, 24))
        expected = QRect(100 + (37 if dx < 0 else 0), 100 + (24 if dy < 0 else 0),
                         440 + 37 * dx, 240 + 24 * dy)
        assert overlay.geometry() == expected
        assert saved[-1] == expected
        restored.restore_geometry(*saved[-1].getRect())
        assert restored.geometry() == expected
    finally:
        overlay.close()
        restored.close()


def test_minimum_keeps_controls_and_opposite_corner():
    app = QApplication.instance() or QApplication([])
    overlay = SubtitleOverlay()
    try:
        overlay.restore_geometry(100, 100, 450, 220)
        overlay.show()
        app.processEvents()
        corner = overlay.geometry().bottomRight()
        _drag(overlay, QPoint(4, 4), QPoint(500, 500))
        app.processEvents()
        assert overlay.size() == QSize(264, 96)
        assert overlay.geometry().bottomRight() == corner
        assert overlay._monitor.isHidden()
        for button in overlay._buttons:
            assert overlay.childAt(button.mapTo(overlay, button.rect().center())) is button
        _drag(overlay, QPoint(4, 4), QPoint(-186, -124))
        app.processEvents()
        assert overlay.geometry() == QRect(100, 100, 450, 220)
        assert overlay._monitor.isVisible()
    finally:
        overlay.close()


def test_full_work_area_round_trip():
    app = QApplication.instance() or QApplication([])
    overlay = SubtitleOverlay()
    try:
        bounds = app.primaryScreen().availableGeometry()
        overlay.restore_geometry(bounds.x(), bounds.y(), 400, 200)
        overlay.show()
        app.processEvents()
        _drag(overlay, QPoint(394, 194), QPoint(5000, 5000))
        assert overlay.geometry() == bounds
        overlay.restore_geometry(*bounds.getRect())
        assert overlay.geometry() == bounds
    finally:
        overlay.close()
