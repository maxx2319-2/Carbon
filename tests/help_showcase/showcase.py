import io
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
SHOTS = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
if SHOTS:
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-gpu"
    os.environ["QT_QPA_FONTDIR"] = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")

from PySide6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, Qt, QTimer
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QFrame, QGridLayout, QLabel, QPushButton, QVBoxLayout, QWidget

app = QApplication(sys.argv)
import gui
import matplotlib
from matplotlib.figure import Figure

matplotlib.rcParams["mathtext.fontset"] = "dejavusans"

HELP = {
    "pH": {
        "what": "Beregner pH og pOH i en opløsning af en syre eller en base.",
        "steps": [
            "Skriv syrens pK<sub>s</sub> eller navn – eller basens pK<sub>b</sub> eller navn.",
            "Skriv koncentrationen med enhed i [ ], f.eks. 0.1[mol/l].",
            "Tryk <b>Beregn</b> eller Enter.",
        ],
        "formulas": [
            r"[\mathrm{H_3O^+}]=\dfrac{-K_s+\sqrt{K_s^2+4K_s\cdot c}}{2}",
            r"\mathrm{pH}=-\log\,[\mathrm{H_3O^+}]",
        ],
        "units": [("Koncentration", "mol/l"), ("pK<sub>s</sub> og pK<sub>b</sub>", "ingen enhed")],
        "example": ("Eddikesyre med pK<sub>s</sub> = 4.76 og c = 0.1 mol/l", {"plain": ["4.76"], "math": {0: r"0.1\left\lbrack mol/l\right\rbrack"}}),
    },
    "mængdeberegning": {
        "what": "Beregner de størrelser, du mangler, ud fra dem, du kender.",
        "steps": [
            "Udfyld de størrelser, du kender – resten må gerne være tomme.",
            "Husk enheden i [ ], f.eks. 5[g].",
            "Tryk <b>Beregn</b>.",
        ],
        "formulas": [r"n=\dfrac{m}{M}\qquad c=\dfrac{n}{V}\qquad\rho=\dfrac{m}{V}"],
        "units": [("Masse", "g"), ("Volumen", "l"), ("Stofmængde", "mol"), ("Koncentration", "mol/l"), ("Molarmasse", "g/mol"), ("Densitet", "kg/l")],
        "example": ("5.844 g NaCl opløst til 0.1 l", {"math": {0: r"5.844\left\lbrack g\right\rbrack", 1: r"0.1\left\lbrack l\right\rbrack", 4: r"58.44\left\lbrack g/mol\right\rbrack"}}),
    },
}


class FormulaView(QLabel):
    def __init__(self, latex):
        super().__init__()
        buffer = io.BytesIO()
        figure = Figure()
        figure.text(0, 0, f"${latex}$", fontsize=12, color=gui.BUTTON)
        figure.savefig(buffer, dpi=110, format="png", transparent=True, bbox_inches="tight", pad_inches=0.03)
        pixmap = QPixmap()
        pixmap.loadFromData(buffer.getvalue())
        self.setPixmap(pixmap)
        self.setStyleSheet("padding: 4px 0;")


