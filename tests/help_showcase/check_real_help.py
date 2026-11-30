import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-gpu"
os.environ["QT_QPA_FONTDIR"] = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtGui import QPainter
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QLabel, QWidget

app = QApplication(sys.argv)
import gui

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "real")
os.makedirs(OUT, exist_ok=True)


def wait(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def shot(widget, name):
    image = widget.grab()
    painter = QPainter(image)
    for view in widget.findChildren(QWebEngineView):
        source = view.focusProxy() or view
        if view.isVisible() and not source.visibleRegion().isEmpty():
            visible = source.visibleRegion().boundingRect()
            painter.drawPixmap(source.mapTo(widget, visible.topLeft()), source.grab(visible))
    painter.end()
    image.save(os.path.join(OUT, name))


def outputs(body):
    found = [f.text() for f in body.findChildren(gui.PlainField) if f.isReadOnly()]
    found += [o.text() for o in body.findChildren(gui.MathOutput)]
    found += [o.toPlainText() for o in body.findChildren(gui.TextOutput)]
    found += [type(c).__name__ for c in body.findChildren(gui.FigureCanvasQTAgg)]
    return [o.replace("\n", "; ") for o in found if o and o not in ("Masseprocent:",)]


canvas = QWidget()
canvas.setStyleSheet(f"background-color: {gui.BG};")
canvas.resize(420, 1300)
canvas.show()
problems = []
for key, spec in gui.PANELS.items():
    panel = gui.DraggablePanel(spec.title, spec.build(), canvas, gui.PANEL_HELP[key])
    panel.resize(spec.size[0], panel.height())
    panel.move(20, 20)
    panel.fit_to_parent()
    panel.show()
    wait(1500)
    closed = panel.height()
    panel.show_help()
    wait(600)
    opened = panel.height()
    wide = [label.pixmap().width() / label.pixmap().devicePixelRatio() for label in panel.help_box.findChildren(QLabel) if not label.pixmap().isNull()]
    room = panel.width() - 24
    clipped = [label.text() for label in panel.help_box.findChildren(QLabel) if label.pixmap().isNull() and label.wordWrap() and label.height() < label.heightForWidth(label.width())]
    panel.try_example()
    wait(2500)
    result = outputs(panel.body)
    shot(canvas, f"{key}.png")
    panel.show_help()
    wait(600)
    again = panel.height()
    errors = [r for r in result if "Error" in r or "Udfyld" in r]
    ok = opened > closed and again == closed and result and not errors and all(w <= room for w in wide) and not clipped
    print(f"{'OK ' if ok else 'BAD'} {key:16} closed={closed} open={opened} after-close={again} formula-width={max(wide, default=0):.0f}/{room} clipped={len(clipped)} -> {' | '.join(result)[:110]}", flush=True)
    if not ok:
        problems.append(key)
    panel.deleteLater()
    wait(100)
print("PROBLEMS:", problems or "none", flush=True)