class HelpPanel(gui.DraggablePanel):
    def __init__(self, key, parent):
        spec = gui.PANELS[key]
        super().__init__(spec.title, spec.build(), parent)
        self.help = HELP[key]
        self.help_btn = next(b for b in self.header.findChildren(QPushButton) if b.text() == "?")
        self.box = self.build_help()
        self.box.setMaximumHeight(0)
        self.layout().insertWidget(1, self.box)
        self.anim = QPropertyAnimation(self.box, b"maximumHeight", self)
        self.anim.setDuration(220)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.valueChanged.connect(lambda _: self.fit())
        self.resize(spec.size[0] + 40, 0)
        self.fit()

    def build_help(self):
        box = QFrame()
        box.setStyleSheet(f"QFrame {{ background-color: {gui.BG}; border: none; }} QLabel {{ color: {gui.BUTTON}; font-family: 'Segoe UI'; font-size: 12px; }}")
        layout = QVBoxLayout(box)
        layout.setContentsMargins(12, 10, 12, 12)
        layout.setSpacing(4)

        def text(html, style=""):
            label = QLabel(html)
            label.setWordWrap(True)
            label.setTextFormat(Qt.RichText)
            label.setStyleSheet(style)
            layout.addWidget(label)
            return label

        def heading(title):
            layout.addSpacing(6)
            text(title.upper(), f"color: {gui.HOVER}; font-size: 10px; font-weight: bold; letter-spacing: 1px;")

        text(self.help["what"], "font-size: 13px;")
        heading("Sådan gør du")
        for i, step in enumerate(self.help["steps"], 1):
            text(f"<b>{i}.</b>&nbsp; {step}")
        heading("Formel")
        for latex in self.help["formulas"]:
            layout.addWidget(FormulaView(latex))
        heading("Standardenheder")
        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(2)
        for row, (name, unit) in enumerate(self.help["units"]):
            for col, value in enumerate((name, f"<b>{unit}</b>")):
                label = QLabel(value)
                label.setTextFormat(Qt.RichText)
                grid.addWidget(label, row, col)
        grid.setColumnStretch(2, 1)
        layout.addLayout(grid)
        heading("Eksempel")
        text(self.help["example"][0])
        button = QPushButton("Prøv eksempel")
        button.setStyleSheet(gui.calc_button_style)
        button.setCursor(Qt.PointingHandCursor)
        button.clicked.connect(self.try_example)
        layout.addSpacing(4)
        layout.addWidget(button)
        return box

    def show_help(self):
        opening = self.box.maximumHeight() == 0
        self.anim.stop()
        self.anim.setStartValue(self.box.maximumHeight())
        self.anim.setEndValue(self.box.layout().totalHeightForWidth(self.width()) if opening else 0)
        self.anim.start()
        color = gui.HOVER if opening else gui.BUTTON
        self.help_btn.setStyleSheet(f"QPushButton {{ background: transparent; border: none; color: {color}; font-weight: bold; font-size: 14px; }} QPushButton:hover {{ color: {gui.HOVER}; }}")

    def fit(self):
        self.resize(self.width(), self.header.height() + self.box.maximumHeight() + self.body.minimumHeight())

    def try_example(self):
        fill = self.help["example"][1]
        plain = [f for f in self.body.findChildren(gui.PlainField) if not f.isReadOnly()]
        maths = self.body.findChildren(gui.MathInput)
        for i, value in enumerate(fill.get("plain", [])):
            plain[i].setText(value)
        for i, latex in fill.get("math", {}).items():
            maths[i].setText(latex)
        calc = next(b for b in self.body.findChildren(QPushButton) if b.text() == "Beregn")
        QTimer.singleShot(300, calc.click)


window = QWidget()
window.setWindowTitle("Hjælp – showcase")
window.setStyleSheet(f"background-color: {gui.BG};")
window.resize(720, 960)
panels = [HelpPanel("pH", window), HelpPanel("mængdeberegning", window)]
panels[0].move(20, 20)
panels[1].move(370, 20)
window.show()

if SHOTS:
    os.makedirs(SHOTS, exist_ok=True)

    def shot(name):
        image = window.grab()
        painter = QPainter(image)
        for view in window.findChildren(QWebEngineView):
            source = view.focusProxy() or view
            if not view.isVisible() or source.visibleRegion().isEmpty():
                continue
            visible = source.visibleRegion().boundingRect()
            painter.drawPixmap(source.mapTo(window, visible.topLeft()), source.grab(visible))
        painter.end()
        image.save(os.path.join(SHOTS, name))
        print("saved", name, flush=True)

    def report():
        for panel in panels:
            outputs = [f.text() for f in panel.body.findChildren(gui.PlainField) if f.isReadOnly()]
            outputs += [o.text() for o in panel.body.findChildren(gui.MathOutput)]
            outputs += [o.text() for o in panel.body.findChildren(gui.TextOutput)]
            print("result:", " | ".join(o.replace("\n", "; ") for o in outputs if o), flush=True)

    plan = [
        (5000, lambda: shot("1_lukket.png")),
        (200, lambda: [p.show_help() for p in panels]),
        (2500, lambda: shot("2_hjaelp_aaben.png")),
        (200, lambda: [p.try_example() for p in panels]),
        (4000, lambda: (report(), shot("3_proev_eksempel.png"))),
        (200, app.quit),
    ]
    delay = 0
    for wait, action in plan:
        delay += wait
        QTimer.singleShot(delay, action)

app.exec()
