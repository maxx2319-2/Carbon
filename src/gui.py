import os
import certifi
import json
import math
from chem import pKa_values
from chem import pKb_values
import threading
import quantity
import chem
import iupac
import biotek
import io
import base64
import matplotlib
from matplotlib import font_manager
from matplotlib.figure import Figure
import utils
import ctypes
import sys
import traceback
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QLabel,
    QWidget,
    QGridLayout,
    QPushButton,
    QLineEdit,
    QListWidget,
    QToolBar,
    QToolButton,
    QMenu,
    QHBoxLayout,
    QVBoxLayout,
    QSizePolicy,
    QStackedWidget,
    QListWidgetItem,
    QGraphicsView,
    QGraphicsDropShadowEffect,
    QGraphicsScene,
    QGraphicsEllipseItem,
    QGraphicsRectItem,
    QGraphicsItem,
    QGraphicsPathItem,
    QDialog,
    QMessageBox,
    QScrollArea,
    QColorDialog,
    QFrame,
    QTextEdit,
    QButtonGroup,
    QCompleter,
    QComboBox,
    QSpinBox,
    QAbstractButton,
    QFileDialog,
    QTabBar,
    QInputDialog,
    QStyle,
    QStyleOptionMenuItem,
    QProgressBar,
)
from PySide6.QtCore import (
    Qt,
    QSize,
    QMimeData,
    QRectF,
    Signal,
    QSettings,
    QObject,
    Slot,
    Signal,
    QUrl,
    QPropertyAnimation,
    QEasingCurve,
    QPoint,
    QPointF,
    QRect,
    QAbstractAnimation,
    QParallelAnimationGroup,
    QEvent,
    QTimer,
    QEventLoop,
    QBuffer,
    QIODevice,
    QMarginsF,
    QLineF,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply

from PySide6.QtGui import (
    QIcon,
    QPixmap,
    QTextCursor,
    QDrag,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPolygonF,
    QBrush,
    QPen,
    QPalette,
    QColor,
    QTransform,
    QCursor,
    QShortcut,
    QKeySequence,
    QIntValidator,
    QRegularExpressionValidator,
    QImage,
    QPageLayout,
    QPageSize,
)
import re
import interpreter
import parser
import chem
from mat import Vector
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
import biotek
import predict
import license_manager
import sympy
import multiprocessing

from path import resource_path


os.environ.setdefault("SSL_CERT_FILE", certifi.where())
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--log-level=3 --renderer-process-limit=4"

for path in font_manager.findSystemFonts(os.path.join(matplotlib.get_data_path(), "fonts", "ttf")):
    font_manager.fontManager.addfont(path)

version = "Bv 2.0"

CHANGELOG_URL = "https://raw.githubusercontent.com/MaxCortes1507/Carbon-change-logs/main/Change-log-BV2.md"
PUBCHEM_URL = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound"

ASSETS_DIR = resource_path("Assets")

def hover_icon(file):
    icon = QIcon(str(ASSETS_DIR / file))
    hover = ASSETS_DIR / file.replace(".svg", "_Hover.svg")
    if hover.exists():
        icon.addFile(str(hover), QSize(), QIcon.Active)
    return icon

def nav_icon(mirror):
    icon = QIcon()
    for file, mode in (("Pointer.svg", QIcon.Normal), ("Pointer_Disabled.svg", QIcon.Disabled)):
        pixmap = QIcon(str(ASSETS_DIR / file)).pixmap(10,10)
        if mirror:
            pixmap = pixmap.transformed(QTransform().scale(-1,1))
        icon.addPixmap(pixmap, mode)
    return icon

def point_cursor(root):
    for widget in root.findChildren(QAbstractButton) + root.findChildren(QComboBox):
        if not widget.testAttribute(Qt.WA_SetCursor):
            widget.setCursor(Qt.PointingHandCursor)


_settings = QSettings("M&B", "Carbon")

HEADER = "#1e1e1e"
BG = "#404040"
SIDEBAR = "#575757"
BUTTON = "#ffffff"
HOVER = "#cccccc"
TEXT = "#000000"
SCROLL = "#323232"
SHORTCUT = "#808080"

LINE_HEIGHT = 36
BOX_HEIGHT = 120
SIDEBAR_WIDTH = 220

GWL_STYLE = -16
WS_FRAME_STYLES = 0x00C00000 | 0x00040000 | 0x00020000 | 0x00010000
SWP_FRAMECHANGED = 0x0001 | 0x0002 | 0x0004 | 0x0020
WM_NCCALCSIZE = 0x0083
WM_NCHITTEST = 0x0084
HTCLIENT = 1
HTCAPTION = 2
HIT_TEST = {
    (True, False, False, False): 10, (False, True, False, False): 11,
    (False, False, True, False): 12, (True, False, True, False): 13, (False, True, True, False): 14,
    (False, False, False, True): 15, (True, False, False, True): 16, (False, True, False, True): 17,
}

class MSG(ctypes.Structure):
    _fields_ = [("hwnd", ctypes.c_void_p), ("message", ctypes.c_uint), ("wParam", ctypes.c_size_t), ("lParam", ctypes.c_ssize_t)]

class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_ulong), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", ctypes.c_ulong)]

if sys.platform == "win32":
    user32 = ctypes.windll.user32
    user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
    user32.GetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int]
    user32.SetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
    user32.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
    user32.IsZoomed.argtypes = [ctypes.c_void_p]
    user32.MonitorFromRect.restype = ctypes.c_void_p
    user32.MonitorFromRect.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]

button_style =  f"""
        QPushButton {{
            background-color: {BUTTON};
            color: {TEXT};
            border: 1px solid {HEADER};
            border-radius: 8px;
            padding: 6px;
        }}
        QPushButton:hover {{ background-color: {HOVER}; }}
    """

calc_button_style = f"""
        QPushButton {{
            background-color: {SCROLL};
            color: {BUTTON};
            border: none;
            font-weight: bold;
            border-radius: 8px;
            padding: 6px;
        }}
        QPushButton:hover {{ background-color: {BG}; }}
    """

tool_style = f"""
            QToolButton {{ border: none; padding: 2px 6px; color: {BUTTON}; font-size: 14px; }}
            QToolButton:hover {{ background: {BG}; border-radius: 3px; }}
            QToolButton:checked {{ background: {SIDEBAR}; border-radius: 3px; }}
            QToolButton:disabled {{ color: {SIDEBAR}; }}
            QToolButton::menu-indicator {{ image: none; }}
            QToolTip {{ background-color: {BUTTON}; color: {TEXT}; border: 1px solid {HEADER}; }}
        """

menu_style = f"""
            QMenu {{ background-color: {BUTTON}; color: {TEXT}; border: none; }}
            QMenu::item {{ padding: 6px 20px; }}
            QMenu::item:selected {{ background-color: {HOVER}; }}
        """


def shortcut_tip(text, keys):
    return f"{text} <span style='color: {SHORTCUT}'>{keys}</span>"


class ShortcutMenu(QMenu):
    def add(self, text, slot, keys):
        action = self.addAction(text, slot)
        action.setShortcut(keys)
        action.setShortcutContext(Qt.WidgetShortcut)

    def paintEvent(self, event):
        painter = QPainter(self)
        for action in self.actions():
            option = QStyleOptionMenuItem()
            self.initStyleOption(option, action)
            option.rect = self.actionGeometry(action)
            option.text, _, keys = option.text.partition("\t")
            self.style().drawControl(QStyle.CE_MenuItem, option, painter, self)
            painter.setPen(QColor(SHORTCUT))
            painter.drawText(option.rect.adjusted(0, 0, -20, 0), Qt.AlignRight | Qt.AlignVCenter, keys)


dialog_style = f"""
            QInputDialog {{ background-color: {BG}; }}
            QLabel {{ color: {BUTTON}; }}
            QLineEdit {{ background-color: {BUTTON}; color: {TEXT}; padding: 6px 10px; border: none; border-radius: 8px; selection-background-color: {BG}; selection-color: {BUTTON}; }}
            QPushButton {{ background-color: {BUTTON}; color: {TEXT}; padding: 6px 14px; border: none; border-radius: 8px; }}
            QPushButton:hover {{ background-color: {HOVER}; }}
        """

PANEL_HELP = {
    "unit": {
        "what": "Omregner en værdi fra én enhed til en anden.",
        "steps": [
            "Skriv værdien med enheden i [ ], f.eks. 250[ml].",
            "Skriv den ønskede enhed uden [ ], f.eks. l – eller tryk <b>SI</b> for at få SI-enheder.",
            "Tryk <b>Beregn</b>.",
        ],
        "tip": True,
        "example": ("250 ml omregnet til liter", ["250[ml]", "l"]),
    },
    "pH": {
        "what": "Beregner pH og pOH i en opløsning af en syre eller en base.",
        "steps": [
            "Skriv syrens pK<sub>s</sub> eller navn – eller basens pK<sub>b</sub> eller navn.",
            "Skriv koncentrationen med enhed i [ ], f.eks. 0.1[mol/l].",
            "Tryk <b>Beregn</b>.",
        ],
        "formulas": [
            r"[\mathrm{H_3O^+}]=\dfrac{2c}{1+\sqrt{1+\dfrac{4c}{K_s}}}",
            r"\mathrm{pH}=-\log\,[\mathrm{H_3O^+}]",
        ],
        "note": "For en base bruges pK<sub>b</sub>, og formlen giver [OH<sup>−</sup>] og pOH. Navnene på syrer og baser kan ses under Indstillinger.",
        "units": [("Koncentration", "mol/l")],
        "tip": True,
        "example": ("Eddikesyre med pK<sub>s</sub> = 4.76 og c = 0.1 mol/l", ["4.76", "", "0.1[mol/l]"]),
    },
    "balance": {
        "what": "Afstemmer en kemisk reaktion, så der er lige mange atomer af hvert grundstof på begge sider.",
        "steps": [
            "Skriv reaktionen med -> mellem reaktanter og produkter, f.eks. H<sub>2</sub> + O<sub>2</sub> -> H<sub>2</sub>O.",
            "Er det en redoxreaktion, så skriv <b>syre</b> for en sur opløsning eller <b>base</b> for en basisk opløsning i det nederste felt.",
            "Tryk <b>Beregn</b>.",
        ],
        "tip": True,
        "example": ("H<sub>2</sub> + O<sub>2</sub> → H<sub>2</sub>O", [r"H_2 + O_2 -> H_2O", ""]),
    },
    "analysis": {
        "what": "Finder molarmasse, empirisk formel, DBE, antal atomer og masseprocent for et molekyle.",
        "steps": [
            "Skriv molekylformlen, f.eks. C<sub>6</sub>H<sub>12</sub>O<sub>6</sub>. Grundstoffer med to bogstaver skrives med stort og småt, f.eks. Fe og Cl.",
            "Tryk <b>Beregn</b>.",
        ],
        "formulas": [r"\mathrm{DBE}=\dfrac{2C+2+N-H-X}{2}"],
        "note": "X er antallet af halogenatomer (F, Cl, Br, I). DBE giver kun mening for organiske molekyler.",
        "units": [("Molarmasse", "g/mol")],
        "tip": True,
        "example": ("C<sub>6</sub>H<sub>12</sub>O<sub>6</sub>", [r"C_6H_{12}O_6"]),
    },
    "bjerrum": {
        "what": "Tegner et bjerrumdiagram, der viser hvor stor en del af syren der er på syreform ved hver pH.",
        "steps": [
            "Skriv en eller flere pK<sub>s</sub>-værdier adskilt af komma, f.eks. 4.76, 9.25.",
            "Tryk <b>Beregn</b>. Gem diagrammet med gem-knappen i toppen.",
        ],
        "formulas": [r"\mathrm{syrebrøk}=\dfrac{1}{1+10^{\,\mathrm{pH}-\mathrm{p}K_s}}"],
        "note": "Ved pH = pK<sub>s</sub> er halvdelen af syren på syreform.",
        "example": ("Eddikesyre (4.76) og ammonium (9.25)", ["4.76, 9.25"]),
    },
    "udbytteprocent": {
        "what": "Beregner hvor mange procent af det teoretiske udbytte du fik.",
        "steps": [
            "Skriv det udbytte du fik i feltet <b>Praktisk</b>, f.eks. 4[g].",
            "Skriv det udbytte du burde få i feltet <b>Teoretisk</b>, f.eks. 5[g].",
            "Tryk <b>Beregn</b>.",
        ],
        "formulas": [r"\mathrm{udbytte}=\dfrac{\mathrm{praktisk}}{\mathrm{teoretisk}}\cdot 100\,\%"],
        "units": [("Masse", "kg")],
        "tip": True,
        "example": ("4 g ud af 5 g mulige", ["4[g]", "5[g]"]),
    },
    "volumenprocent": {
        "what": "Beregner hvor mange procent af den samlede volumen et stof udgør.",
        "steps": [
            "Skriv stoffets volumen i feltet <b>Specifik</b>, f.eks. 40[ml].",
            "Skriv den samlede volumen i feltet <b>Samlet</b>, f.eks. 500[ml].",
            "Tryk <b>Beregn</b>.",
        ],
        "formulas": [r"\mathrm{vol\%}=\dfrac{V_{\mathrm{stof}}}{V_{\mathrm{samlet}}}\cdot 100\,\%"],
        "units": [("Volumen", "l")],
        "tip": True,
        "example": ("40 ml ethanol i 500 ml opløsning", ["40[ml]", "500[ml]"]),
    },
    "masseprocent": {
        "what": "Beregner hvor mange procent af den samlede masse et stof udgør.",
        "steps": [
            "Skriv stoffets masse i feltet <b>Specifik</b>, f.eks. 2[g].",
            "Skriv den samlede masse i feltet <b>Samlet</b>, f.eks. 50[g].",
            "Tryk <b>Beregn</b>.",
        ],
        "formulas": [r"\mathrm{masse\%}=\dfrac{m_{\mathrm{stof}}}{m_{\mathrm{samlet}}}\cdot 100\,\%"],
        "units": [("Masse", "kg")],
        "tip": True,
        "example": ("2 g salt i 50 g opløsning", ["2[g]", "50[g]"]),
    },
    "mængdeberegning": {
        "what": "Beregner de størrelser du mangler ud fra dem du kender.",
        "steps": [
            "Udfyld de størrelser du kender – resten må gerne være tomme.",
            "Husk enheden i [ ], f.eks. 5[g].",
            "Tryk <b>Beregn</b>.",
        ],
        "formulas": [r"n=\dfrac{m}{M}\qquad c=\dfrac{n}{V}\qquad\rho=\dfrac{m}{V}"],
        "units": [("Masse", "g"), ("Volumen", "l"), ("Stofmængde", "mol"), ("Koncentration", "mol/l"), ("Molarmasse", "g/mol"), ("Densitet", "kg/l")],
        "tip": True,
        "example": ("5.844 g NaCl opløst til 0.1 l", ["5.844[g]", "0.1[l]", "", "", "58.44[g/mol]", ""]),
    },
    "dna_peptid": {
        "what": "Oversætter en DNA-streng til en peptidkæde.",
        "steps": [
            "Skriv den kodende DNA-streng, f.eks. ATG GCC TTT TAA.",
            "Tryk <b>Beregn</b>.",
        ],
        "note": "Mellemrum og store/små bogstaver er ligegyldige. Tre baser (et kodon) bliver til én aminosyre.",
        "example": ("Start, alanin, phenylalanin og stop", ["ATG GCC TTT TAA"]),
    },
    "rna_peptid": {
        "what": "Oversætter en RNA-streng til en peptidkæde.",
        "steps": [
            "Skriv RNA-strengen, f.eks. AUG GCC UUU UAA.",
            "Tryk <b>Beregn</b>.",
        ],
        "note": "Mellemrum og store/små bogstaver er ligegyldige. Tre baser (et kodon) bliver til én aminosyre.",
        "example": ("Start, alanin, phenylalanin og stop", ["AUG GCC UUU UAA"]),
    },
    "puffer": {
        "what": "Beregner pH i en pufferopløsning af en svag syre og dens korresponderende base.",
        "steps": [
            "Skriv koncentrationen eller stofmængden af syren og af basen.",
            "Skriv syrens pK<sub>s</sub>.",
            "Tryk <b>Beregn</b>.",
        ],
        "formulas": [r"\mathrm{pH}=\mathrm{p}K_s+\log\left(\dfrac{c_{\mathrm{base}}}{c_{\mathrm{syre}}}\right)"],
        "units": [("Koncentration", "mol/l"), ("Stofmængde", "mol")],
        "tip": True,
        "example": ("Eddikesyre og acetat i forholdet 1:2", ["0.1[mol/l]", "0.2[mol/l]", "4.76"]),
    },
    "h3o": {
        "what": "Beregner oxonium- og hydroxidkoncentrationen ud fra pH.",
        "steps": [
            "Skriv pH, f.eks. 3.",
            "Tryk <b>Beregn</b>.",
        ],
        "formulas": [
            r"[\mathrm{H_3O^+}]=10^{-\mathrm{pH}}",
            r"\mathrm{pOH}=14-\mathrm{pH}",
            r"[\mathrm{OH^-}]=10^{-\mathrm{pOH}}",
        ],
        "units": [("Koncentration", "mol/l")],
        "example": ("En opløsning med pH 3", ["3"]),
    },
    "mutation": {
        "what": "Sammenligner en rask og en muteret DNA- eller RNA-streng og finder mutationstypen.",
        "steps": [
            "Skriv den raske streng i feltet <b>Rask kæde</b>.",
            "Skriv den muterede streng i feltet <b>Muteret kæde</b>.",
            "Tryk <b>Beregn</b>.",
        ],
        "note": "Mellemrum og store/små bogstaver er ligegyldige.",
        "example": ("Kodonet GCC er blevet til GAC", ["ATG GCC TTG", "ATG GAC TTG"]),
    },
    "stamtræ": {
        "what": "Tegn et stamtræ med mænd (firkanter) og kvinder (cirkler), og markér hvem der er raske, bærere eller syge.",
        "steps": [
            "Træk <b>□ Mand</b> eller <b>○ Kvinde</b> ind i feltet. Hver række er en generation (I, II, III ...).",
            "Klik på en person for at skifte mellem rask, bærer og syg.",
            "Vælg <b>Forbind</b>, og træk fra en mand til en kvinde for at gøre dem til et par.",
            "Træk derefter fra parrets streg ned til hvert barn.",
            "Markér en person eller en streg, og tryk <b>Delete</b> for at slette den.",
        ],
        "note": "Personerne får navne som II-3: generation II, nummer 3 fra venstre.",
    },
}

def load_dict_from_settings(key, target):
    try:
        data = json.loads(_settings.value(key) or "null")
    except (TypeError, ValueError):
        return
    if isinstance(data, dict):
        target.clear()
        target.update(data)

PK_DEFAULTS = {"pKa_values": dict(pKa_values), "pKb_values": dict(pKb_values)}

def register_crbn():
    import winreg
    exe = sys.executable
    for key, value in [
        (r"Software\Classes\.crbn", "Carbon.Regneark"),
        (r"Software\Classes\Carbon.Regneark", "Carbon regneark"),
        (r"Software\Classes\Carbon.Regneark\DefaultIcon", f'"{exe}",0'),
        (r"Software\Classes\Carbon.Regneark\shell\open\command", f'"{exe}" "%1"'),
    ]:
        winreg.SetValue(winreg.HKEY_CURRENT_USER, key, winreg.REG_SZ, value)
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)


def category_page(title, categories):
    content = QWidget()
    layout = QVBoxLayout(content)
    layout.setContentsMargins(30,20,30,20)
    layout.setSpacing(20)

    for heading, rows in categories:
        category = QVBoxLayout()
        category.setSpacing(8)

        heading_label = QLabel(heading)
        heading_label.setStyleSheet(f"color: {BUTTON}; font-size: 28px; background: transparent;")
        category.addWidget(heading_label)

        card = QFrame()
        card.setObjectName("card")
        card.setStyleSheet(f"QFrame#card {{ background-color: {SIDEBAR}; border-radius: 12px; }}")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(12,12,12,12)
        card_layout.setSpacing(12)
        for i, (text, widget) in enumerate(rows):
            if i > 0:
                line = QFrame()
                line.setFixedHeight(1)
                line.setStyleSheet(f"background-color: {BUTTON};")
                card_layout.addWidget(line)
            row = QHBoxLayout()
            label = QLabel(text)
            label.setStyleSheet(f"color: {BUTTON}; font-size: 16px; background: transparent;")
            row.addWidget(label, alignment=Qt.AlignTop)
            row.addStretch()
            row.addWidget(widget)
            card_layout.addLayout(row)
        category.addWidget(card)

        layout.addLayout(category)
    layout.addStretch()

    page = QScrollArea()
    page.setWidgetResizable(True)
    page.setFrameShape(QFrame.NoFrame)
    page.setStyleSheet(f"""
        QScrollBar:vertical {{
            background: {BG};
            width: 14px;
            border-radius: 5px;
            margin: 8px 4px 8px 0px;
        }}
        QScrollBar::handle:vertical {{
            background: {SCROLL};
            border-radius: 5px;
            min-height: 30px;
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
    """)
    page.setWidget(content)
    page.setWindowTitle(title)
    return page

def toggle_switch(settings_key):
    btn = QPushButton()
    btn.setCheckable(True)
    btn.setFixedSize(90, 26)

    knob = QLabel(btn)
    knob.setFixedSize(50, 26)
    knob.setAlignment(Qt.AlignCenter)
    knob.setAttribute(Qt.WA_Hover)

    anim = QPropertyAnimation(knob, b"pos", btn)
    anim.setDuration(200)
    anim.setEasingCurve(QEasingCurve.OutCubic)

    def style(on):
        knob.setText("Til" if on else "Fra")
        btn.setStyleSheet(f"QPushButton {{ background-color: {BUTTON if on else SCROLL}; border: none; border-radius: 13px; }}")
        knob.setStyleSheet(f"""
            QLabel {{ background-color: {SCROLL if on else BUTTON}; color: {BUTTON if on else TEXT}; border-radius: 13px; font-weight: bold; }}
            QLabel:hover {{ background-color: {BG if on else HOVER}; }}
        """)

    def update(on):
        style(on)
        _settings.setValue(settings_key, on)
        anim.stop()
        anim.setEndValue(QPoint(40 if on else 0, 0))
        anim.start()

    btn.toggled.connect(update)
    on = _settings.value(settings_key, True, type=bool)
    btn.setChecked(on)
    style(on)
    knob.move(40 if on else 0, 0)
    return btn

def pk_table(data_dict, key_placeholder, value_placeholder, settings_key):
    container = QWidget()
    container.setStyleSheet("background: transparent;")
    container.setFixedWidth(240)
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0,0,0,0)
    layout.setSpacing(6)

    list_widget = QListWidget()
    list_widget.setFixedHeight(140)
    list_widget.setSelectionMode(QListWidget.NoSelection)
    list_widget.setStyleSheet(f"""
        QListWidget {{ background-color: {BUTTON}; color: {TEXT}; border: none; border-radius: 12px; }}
        QScrollBar:vertical {{ background: {BUTTON}; }}
    """)
    layout.addWidget(list_widget)

    line_style = f"QLineEdit {{ background-color: {BUTTON}; color: {TEXT}; border: none; border-radius: 8px; padding: 4px 8px; }}"
    name_input = QLineEdit()
    name_input.setPlaceholderText(key_placeholder)
    name_input.setStyleSheet(line_style)
    value_input = QLineEdit()
    value_input.setPlaceholderText(value_placeholder)
    value_input.setFixedWidth(60)
    value_input.setStyleSheet(line_style)
    add_btn = QPushButton("+")
    add_btn.setFixedSize(28, 28)
    add_btn.setStyleSheet(button_style)

    def save():
        _settings.setValue(settings_key, json.dumps(data_dict))

    items = {}

    def insert_row(name, value):
        index = sum(1 for n in items if n.lower() < name.lower())
        row = QWidget()
        row.setStyleSheet("background: transparent;")
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(6,2,6,2)
        label = QLabel(f"{name}: {value}")
        label.setStyleSheet(f"color: {TEXT}; background: transparent;")
        row_layout.addWidget(label)
        row_layout.addStretch()
        del_btn = QPushButton("x")
        del_btn.setFixedSize(20,20)
        del_btn.setStyleSheet(f"""
            QPushButton {{ background: transparent; border: none; color: {TEXT}; font-weight: bold; }}
            QPushButton:hover {{ color: #da373c; }}
        """)
        del_btn.clicked.connect(lambda _=False, n=name: remove(n))
        row_layout.addWidget(del_btn)
        item = QListWidgetItem()
        item.setSizeHint(QSize(200, 26))
        list_widget.insertItem(index, item)
        list_widget.setItemWidget(item, row)
        items[name] = item

    def remove_row(name):
        item = items.pop(name, None)
        if item:
            list_widget.takeItem(list_widget.row(item))

    def refresh():
        list_widget.clear()
        items.clear()
        for name, value in data_dict.items():
            insert_row(name, value)

    def remove(name):
        del data_dict[name]
        save()
        remove_row(name)

    def add():
        name = name_input.text().strip()
        try:
            value = float(value_input.text().strip().replace(",", "."))
        except ValueError:
            return
        if not name or not math.isfinite(value):
            return
        for key in [k for k in data_dict if k.lower() == name.lower()]:
            del data_dict[key]
            remove_row(key)
        data_dict[name] = value
        save()
        name_input.clear()
        value_input.clear()
        insert_row(name, value)

    add_btn.clicked.connect(add)
    name_input.returnPressed.connect(add)
    value_input.returnPressed.connect(add)

    add_row = QHBoxLayout()
    add_row.addWidget(name_input)
    add_row.addWidget(value_input)
    add_row.addWidget(add_btn)
    layout.addLayout(add_row)

    def reset():
        if not container.window().ask_close("Nulstil tabel", "Er du sikker?\nDine egne værdier bliver slettet.", "Nulstil"):
            return
        data_dict.clear()
        data_dict.update(PK_DEFAULTS[settings_key])
        _settings.remove(settings_key)
        refresh()

    reset_btn = QPushButton("Nulstil")
    reset_btn.setStyleSheet(button_style)
    reset_btn.clicked.connect(reset)
    layout.addWidget(reset_btn)

    refresh()
    return container

def word_table(settings_key, on_change):
    container = QWidget()
    container.setStyleSheet("background: transparent;")
    container.setFixedWidth(240)
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0,0,0,0)
    layout.setSpacing(6)

    list_widget = QListWidget()
    list_widget.setFixedHeight(140)
    list_widget.setSelectionMode(QListWidget.NoSelection)
    list_widget.setStyleSheet(f"""
        QListWidget {{ background-color: {BUTTON}; color: {TEXT}; border: none; border-radius: 12px; }}
        QScrollBar:vertical {{ background: {BUTTON}; }}
    """)
    layout.addWidget(list_widget)

    word_input = QLineEdit()
    word_input.setPlaceholderText("Ord")
    word_input.setStyleSheet(f"QLineEdit {{ background-color: {BUTTON}; color: {TEXT}; border: none; border-radius: 8px; padding: 4px 8px; }}")
    add_btn = QPushButton("+")
    add_btn.setFixedSize(28, 28)
    add_btn.setStyleSheet(button_style)

    items = {}

    def save():
        _settings.setValue(settings_key, json.dumps(list(items)))

    def insert_row(word):
        index = sum(1 for w in items if w < word)
        row = QWidget()
        row.setStyleSheet("background: transparent;")
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(6,2,6,2)
        label = QLabel(word)
        label.setStyleSheet(f"color: {TEXT}; background: transparent;")
        row_layout.addWidget(label)
        row_layout.addStretch()
        del_btn = QPushButton("x")
        del_btn.setFixedSize(20,20)
        del_btn.setStyleSheet(f"""
            QPushButton {{ background: transparent; border: none; color: {TEXT}; font-weight: bold; }}
            QPushButton:hover {{ color: #da373c; }}
        """)
        del_btn.clicked.connect(lambda _=False, w=word: remove(w))
        row_layout.addWidget(del_btn)
        item = QListWidgetItem()
        item.setSizeHint(QSize(200, 26))
        list_widget.insertItem(index, item)
        list_widget.setItemWidget(item, row)
        items[word] = item

    def refresh():
        list_widget.clear()
        items.clear()
        for word in json.loads(_settings.value(settings_key, "[]")):
            insert_row(word)

    def remove(word):
        list_widget.takeItem(list_widget.row(items.pop(word)))
        save()
        on_change(word, False)

    def add():
        word = word_input.text().strip().lower()
        if len(word.split()) != 1 or word in items:
            return
        insert_row(word)
        save()
        word_input.clear()
        on_change(word, True)

    add_btn.clicked.connect(add)
    word_input.returnPressed.connect(add)

    add_row = QHBoxLayout()
    add_row.addWidget(word_input)
    add_row.addWidget(add_btn)
    layout.addLayout(add_row)

    def reset():
        if not container.window().ask_close("Nulstil ordbog", "Er du sikker?\nAlle dine ord bliver slettet.", "Nulstil"):
            return
        for word in items:
            on_change(word, False)
        _settings.remove(settings_key)
        refresh()

    reset_btn = QPushButton("Nulstil")
    reset_btn.setStyleSheet(button_style)
    reset_btn.clicked.connect(reset)
    layout.addWidget(reset_btn)

    container.refresh = refresh
    refresh()
    return container

CONSTANT_LATEX = {
    r"\pi": "π",
    r"\exponentialE": "ℯ",
    r"\mathit{c}": "𝑐",
    r"\mathit{g}": "𝑔",
    r"\mathit{G}": "𝐺",
    r"\mathit{h}": "ℎ",
    r"\mathit{e}": "𝑒",
    r"\mathit{k}_{B}": "𝑘",
    r"\mathit{N}_{A}": "𝑁",
    r"\mathit{R}": "𝑅",
    r"\mathit{F}": "𝐹",
    r"\mathit{\epsilon}_{0}": "𝜀",
    r"\mathit{\mu}_{0}": "𝜇",
    r"\mathit{\sigma}": "𝜎",
    r"\mathit{m}_{e}": "𝑚",
    r"\mathit{m}_{p}": "𝑝",
    r"\mathit{K}_{w}": "𝐾",
    r"\mathit{V}_{m}": "𝑉",
    r"\mathit{\hbar}": "ħ",
    r"\imaginaryI": "ⅈ",


}


GREEK = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ",
    "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "µ", "nu": "ν", "xi": "ξ", "pi": "π", "rho": "ρ",
    "sigma": "σ", "tau": "τ", "upsilon": "υ", "phi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ",
    "Upsilon": "Υ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
}

ELEMENT_NAMES = """Brint Helium Lithium Beryllium Bor Carbon Kvælstof Ilt Fluor Neon Natrium Magnesium Aluminium Silicium Fosfor
Svovl Klor Argon Kalium Calcium Scandium Titan Vanadium Krom Mangan Jern Kobolt Nikkel Kobber Zink Gallium Germanium Arsen Selen
Brom Krypton Rubidium Strontium Yttrium Zirconium Niobium Molybdæn Technetium Ruthenium Rhodium Palladium Sølv Cadmium Indium Tin
Antimon Tellur Jod Xenon Cæsium Barium Lanthan Cerium Praseodym Neodym Promethium Samarium Europium Gadolinium Terbium Dysprosium
Holmium Erbium Thulium Ytterbium Lutetium Hafnium Tantal Wolfram Rhenium Osmium Iridium Platin Guld Kviksølv Thallium Bly Bismuth
Polonium Astat Radon Francium Radium Actinium Thorium Protactinium Uran Neptunium Plutonium Americium Curium Berkelium Californium
Einsteinium Fermium Mendelevium Nobelium Lawrencium Rutherfordium Dubnium Seaborgium Bohrium Hassium Meitnerium Darmstadtium
Røntgenium Copernicium Nihonium Flerovium Moscovium Livermorium Tennessin Oganesson""".split()

LATIN_NAMES = """Hydrogenium Helium Lithium Beryllium Borum Carboneum Nitrogenium Oxygenium Fluorum Neon Natrium Magnesium Aluminium Silicium
Phosphorus Sulfur Chlorum Argon Kalium Calcium Scandium Titanium Vanadium Chromium Manganum Ferrum Cobaltum Niccolum Cuprum Zincum
Gallium Germanium Arsenicum Selenium Bromum Krypton Rubidium Strontium Yttrium Zirconium Niobium Molybdaenum Technetium Ruthenium
Rhodium Palladium Argentum Cadmium Indium Stannum Stibium Tellurium Iodum Xenon Caesium Barium Lanthanum Cerium Praseodymium
Neodymium Promethium Samarium Europium Gadolinium Terbium Dysprosium Holmium Erbium Thulium Ytterbium Lutetium Hafnium Tantalum
Wolframium Rhenium Osmium Iridium Platinum Aurum Hydrargyrum Thallium Plumbum Bismuthum Polonium Astatium Radon Francium Radium
Actinium Thorium Protactinium Uranium Neptunium Plutonium Americium Curium Berkelium Californium Einsteinium Fermium Mendelevium
Nobelium Lawrencium Rutherfordium Dubnium Seaborgium Bohrium Hassium Meitnerium Darmstadtium Roentgenium Copernicium Nihonium
Flerovium Moscovium Livermorium Tennessium Oganesson""".split()

ELEMENT_SERIES = {
    1: ("Andre ikkemetaller", "#a8d5a2"), 2: ("Ædelgas", "#c3b1e1"), 3: ("Alkalimetal", "#f4a6a6"),
    4: ("Jordalkalimetal", "#f6c89f"), 5: ("Halvmetal", "#9fd3c7"), 6: ("Halogen", "#f7e39c"),
    7: ("Andre metaller", "#c9c9c9"), 8: ("Overgangsmetal", "#a9c8f0"), 9: ("Lanthanid", "#e5b3d6"),
    10: ("Actinid", "#e0b8a0"),
}

def element_mass(e):
    if e.is_radioactive and e.atomic_number not in (90, 91, 92):
        return f"({e.atomic_weight:.0f})"
    return f"{e.atomic_weight:.5g}".replace(".", ",")

def electron_shells(e):
    from mendeleev.econf import ElectronicConfiguration
    return list(ElectronicConfiguration(e.electronic_configuration).electrons_per_shell().values())

class VerticalLabel(QWidget):
    def __init__(self, text, color):
        super().__init__()
        self.text, self.color = text, color
        self.setFixedWidth(24)
        self.setMinimumHeight(self.fontMetrics().horizontalAdvance(text) + 12)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(self.color))
        painter.drawRoundedRect(self.rect(), 3, 3)
        painter.setPen(QColor(TEXT))
        painter.rotate(90)
        painter.drawText(QRectF(6, -self.width(), self.height() - 12, self.width()), Qt.AlignLeft | Qt.AlignVCenter, self.text)

class FitView(QGraphicsView):
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)

CALCULUS = re.compile(r"\\(int|sum|lim)(?![A-Za-z])|\\frac\{\\differentialD\}")
INTEGRAL_PARTS = re.compile(r"\\frac\{\\differentialD\}\{\\differentialD|\\int(?![A-Za-z])|\\differentialD")


def latex_group(s, i):
    while s[i] == " ":
        i += 1
    if s[i] != "{":
        m = re.compile(r"\\[A-Za-z]+|.").match(s, i)
        return m.group(), m.end()
    depth = 0
    for j in range(i, len(s)):
        depth += {"{": 1, "}": -1}.get(s[j], 0)
        if depth == 0:
            return s[i + 1:j], j + 1
    raise ValueError

def calculus_operand(s, i):
    while i < len(s) and s[i] == " ":
        i += 1
    if i < len(s) and s[i] == "(":
        depth = 0
        for j in range(i, len(s)):
            depth += {"(": 1, ")": -1}.get(s[j], 0)
            if depth == 0:
                return s[i + 1:j], j + 1
    return s[i:], len(s)

def calculus_call(s, i, kind):
    scripts = {}
    while i < len(s) and s[i] in "_^":
        scripts[s[i]], i = latex_group(s, i + 1)
    scripts = {k: Latex_to_calc(v) for k, v in scripts.items()}

    if kind == "int":
        depth = 1
        for part in INTEGRAL_PARTS.finditer(s, i):
            depth += {r"\int": 1, r"\differentialD": -1}.get(part.group(), 0)
            if depth == 0:
                break
        else:
            raise ValueError
        body = Latex_to_calc(s[i:part.start()])
        var, end = latex_group(s, part.end())
        var = Latex_to_calc(var)
        if scripts:
            return f"integrate({body}, ({var}, {scripts['_']}, {scripts['^']}))", end
        return f"integrate({body}, {var})", end

    if kind is None:
        var, i = latex_group(s, i)
        var = Latex_to_calc(var.removeprefix(r"\differentialD"))
        body, end = calculus_operand(s, i)
        return f"diff({Latex_to_calc(body)}, {var})", end

    body, end = calculus_operand(s, i)
    if kind == "sum":
        if not scripts:
            return f"Sum({Latex_to_calc(body)})", end
        k, a = scripts["_"].split("=", 1)
        return f"summation({Latex_to_calc(body)}, ({k}, {a}, {scripts['^']}))", end
    x, a = scripts["_"].split("->", 1)
    return f"limit({Latex_to_calc(body)}, {x}, {a})", end


def calculus_to_calc(s):
    m = CALCULUS.search(s)
    if not m:
        return s
    try:
        call, end = calculus_call(s, m.end(), m.group(1))
    except (IndexError, KeyError, ValueError):
        return s
    return s[:m.start()] + call + calculus_to_calc(s[end:])

def Latex_to_calc(s: str) -> str:
    s = s.replace(r"\placeholder{}", "")
    s = s.replace(r"\_", "\x00")
    s = re.sub(r"\\rightleftharpoons(?![A-Za-z])\s*", "<->", s)
    s = re.sub(r"\\(to|rightarrow|longrightarrow)(?![A-Za-z])\s*", "->", s)
    s = s.replace(r"\left", "").replace(r"\right", "")
    for latex, char in CONSTANT_LATEX.items():
        s = s.replace(latex, f" {char} ")

    s = re.sub(r"\\angle(?![A-Za-z])\s*", "VinkelVektor", s)
    s = re.sub(r"\{(\\(?:vec|overrightarrow)\{(?:[^{}]|\{[^{}]*\})*\})\}(?=_)", r"\1", s)
    s = re.sub(r"\\(?:vec|overrightarrow)\{\\mathnormal\{e\}\}_\{\\(?:vec|overrightarrow)\{([^{}]*)\}\}", r"EnhedsVektor(\\vec{\1})", s)
    s = re.sub(r"\\overset\{\\text\{\\\^(?:\{\})?\}\}\{\\(?:vec|overrightarrow)\{([^{}]*)\}\}", r"TværVektor(\\vec{\1})", s)
    s = re.sub(r"\\!\\(?:vec|overrightarrow)\{\\:\\hat\{([^{}]*)\}\}", r"TværVektor(\\vec{\1})", s)
    s = re.sub(r"\\hat\{([^{}]*)\}", r"TværVektor(\\vec{\1})", s)
    s = re.sub(r"\\(?:vec|overrightarrow)\{([^{}]*)\}_\{\\(?:vec|overrightarrow)\{([^{}]*)\}\}", r"Projektion(\\vec{\1},\\vec{\2})", s)

    s = re.sub(r"\\[lr]?vert(?![A-Za-z])", "|", s)
    s = re.sub(r"\|([^|]*)\|", r"Abs(\1)", s)
    s = s.replace(r"\lbrack", "[").replace(r"\rbrack", "]")
    s = s.replace(r"\lbrace", "\x01").replace(r"\rbrace", "\x02")
    s = s.replace(r"\{", "\x01").replace(r"\}", "\x02")
    s = s.replace(r"\cdot", "*").replace(r"\times", "×")
    s = s.replace(r"\#", "#")
    
    s = re.sub(r"\\(ln|log|exp)(?![A-Za-z])", r"\1", s)
    s = re.sub(r"\^\{\\prime\}", "'", s)
    s = re.sub(r"\\[,;:! ]", " ", s)
    s = re.sub(r"\\mu\s*", "µ", s)
    s = re.sub(r"\\(" + "|".join(GREEK) + r")(?![A-Za-z])", lambda m: GREEK[m.group(1)], s)
    s = s.replace(r"\%", "%")
    s = s.replace(r"\$", "$").replace(r"\&", "&")
    s = s.replace(r"\infty", "oo")

    s = calculus_to_calc(s)

    prev = None

    while prev != s:
        prev = s
        s = re.sub(r"\\textcolor\{[^{}]*\}\{([^{}]*)\}", r"\1", s)
        s = re.sub(r"\\(?:mathrm|mathbf|text|operatorname)\{([^{}]*)\}", r"\1", s)
        s = re.sub(r"\\(?:vec|overrightarrow)\{([^{}]*)\}", lambda m: m.group(1) + "\x00vec", s)
        s = re.sub(r"\\frac\s*([^\s{}\\\[\]])", r"\\frac{\1}", s)
        s = re.sub(
            r"\\frac\{([^{}]*)\}\s*([^\s{}\\])", r"\\frac{\1}{\2}", s
        )
        s = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", s)
        s = re.sub(r"\\sqrt\s*([^\s{}\\])", r"\\sqrt{\1}", s)
        s = re.sub(r"\\sqrt\{([^{}]*)\}", r"sqrt(\1)", s)

        s = re.sub(r"_\{([^{}]*)\}", r"\1", s)
        s = re.sub(
            r"\^\{([^{}]*)\}(?=(\d?))",
            lambda m: "^"
            + (
                m.group(1)
                if re.fullmatch(r"-?\d+|\d*[+-]", m.group(1)) and not m.group(2)
                else f"({m.group(1)})"
            ),
            s,
        )

    s = re.sub(r"_(\w)", r"\1", s)
    s = re.sub(r"\^(\w)", r"^\1", s)

    s = re.sub(r"\[\s+", "[", s)
    s = re.sub(r"(?<!\s)\s+\]", "]", s)
    s = re.sub(r"\]{2,}", "]", s)
    s = re.sub(
        r"\[([^\]]*)\]",
        lambda m: "["
        + re.sub(r"\(([^()]*)\)/\(([^()]*)\)", lambda f: f[1] + "/" + f[2].replace("*", "/"), m.group(1))
        + "]",
        s,
    )

    return s.strip().replace("\x00", "_").replace("\x01", "{").replace("\x02", "}")

def vector_to_latex(v):
    unit = str(v.unit).partition(" ")[2]
    return r"\begin{pmatrix}" + r"\\".join(calc_to_latex(c) for c in v.cordinates) + r"\end{pmatrix}" + (r"\ " + calc_to_latex(unit) if unit else "")


def sympy_to_latex(value):
    return re.sub(r"([0-9]\}*) (\{[0-9])", r"\1 \\cdot \2", sympy.latex(value))

def calc_to_latex(s) -> str:
    s = str(s).replace("{", "\x01").replace("}", "\x02")
    s = re.sub(r"(?<![\w\\])([^\W\d]\w*?)(?:\\_|_)vec(?!\w)", r"\\vec{\1}", s)
    s = re.sub(r"sqrt\(([^()]*)\)", r"\\sqrt{\1}", s)

    s = re.sub(r"\d+\.\d{7,}(?:e[+-]?\d+)?", lambda m: f"{float(m.group()):.6g}", s)
    s = re.sub(
        r"(\d(?:\.\d+)?)e([+-]?\d+)",
        lambda m: f"{m.group(1)}\\cdot{{10}}^{{{int(m.group(2))}}}",
        s,
    )
    s = re.sub(r"\^([\d.]+)", r"^{\1}", s)
    s = re.sub(r"([^\s/]+)/([^\s/]+)", r"\\frac{\1}{\2}", s)


    s = re.sub(r"(?<=[A-Za-z\)])(\d+)", r"_{\1}", s)

    s = re.sub(r"(?<=[A-Za-z\)\}])([+-])(?=$|\s)", r"^{\1}", s)
    s = (
        s.replace("<->", r"\rightleftharpoons ")
        .replace("->", r"\to ")
        .replace("*", r"\cdot ")
    )
    s = s.replace(" ", r"\ ").replace("\x01", r"\{").replace("\x02", r"\}")
    return r"\mathrm{" + s + "}"


def latex_text(s):
    esc = {
        "\\": r"\backslash ",
        "{": r"\{",
        "}": r"\}",
        "#": r"\#",
        "%": r"\%",
        "_": r"\_",
        "&": r"\&",
        "$": r"\$",
        "^": r"\^{}",
        "~": r"\~{}",
    }
    text = lambda p: r"\text{" + "".join(esc.get(c, c) for c in p) + "}"
    parts = re.split(r"(?<!\w)([^\W\d]\w*?)_vec(?!\w)", s)
    return "".join(
        r"\vec{" + text(p) + "}" if i % 2 else text(p)
        for i, p in enumerate(parts)
        if p or len(parts) == 1
    )



MAX_LOOP_ROWS = 50

class _InterpreterBridge(QObject):
    contextChanged = Signal(str, str)
    definitionsChanged = Signal(str)
    finished = Signal(int, str)
    modeChanged = Signal(str)
    escaped = Signal()
    dirtyChanged = Signal(bool)
    historyChanged = Signal(bool, bool)
    leaked = Signal()
    bjerrumExported = Signal(str)
    styleChanged = Signal(bool, bool, str, str)
    wordAdded = Signal(str)

    def __init__(self,parent = None):
        super().__init__(parent)
        self.pool = multiprocessing.Pool(1, _InterpreterBridge.evaluate_in_worker, ("[]",))
        self.job = None
        self.leaked.connect(self.restart)
        self.bjerrumExported.connect(self.export_bjerrum)

    @staticmethod
    def evaluate_in_worker(data):
        load_dict_from_settings("pKa_values", pKa_values)
        load_dict_from_settings("pKb_values", pKb_values)
        return _InterpreterBridge.evaluate(None, data), threading.active_count() > 1

    @Slot(bool, bool, str, str)
    def setStyle(self, bold, italic, color, highlight):
        self.styleChanged.emit(bold, italic, color, highlight)

    @Slot(result=str)
    def userWords(self):
        return _settings.value("spell_words", "[]")

    @Slot(str)
    def addWord(self, word):
        words = json.loads(_settings.value("spell_words", "[]"))
        if word not in words:
            _settings.setValue("spell_words", json.dumps(words + [word]))
            self.wordAdded.emit(word)

    @Slot(bool)
    def reportDirty(self, dirty):
        self.dirtyChanged.emit(dirty)

    @Slot(bool, bool)
    def reportHistory(self, can_undo, can_redo):
        self.historyChanged.emit(can_undo, can_redo)

    @Slot(str)
    def reportMode(self, mode):
        self.modeChanged.emit(mode)

    @Slot(str, str)
    def reportContext(self, latex, mode):
        self.contextChanged.emit(latex, mode)

    @Slot()
    def escape(self):
        self.escaped.emit()

    def done(self, run_id,rows, leaked):
        rows = json.loads(rows)
        for kind, data, *_ in rows:
            if kind == "bjerrum":
                self.bjerrumExported.emit(data)
            elif kind == "defs":
                self.definitionsChanged.emit(data)
        self.finished.emit(run_id, json.dumps([row for row in rows if row[0] not in ("bjerrum", "defs")]))
        if leaked:
            self.leaked.emit()

    @Slot(str)
    def export_bjerrum(self, pks):
        chem.bjerrum(json.loads(pks))

    @Slot()
    def restart(self):
        if self.job is None or self.job.ready():
            self.cancel()

    @Slot(result=str)
    def help(self):
        return json.dumps({
            name: [calc_to_latex(line.replace("_", r"\_").replace("%", r"\%")) for line in text.splitlines()]
            for name, text in interpreter.EV().help_text.items()
        })

    def evaluate(self, data):
        latex_lines = json.loads(data)
        ev = interpreter.EV()
        try:
            result = ev.ev("\n".join(Latex_to_calc(l) for l in latex_lines))
        except Exception as e:
            return json.dumps([["error", latex_text(f"Error: {e}")]])

        rows = []
        for i, latex in enumerate(latex_lines):
            rows.append(["code", latex])
            value = result.get(i, "")
            values = value if isinstance(value, list) else [value]
            exports = [v for v in values if isinstance(v, chem.BjerrumExport)]
            values = [v for v in values if not isinstance(v, chem.BjerrumExport)] + exports[-1:]
            if len(values) > MAX_LOOP_ROWS:
                rows.append(["result", r"\Rightarrow\:" + latex_text(f"... {len(values) - MAX_LOOP_ROWS} resultater skjult")])
                values = values[-MAX_LOOP_ROWS:]
            for value in values:
                try:
                    if isinstance(value, chem.BjerrumExport):
                        rows.append(["bjerrum", json.dumps(value.pks)])
                        continue

                    if isinstance(value, interpreter.Text):
                        rows.append(["result", r"\Rightarrow\:" + latex_text(value)])
                        continue

                    if isinstance(value, Vector):
                        rows.append(["result", r"\Rightarrow\:" + vector_to_latex(value)])
                        continue

                    if isinstance(value, dict):
                        rows.append(["result", r"\Rightarrow\:" + r",\ ".join(f"{sympy.latex(k)} = {calc_to_latex(v) if isinstance(v, (sympy.Float, quantity.quantity)) else sympy.latex(v)}" for k, v in value.items())])
                        continue

                    if isinstance(value, sympy.Basic) and not isinstance(value, sympy.Float):
                        rows.append(["result", r"\Rightarrow\:" + sympy_to_latex(value)])
                        continue

                    if isinstance(value, utils.FunctionPlot):
                        rows.append(["plot", json.dumps({"functions": value.functions, "start": value.start, "end": value.end, "xUnit": value.x_unit, "yUnit": value.y_unit})])
                        continue

                    if isinstance(value, Figure):
                        buf = io.BytesIO()
                        value.savefig(buf, format = "png")
                        rows.append(["image", "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(), "data:image/svg+xml;base64," + base64.b64encode(print_version(value)).decode()])
                        continue
                    for res in str(value).splitlines():
                        if res.startswith("Error"):
                            rows.append(["error", r"\Rightarrow\:" + latex_text(res)])
                        else:
                            rows.append(
                                [
                                    "result",
                                    r"\Rightarrow\:"
                                    + calc_to_latex(
                                        res.replace("_", r"\_").replace("%", r"\%")
                                    ),
                                ]
                            )
                except Exception as e:
                    rows.append(["error", r"\Rightarrow\:" + latex_text(f"Error: {e}")])
        defs = []
        for k, v in ev.variables.items():
            name = sympy.latex(sympy.Symbol(k.removesuffix("_vec")))
            if isinstance(v.value, Vector):
                defs.append(rf"\overrightarrow{{{name}}}=" + vector_to_latex(v.value))
            elif v.var_type == "str":
                defs.append(name + "=" + latex_text(f'"{v.value}"'))
            else:
                defs.append(name + "=" + calc_to_latex(v.value))
        for k, f in ev.custom_exprs.items():
            defs.append(k + r"\left(" + ",".join(map(sympy.latex, f.variables)) + r"\right)=" + sympy_to_latex(ev.custom_displays[k]))
        rows.append(["defs", json.dumps(defs)])
        return json.dumps(rows)

    @Slot(int, str)
    def run(self,run_id,data):
        if self.job and not self.job.ready():
            self.cancel()
        self.job = self.pool.apply_async(_InterpreterBridge.evaluate_in_worker,(data,),
            callback=lambda result: self.done(run_id,*result),
            error_callback=lambda e: self.finished.emit(run_id, json.dumps([["error", latex_text(f'Error: {e}')]])))
        
    @Slot()
    def cancel(self):
        if self.pool:
            self.pool.terminate()
        self.pool = multiprocessing.Pool(1, _InterpreterBridge.evaluate_in_worker, ("[]",))
        self.job = None


class _KetcherBridge(QObject):
    smilesReady = Signal(str)


    @Slot(str)
    def setSmiles(self, s):
        self.smilesReady.emit(s)

class _Bridge(QObject):
    changed = Signal(str)
    entered = Signal()

    def __init__(self):
        super().__init__()
        self.latex = ""

    @Slot(str)
    def setLatex(self, s):
        self.latex = s
        self.changed.emit(s)

    @Slot()
    def pressEnter(self):
        self.entered.emit()


class MathInput(QWebEngineView):
    returnPressed = Signal()

    def __init__(self, placeholder="", parent=None, text_mode=False, height=LINE_HEIGHT):
        super().__init__(parent)
        self.setFixedHeight(height)
        self._placeholder = placeholder
        self._loaded = False
        self._bridge = _Bridge()
        self._channel = QWebChannel(self.page())
        self._channel.registerObject("bridge", self._bridge)
        self.page().setWebChannel(self._channel)
        self.page().setBackgroundColor(QColor(SIDEBAR))

        self._bridge.entered.connect(self.returnPressed)
        self.loadFinished.connect(self._on_loaded)
        url = QUrl.fromLocalFile(
            str(resource_path("./Assets_math_live/mathfield.html"))
        )
        if text_mode:
            url.setQuery("mode=text")
        self.load(url)

    def text(self):
        return Latex_to_calc(self._bridge.latex)

    def setText(self, s):
        self._bridge.latex = str(s)
        if self._loaded:
            self.page().runJavaScript(f"setValue({json.dumps(self._bridge.latex)})")

    def setStyleSheet(self, _):
        pass

    def setPlaceholderText(self, t):
        self._placeholder = t
        self.page().runJavaScript(f"setPlaceholder({json.dumps(t)})")

    def clear(self):
        self.page().runJavaScript("clearField()")

    def _on_loaded(self, ok):
        if not ok:
            print("MathInput: failed to load", self.url())
            return
        self._loaded = True
        self.setPlaceholderText(self._placeholder)
        if self._bridge.latex:
            self.page().runJavaScript(f"setValue({json.dumps(self._bridge.latex)})")

class PlainField(QLineEdit):
    def __init__(self, placeholder="", read_only=False):
        super().__init__()
        self.setPlaceholderText(placeholder)
        self.setReadOnly(read_only)
        self.setFixedHeight(LINE_HEIGHT)
        self.setStyleSheet(f"QLineEdit {{ background-color: {BUTTON}; color: {TEXT}; border: 1px solid {HEADER}; border-radius: 8px; padding: 0 8px; font-family: 'Segoe UI'; font-size: 12px; }}")

class MathOutput(QWebEngineView):
    def __init__(self, placeholder="", parent=None):
        super().__init__(parent)
        self.setFixedHeight(36)
        self._placeholder = placeholder
        self._raw = ""
        self._loaded = False
        self.page().setBackgroundColor(QColor(SIDEBAR))
        self.loadFinished.connect(self._on_loaded)
        url = QUrl.fromLocalFile(str(resource_path("Assets_math_live/mathfield.html")))
        url.setQuery("readonly=1")
        self.load(url)

    def _on_loaded(self, ok):
        if not ok:
            print("MathOutput: failed to load", self.url())
            return
        self._loaded = True
        self.setPlaceholderText(self._placeholder)
        # self.setAccent(ACCENT)
        self._push()

    def _push(self):
        if self._raw.startswith("Error"):
            latex = latex_text(self._raw)
        else:
            latex = calc_to_latex(self._raw.replace("%", r"\%")) if self._raw else ""
        self.page().runJavaScript(f"setValue({json.dumps(latex)})")

    def setText(self, s):
        self._raw = str(s)
        if self._loaded:
            self._push()

    setPlainText = setText

    def text(self):
        return self._raw

    def setPlaceholderText(self, t):
        self._placeholder = t
        self.page().runJavaScript(f"setPlaceholder({json.dumps(t)})")

    def setReadOnly(self, _):
        pass

    def setStyleSheet(self, _):
        pass

class _HeightBridge(QObject):
    resized = Signal(int)
    inserted = Signal(str)

    @Slot(int)
    def setHeight(self, h):
        self.resized.emit(h)

    @Slot(str)
    def insert(self, latex):
        self.inserted.emit(latex)

class DefinitionList(QWebEngineView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.defs = "[]"
        self.loaded = False
        self.setFixedHeight(1)
        self.bridge = _HeightBridge()
        self.bridge.resized.connect(self.setFixedHeight)
        channel = QWebChannel(self.page())
        channel.registerObject("bridge", self.bridge)
        self.page().setWebChannel(channel)
        self.page().setBackgroundColor(QColor(BG))
        self.loadFinished.connect(self.on_loaded)
        self.load(QUrl.fromLocalFile(str(resource_path("Assets_math_live/definitioner.html"))))

    def on_loaded(self, ok):
        self.loaded = True
        self.set_definitions(self.defs)

    def set_definitions(self, defs):
        self.defs = defs
        if self.loaded:
            self.page().runJavaScript(f"setDefinitions({defs})")

class TextOutput(QTextEdit): 
    def __init__(self, placeholder="", parent=None, height=BOX_HEIGHT):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setPlaceholderText(placeholder)
        self.setMinimumHeight(height)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setStyleSheet(f"""
            QTextEdit {{
                background-color: {BUTTON}; color: {TEXT};
                border: none; border-radius: 4px; padding: 4px; font-size: 12px;
            }}
            QScrollBar:vertical {{
                background: {HOVER};
                width: 12px;
                border-radius: 5px;
                margin: 4px 2px 4px 0px;
            }}
            QScrollBar::handle:vertical {{
                background: {SIDEBAR};
                border-radius: 5px;
                min-height: 30px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
        """)


    def setText(self, s):
        self.setPlainText(str(s))

    def text(self):
        return self.toPlainText()

def print_version(fig):
    fig.patch.set_facecolor("white")
    for ax in fig.axes:
        if ax.name == "3d":
            ax.set_facecolor("white")
        ax.tick_params(colors="black")
        for label in (ax.xaxis.label, ax.yaxis.label, ax.title):
            label.set_color("black")
        legend = ax.get_legend()
        box = legend.get_window_extent() if legend else None
        if legend and (ax.name =="3d" or not ax.bbox.contains((box.x0 + box.x1)/2, (box.y0 + box.y1)/2)):
            for text in legend.get_texts():
                text.set_color("black")
    buf = io.BytesIO()
    fig.savefig(buf,format="svg")
    return buf.getvalue()

class LicenseWindow(QDialog):
    activated = Signal(bool, str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Carbon: Licens manager")
        self.setWindowIcon(QIcon(str(ASSETS_DIR / "Carbon_Round.svg")))
        self.setModal(True)
        self.setFixedSize(360, 180)
        self.setStyleSheet(f"""
            QDialog {{ background-color: {BG}; }}
            QLabel {{ color: {TEXT}; }}
            QLineEdit {{
                background-color: {BUTTON};
                color: {TEXT};
                padding: 6px 10px;
                border: none;
                border-radius: 8px;
            }}
            QLineEdit:focus {{
                border: none;
            }}
            QPushButton {{
                background-color: {BUTTON};
                color: {TEXT};
                padding: 6px 14px;
                border: none;
                border-radius: 8px;
            }}
            QPushButton:hover {{ background-color: {HOVER}; }}
            QPushButton:default {{ border: none; }}
        """)

        layout = QVBoxLayout(self)
 
        self.key_input = QLineEdit()
        self.key_input.setPlaceholderText("Indtast licens her...")
        layout.addWidget(self.key_input)

        self.message = QLabel()
        self.message.setStyleSheet(f"color: {BUTTON}; background: transparent; padding-left: 10px;")
        layout.addWidget(self.message)

        button_row = QHBoxLayout()

        logo = QSvgWidget(str(ASSETS_DIR / "Carbon_Full.svg"))
        logo.renderer().setAspectRatioMode(Qt.KeepAspectRatio)
        logo.setFixedSize(150,75)
        button_row.addWidget(logo)
        button_row.addStretch()

        self.ok_btn = QPushButton("Ok")
        self.ok_btn.clicked.connect(self.try_accept)
        button_row.addWidget(self.ok_btn)

        cancel_btn = QPushButton("Afbryd")
        cancel_btn.clicked.connect(self.reject)
        button_row.addWidget(cancel_btn)

        layout.addLayout(button_row)

        self.activated.connect(self.finish_activation)

        self.version_label = QLabel(version, self)
        self.version_label.setStyleSheet(f"color: {BUTTON}; font-size: 10px; background: transparent;")
        self.version_label.adjustSize()
        self.version_label.move(
            self.width() - self.version_label.width() - 1,
            self.height() - self.version_label.height() - 1,
        )
    
    def try_accept(self):
        key = self.key_input.text().strip()
        licensed, data = license_manager.check_license(key)
        if not licensed:
            self.message.setText(data)
            return
        self.pending = key, data
        self.key_input.setFocus()
        self.ok_btn.setEnabled(False)
        self.message.setText("Aktiverer...")
        threading.Thread(target=self.run_activation, args=(key,), daemon=True).start()

    def run_activation(self, key):
        try:
            ok, msg = license_manager.activate(key)
        except Exception:
            ok, msg = False, "Fejl"
        self.activated.emit(bool(ok), str(msg))

    def finish_activation(self, ok, msg):
        self.ok_btn.setEnabled(True)
        if not ok:
            self.message.setText(msg)
            return
        try:
            license_manager.save_activation(*self.pending)
        except OSError:
            self.message.setText("Licensen kunne ikke gemmes")
            return
        self.accept()


# For biotek stamtræ
træ = biotek.graph()


def help_formula(latex, width):
    ratio = QApplication.primaryScreen().devicePixelRatio()
    buffer = io.BytesIO()
    figure = Figure()
    figure.text(0, 0, f"${latex}$", fontsize=11, color=BUTTON, math_fontfamily="dejavusans")
    figure.savefig(buffer, dpi=110 * ratio, format="png", transparent=True, bbox_inches="tight", pad_inches=0.03)
    pixmap = QPixmap()
    pixmap.loadFromData(buffer.getvalue())
    if pixmap.width() > width * ratio:
        pixmap = pixmap.scaledToWidth(int(width * ratio), Qt.SmoothTransformation)
    pixmap.setDevicePixelRatio(ratio)
    label = QLabel()
    label.setPixmap(pixmap)
    label.setStyleSheet("padding: 3px 0;")
    return label


def help_latex(text):
    return text.replace("->", r"\to ").replace("[", r"\left\lbrack ").replace("]", r"\right\rbrack ")


def help_button_style(color):
    return f"""
        QPushButton {{ background: transparent; border: none; color: {color}; font-weight: bold; font-size: 14px; }}
        QPushButton:hover {{ color: {HOVER}; }}
    """


class DraggablePanel(QWidget):
    def __init__(self, title, body_widget, parent=None, help=None):
        super().__init__(parent)
        self.help = help
        self.help_box = None
        self.help_open = False
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet(f"""
            DraggablePanel {{
                background-color: {SIDEBAR};
                border-radius: 8px;
            }}
        """)
        self.setMinimumWidth(240)
        self.resize(280, 280)

        self._drag_offset = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = QWidget()
        self.header.setFixedHeight(28)
        self.header.setStyleSheet(f"""
            background-color: {HEADER};
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
        """)
        self.header.installEventFilter(self)

        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(8, 0, 4, 0)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"color: {BUTTON}; font-weight: bold; border: none;")
        header_layout.addWidget(title_label)
        header_layout.addStretch()

        if hasattr(body_widget, "export"):
            export_btn = QToolButton()
            export_btn.setIcon(hover_icon("Save.svg"))
            export_btn.setAutoRaise(True)
            export_btn.setIconSize(QSize(14,14))
            export_btn.setFixedSize(20,20)
            export_btn.setToolTip("Eksporter")
            export_btn.setStyleSheet("QToolButton { background: transparent; border: none; }")
            export_btn.clicked.connect(body_widget.export)
            header_layout.addWidget(export_btn)

        if help:
            self.help_btn = QPushButton("?")
            self.help_btn.setFixedSize(20, 20)
            self.help_btn.setToolTip("Hjælp")
            self.help_btn.setStyleSheet(help_button_style(BUTTON))
            self.help_btn.clicked.connect(self.show_help)
            header_layout.addWidget(self.help_btn)

        close_btn = QPushButton("x")
        close_btn.setFixedSize(20, 20)
        close_btn.setStyleSheet(f"""
            QPushButton {{ background: transparent; border: none; color: {BUTTON}; font-weight: bold; font-size: 14px; }}
            QPushButton:hover {{ color: {HOVER}; }}
        """)
        close_btn.clicked.connect(self.hide)
        header_layout.addWidget(close_btn)

        layout.addWidget(self.header)

        self.body = body_widget
        self.body.setStyleSheet("background-color: transparent")
        self.body.setMinimumHeight(self.body.sizeHint().height())

        content = QWidget()
        content.setStyleSheet("background-color: transparent")
        self.content_layout = QVBoxLayout(content)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(0)
        self.content_layout.addWidget(self.body)

        scroll = QScrollArea()
        scroll.setWidget(content)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet(f"""
            QScrollArea {{ background: transparent; }}
            #qt_scrollarea_vcontainer {{ background: transparent; }}
            QScrollBar:vertical {{ background: transparent; width: 8px; }}
            QScrollBar::handle:vertical {{ background: {SCROLL}; border-radius: 4px; min-height: 30px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
        """)
        layout.addWidget(scroll)
        point_cursor(self)

    def show_help(self):
        if self.help_box is None:
            self.help_box = self.build_help()
            self.help_box.setMaximumHeight(0)
            self.content_layout.insertWidget(0, self.help_box)
            self.help_anim = QPropertyAnimation(self.help_box, b"maximumHeight", self)
            self.help_anim.setDuration(220)
            self.help_anim.setEasingCurve(QEasingCurve.OutCubic)
            self.help_anim.valueChanged.connect(lambda _: self.fit_to_parent())
        self.help_open = not self.help_open
        self.help_anim.stop()
        self.help_anim.setStartValue(self.help_box.maximumHeight())
        self.help_anim.setEndValue(self.help_box.layout().totalHeightForWidth(self.width()) if self.help_open else 0)
        self.help_anim.start()
        self.help_btn.setStyleSheet(help_button_style(HOVER if self.help_open else BUTTON))

    def build_help(self):
        box = QFrame()
        box.setStyleSheet(f"QFrame {{ background-color: {SIDEBAR}; border: none; }} QLabel {{ color: {BUTTON}; font-family: 'Segoe UI'; font-size: 12px; }}")
        layout = QVBoxLayout(box)
        layout.setContentsMargins(12, 10, 12, 12)
        layout.setSpacing(4)

        def text(html, style=""):
            label = QLabel(html)
            label.setWordWrap(True)
            label.setTextFormat(Qt.RichText)
            label.setStyleSheet(style)
            layout.addWidget(label)

        def heading(title):
            layout.addSpacing(6)
            text(title.upper(), f"color: {HOVER}; font-size: 10px; font-weight: bold; letter-spacing: 1px;")

        text(self.help["what"], "font-size: 13px;")
        heading("Sådan gør du")
        for i, step in enumerate(self.help["steps"], 1):
            text(f"<b>{i}.</b>&nbsp; {step}")
        if "formulas" in self.help:
            heading("Formel")
            for latex in self.help["formulas"]:
                layout.addWidget(help_formula(latex, self.width() - 24))
        if "note" in self.help:
            text(self.help["note"], f"color: {HOVER};")
        if "units" in self.help:
            heading("Standardenheder")
            grid = QGridLayout()
            grid.setHorizontalSpacing(16)
            grid.setVerticalSpacing(2)
            for row, (name, unit) in enumerate(self.help["units"]):
                grid.addWidget(QLabel(name), row, 0)
                grid.addWidget(QLabel(f"<b>{unit}</b>"), row, 1)
            grid.setColumnStretch(2, 1)
            layout.addLayout(grid)
        if self.help.get("tip"):
            heading("Tip")
            text("Sænket skrift: <b>Shift + bindestreg</b><br>Hævet skrift: <b>Shift + ^</b>")
        if "example" in self.help:
            heading("Eksempel")
            text(self.help["example"][0])
            button = QPushButton("Prøv eksempel")
            button.setStyleSheet(calc_button_style)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(self.try_example)
            layout.addSpacing(4)
            layout.addWidget(button)
        return box

    def try_example(self):
        fields = [w for w in self.body.findChildren(QWidget) if isinstance(w, MathInput) or (isinstance(w, PlainField) and not w.isReadOnly())]
        for field, value in zip(fields, self.help["example"][1]):
            field.setText(help_latex(value) if isinstance(field, MathInput) else value)
        next(b for b in self.body.findChildren(QPushButton) if b.text() == "Beregn").click()

    def eventFilter(self, obj, event):
        if obj is self.header:
            if (
                event.type() == event.Type.MouseButtonPress
                and event.button() == Qt.LeftButton
            ):
                self._drag_offset = event.position().toPoint()
                self.raise_()
                return True
            elif event.type() == event.Type.MouseMove and self._drag_offset is not None:
                new_pos = self.mapToParent(
                    event.position().toPoint() - self._drag_offset
                )
                new_pos = self._clamp_to_parent(new_pos)
                self.move(new_pos)
                return True
            elif event.type() == event.Type.MouseButtonRelease:
                self._drag_offset = None
                return True
        return super().eventFilter(obj, event)

    def fit_to_parent(self):
        height = self.header.height() + (self.help_box.maximumHeight() if self.help_box else 0) + self.body.minimumHeight()
        self.resize(self.width(), min(height, self.parent().height()))
        self.move(self._clamp_to_parent(self.pos()))

    def _clamp_to_parent(self, pos):
        if not self.parent():
            return pos
        parent_rect = self.parent().rect()
        x = max(0, min(pos.x(), parent_rect.width() - self.width()))
        y = max(0, min(pos.y(), parent_rect.height() - self.height()))
        return pos.__class__(x, y)

@dataclass
class Panel:
    label: str
    title: str
    build: callable
    size: tuple = (280, 280)

def clear_if_empty(body):
    plain = body.findChildren(PlainField)
    if any(field.text() for field in body.findChildren(MathInput) + [f for f in plain if not f.isReadOnly()]):
        return False
    for output in body.findChildren(MathOutput) + body.findChildren(TextOutput) + [f for f in plain if f.isReadOnly()]:
        output.setText("")
    return True

def unit_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    value_input = MathInput("Input[Enhed]")
    layout.addWidget(value_input)

    unit_row = QHBoxLayout()
    unit_input = MathInput("Ønsket enhed")
    unit_row.addWidget(unit_input)

    si_btn = QPushButton("SI")
    si_btn.setFixedSize(36,36)
    si_btn.setToolTip("Konverter til SI")
    si_btn.setStyleSheet(calc_button_style)
    unit_row.addWidget(si_btn)
    layout.addLayout(unit_row)

    calc_btn = QPushButton("Beregn")
    calc_btn.setStyleSheet(calc_button_style)
    layout.addWidget(calc_btn)

    output = MathOutput("Resultat")
    layout.addWidget(output)
    layout.addStretch()

    def calc():
        if clear_if_empty(body):
            return
        result = interpreter.EV().ev(f"EnhedKonvertering({value_input.text()},{unit_input.text()})")
        output.setText(result.get(0, ""))

    calc_btn.clicked.connect(calc)
    value_input.returnPressed.connect(calc)
    unit_input.returnPressed.connect(calc)
    si_btn.clicked.connect(lambda: unit_input.setText("SI"))

    return body

def pH_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    pKs_input = PlainField("pKs eller syrenavn")
    layout.addWidget(pKs_input)

    pKb_input = PlainField("pKb eller basenavn")
    layout.addWidget(pKb_input)

    konc_input = MathInput("Koncentration[Enhed]")
    layout.addWidget(konc_input)

    calc_btn = QPushButton("Beregn")
    calc_btn.setStyleSheet(calc_button_style)
    layout.addWidget(calc_btn)

    ph_output = PlainField("pH", True)
    layout.addWidget(ph_output)

    poh_output = PlainField("pOH", True)
    layout.addWidget(poh_output)
    layout.addStretch()

    def calc():
        if clear_if_empty(body):
            return
        acid, base = pKs_input.text(), pKb_input.text()
        if bool(acid) == bool(base):
            ph_output.setText("Udfyld enten syre eller base")
            poh_output.setText("")
            return
        result = interpreter.EV().ev(f"{'PHBeregning' if acid else 'POHBeregning'}({acid or base},{konc_input.text()})").get(0, "")
        if result.startswith("Error"):
            ph_output.setText(result)
            poh_output.setText("")
            return
        decimals = len(result.split(".")[1]) if "." in result else 0
        other = f"{14 - float(result):.{decimals}f}"
        ph, poh = (result, other) if acid else (other, result)
        ph_output.setText(f"pH = {ph}")
        poh_output.setText(f"pOH = {poh}")

    calc_btn.clicked.connect(calc)
    pKs_input.returnPressed.connect(calc)
    pKb_input.returnPressed.connect(calc)
    konc_input.returnPressed.connect(calc)
    
    return body

def afstemning_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    reaktion_input = MathInput("Reaktant->Produkt")
    layout.addWidget(reaktion_input)

    solution_input = PlainField("Opløsning (syre/base)")
    layout.addWidget(solution_input)

    calc_btn = QPushButton("Beregn")
    calc_btn.setStyleSheet(calc_button_style)
    layout.addWidget(calc_btn)

    output = MathOutput("Afstemt reaktion")
    layout.addWidget(output)
    layout.addStretch()

    def calc():
        if clear_if_empty(body):
            return
        arg = f"{reaktion_input.text()},{solution_input.text()}" if solution_input.text() else reaktion_input.text()
        result = interpreter.EV().ev(f"Afstem({arg})")
        output.setText(result.get(0, ""))

    calc_btn.clicked.connect(calc)
    reaktion_input.returnPressed.connect(calc)
    solution_input.returnPressed.connect(calc)
    
    return body

def analyse_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    input = MathInput("Molekyle")
    layout.addWidget(input)

    calc_btn = QPushButton("Beregn")
    calc_btn.setStyleSheet(calc_button_style)
    layout.addWidget(calc_btn)

    molekyle = MathOutput("Molekyle")
    layout.addWidget(molekyle)

    empirisk = MathOutput("Empirisk formel")
    layout.addWidget(empirisk)

    molarmasse = MathOutput("Molarmasse")
    layout.addWidget(molarmasse)

    dbe = PlainField("DBE", True)
    layout.addWidget(dbe)

    antal = PlainField("Antal atomer", True)
    layout.addWidget(antal)

    masseprocent = TextOutput("Masseprocent:")
    layout.addWidget(masseprocent, stretch=1)
    layout.addStretch()

    outputs = [molekyle, empirisk, molarmasse, dbe, antal]

    def calc():
        if clear_if_empty(body):
            return
        result = interpreter.EV().ev(f"Analyse({input.text()})").get(0,"")
        lines = result.splitlines()
        if result.startswith("Error"):
            for box in outputs:
                box.setText("")
            masseprocent.setText(result)
            return
        for box, line in zip(outputs, lines):
            box.setText(line.strip())
        masseprocent.setText("Masseprocent:\n" + "\n".join(lines[6:]))

    calc_btn.clicked.connect(calc)
    input.returnPressed.connect(calc)
    
    return body

def bjerrum_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    input = PlainField("pKs-værdier")
    layout.addWidget(input)

    calc_btn = QPushButton("Beregn")
    calc_btn.setStyleSheet(calc_button_style)
    layout.addWidget(calc_btn)

    plot_area = QWidget()
    plot_area.setMinimumHeight(300)
    plot_layout = QVBoxLayout(plot_area)
    plot_layout.setContentsMargins(0,0,0,0)
    layout.addWidget(plot_area, stretch=1)

    def calc():
        while plot_layout.count():
            plot_layout.takeAt(0).widget().deleteLater()
        if not input.text():
            return
        result = interpreter.EV().ev(f"BjerrumDiagram({input.text()})").get(0,"")
        if isinstance(result, Figure):
            figure_canvas = FigureCanvasQTAgg(result)
            figure_canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
            plot_layout.addWidget(figure_canvas)
        else:
            error = QLabel(str(result))
            error.setWordWrap(True)
            error.setStyleSheet(f"color: {BUTTON}")
            plot_layout.addWidget(error, alignment=Qt.AlignTop)

    def export():
        result = interpreter.EV().ev(f"BjerrumDiagram({input.text()},export)").get(0, "")
        if isinstance(result, chem.BjerrumExport):
            chem.bjerrum(result.pks)
        elif result:
            calc()

    calc_btn.clicked.connect(calc)
    input.returnPressed.connect(calc)

    body.export = export
    
    return body

def udbytte_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    praktisk_input = MathInput("Praktisk[Enhed]")
    layout.addWidget(praktisk_input)

    teori_input = MathInput("Teoretisk[Enhed]")
    layout.addWidget(teori_input)

    calc_btn = QPushButton("Beregn")
    calc_btn.setStyleSheet(calc_button_style)
    layout.addWidget(calc_btn)

    output = PlainField("Resultat", True)
    layout.addWidget(output)
    layout.addStretch()

    def calc():
        if clear_if_empty(body):
            return
        result = interpreter.EV().ev(f"UdbytteProcent({praktisk_input.text()},{teori_input.text()})").get(0, "")
        output.setText(result)

    calc_btn.clicked.connect(calc)
    praktisk_input.returnPressed.connect(calc)
    teori_input.returnPressed.connect(calc)
    
    return body

def volumen_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    specifik_input = MathInput("Specifik[Enhed]")
    layout.addWidget(specifik_input)

    samlet_input = MathInput("Samlet[Enhed]")
    layout.addWidget(samlet_input)

    calc_btn = QPushButton("Beregn")
    calc_btn.setStyleSheet(calc_button_style)
    layout.addWidget(calc_btn)

    output = PlainField("Resultat", True)
    layout.addWidget(output)
    layout.addStretch()

    def calc():
        if clear_if_empty(body):
            return
        result = interpreter.EV().ev(f"VolumenProcent({specifik_input.text()},{samlet_input.text()})").get(0, "")
        output.setText(result)

    calc_btn.clicked.connect(calc)
    specifik_input.returnPressed.connect(calc)
    samlet_input.returnPressed.connect(calc)
    
    return body

def masse_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    specifik_input = MathInput("Specifik[Enhed]")
    layout.addWidget(specifik_input)

    samlet_input = MathInput("Samlet[Enhed]")
    layout.addWidget(samlet_input)

    calc_btn = QPushButton("Beregn")
    calc_btn.setStyleSheet(calc_button_style)
    layout.addWidget(calc_btn)

    output = PlainField("Resultat", True)
    layout.addWidget(output)
    layout.addStretch()

    def calc():
        if clear_if_empty(body):
            return
        result = interpreter.EV().ev(f"MasseProcent({specifik_input.text()},{samlet_input.text()})").get(0, "")
        output.setText(result)

    calc_btn.clicked.connect(calc)
    specifik_input.returnPressed.connect(calc)
    samlet_input.returnPressed.connect(calc)
    
    return body

def mængde_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    masse_input = MathInput("Masse[Enhed]")
    layout.addWidget(masse_input)

    volumen_input = MathInput("Volumen[Enhed]")
    layout.addWidget(volumen_input)

    stofmængde_input = MathInput("Stofmængde[Enhed]")
    layout.addWidget(stofmængde_input)

    koncentration_input = MathInput("Koncentration[Enhed]")
    layout.addWidget(koncentration_input)

    molarmasse_input = MathInput("Molarmasse[Enhed]")
    layout.addWidget(molarmasse_input)

    densitet_input = MathInput("Densitet[Enhed]")
    layout.addWidget(densitet_input)

    calc_btn = QPushButton("Beregn")
    calc_btn.setStyleSheet(calc_button_style)
    layout.addWidget(calc_btn)

    output = TextOutput("Resultat")
    output.ensurePolished()
    output.setFixedHeight(output.fontMetrics().lineSpacing() * 6+16)
    layout.addWidget(output)
    layout.addStretch()

    def calc():
        if clear_if_empty(body):
            return
        fields = [
            ("m", masse_input),
            ("V", volumen_input),
            ("n", stofmængde_input),
            ("c", koncentration_input),
            ("M", molarmasse_input),
            ("p", densitet_input),
        ]
        args = ",".join(f"{key}={field.text()}" for key, field in fields if field.text())
        result = interpreter.EV().ev(f"MængdeBeregning({args})").get(0, "")

        output.setText(result)

    calc_btn.clicked.connect(calc)
    masse_input.returnPressed.connect(calc)
    volumen_input.returnPressed.connect(calc)
    stofmængde_input.returnPressed.connect(calc)
    koncentration_input.returnPressed.connect(calc)
    molarmasse_input.returnPressed.connect(calc)
    densitet_input.returnPressed.connect(calc)
    
    return body

def dna_peptid_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    DNA_input = PlainField("DNA-streng")
    layout.addWidget(DNA_input)

    calc_btn = QPushButton("Beregn")
    calc_btn.setStyleSheet(calc_button_style)
    layout.addWidget(calc_btn)

    output = PlainField("Peptidkæde", True)
    layout.addWidget(output)
    layout.addStretch()

    def calc():
        if clear_if_empty(body):
            return
        result = interpreter.EV().ev(f"DNATilPeptid({DNA_input.text()})").get(0, "")
        output.setText(result)

    calc_btn.clicked.connect(calc)
    DNA_input.returnPressed.connect(calc)
    
    return body

def rna_peptid_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    RNA_input = PlainField("RNA-streng")
    layout.addWidget(RNA_input)

    calc_btn = QPushButton("Beregn")
    calc_btn.setStyleSheet(calc_button_style)
    layout.addWidget(calc_btn)

    output = PlainField("Peptidkæde", True)
    layout.addWidget(output)
    layout.addStretch()

    def calc():
        if clear_if_empty(body):
            return
        result = interpreter.EV().ev(f"RNATilPeptid({RNA_input.text()})").get(0, "")
        output.setText(result)

    calc_btn.clicked.connect(calc)
    RNA_input.returnPressed.connect(calc)
    
    return body

def puffer_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    syre_konc_input = MathInput("Koncentration af syre")
    layout.addWidget(syre_konc_input)

    base_konc_input = MathInput("Koncentration af base")
    layout.addWidget(base_konc_input)

    pks_input = PlainField("pKs")
    layout.addWidget(pks_input)

    calc_btn = QPushButton("Beregn")
    calc_btn.setStyleSheet(calc_button_style)
    layout.addWidget(calc_btn)

    output = PlainField("pH", True)
    layout.addWidget(output)
    layout.addStretch()

    def calc():
        if clear_if_empty(body):
            return
        result = interpreter.EV().ev(f"Puffer({syre_konc_input.text()},{base_konc_input.text()},{pks_input.text()})").get(0, "")
        output.setText(result)

    calc_btn.clicked.connect(calc)
    syre_konc_input.returnPressed.connect(calc)
    base_konc_input.returnPressed.connect(calc)
    pks_input.returnPressed.connect(calc)

    return body

def ph_konc_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    ph_input = PlainField("pH")
    layout.addWidget(ph_input)

    calc_btn = QPushButton("Beregn")
    calc_btn.setStyleSheet(calc_button_style)
    layout.addWidget(calc_btn)

    h3o_output = MathOutput("Oxoniumkoncentration")
    layout.addWidget(h3o_output)

    oh_output = MathOutput("Hydroxidkoncentration")
    layout.addWidget(oh_output) 
    layout.addStretch()

    def calc():
        if clear_if_empty(body):
            return
        result = interpreter.EV().ev(f"pHTilKoncentration({ph_input.text()})").get(0, "")
        if result.startswith("Error"):
            h3o_output.setText(result)
            oh_output.setText("")
            return
        h3o, oh = result.replace(":", " =").splitlines()
        h3o_output.setText(h3o)
        oh_output.setText(oh)

    calc_btn.clicked.connect(calc)
    ph_input.returnPressed.connect(calc)

    return body

def mut_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    rask_input = PlainField("Rask kæde")
    layout.addWidget(rask_input)

    mut_input = PlainField("Muteret kæde")
    layout.addWidget(mut_input)

    calc_btn = QPushButton("Beregn")
    calc_btn.setStyleSheet(calc_button_style)
    layout.addWidget(calc_btn)

    output = TextOutput("Mutationstype")
    output.ensurePolished()
    output.setFixedHeight(output.fontMetrics().lineSpacing() * 3 + 16)
    layout.addWidget(output)
    layout.addStretch()

    def calc():
        if clear_if_empty(body):
            return
        result = interpreter.EV().ev(f"MutationsAnalyse({rask_input.text()}, {mut_input.text()})").get(0, "")
        output.setText(result)

    calc_btn.clicked.connect(calc)
    rask_input.returnPressed.connect(calc)
    mut_input.returnPressed.connect(calc)

    return body

STAMTRÆ_MIME = "application/x-carbon-stamtrae"
STAMTRÆ_SIZE = 36
STAMTRÆ_ROW = 90
STAMTRÆ_ROWS = 5
STAMTRÆ_WIDTH = 700
STAMTRÆ_GAP = 75
STAMTRÆ_BLOCK_GAP = 110
ROMAN = ["I", "II", "III", "IV", "V"]
STAMTRÆ_FACTS = [
    ("Syg far med syg søn", "sickFatherWithSickSon"),
    ("Syg far med rask datter", "sickFatherWithHealthDaugter"),
    ("Syg søn med rask mor", "sickSonWithHealthMother"),
    ("Syg datter med rask far", "sickDaughterWithHealthyFather"),
    ("Raske forældre med sygt barn", "sickHealthyParentsWithSickChild"),
    ("Syg mor med rask barn", "sickMotherWithHealthyChild"),
    ("Syg far med sygt barn", "sickFatherWithSickChild"),
    ("Syg far med rask søn", "sickFatherWithHealthySon"),
]


def stamtræ_shape(kind, size):
    rect = QRectF(-size / 2, -size / 2, size, size)
    path = QPainterPath()
    if kind == "M":
        path.addRect(rect)
    else:
        path.addEllipse(rect)
    return path


def paint_person(painter, kind, state, size, outline):
    path = stamtræ_shape(kind, size)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.fillPath(path, QColor(BG))
    if state == 2:
        painter.fillPath(path, QColor(BUTTON))
    elif state == 1:
        half = QPainterPath()
        half.addRect(QRectF(-size / 2, -size / 2, size / 2, size))
        painter.fillPath(path.intersected(half), QColor(BUTTON))
    painter.setPen(outline)
    painter.setBrush(Qt.NoBrush)
    painter.drawPath(path)


class PersonItem(QGraphicsItem):
    def __init__(self, kind, changed):
        super().__init__()
        self.kind = kind
        self.state = 0
        self.name = ""
        self.couples = []
        self.child_of = None
        self.changed = changed
        self.pressed_at = None
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setZValue(1)
        self.setCursor(Qt.OpenHandCursor)

    def gen(self):
        return round((self.y() - STAMTRÆ_ROW / 2) / STAMTRÆ_ROW) + 1

    def boundingRect(self):
        return QRectF(-STAMTRÆ_SIZE, -STAMTRÆ_SIZE / 2 - 2, STAMTRÆ_SIZE * 2, STAMTRÆ_SIZE + 22)

    def shape(self):
        return stamtræ_shape(self.kind, STAMTRÆ_SIZE + 4)

    def paint(self, painter, option, widget=None):
        selected = self.isSelected()
        paint_person(painter, self.kind, self.state, STAMTRÆ_SIZE, QPen(QColor(HOVER if selected else BUTTON), 3 if selected else 2))
        painter.setPen(QColor(BUTTON))
        painter.drawText(QRectF(-STAMTRÆ_SIZE, STAMTRÆ_SIZE / 2 + 2, STAMTRÆ_SIZE * 2, 16), Qt.AlignCenter, self.name)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange:
            row = min(max(round((value.y() - STAMTRÆ_ROW / 2) / STAMTRÆ_ROW), 0), STAMTRÆ_ROWS - 1)
            return QPointF(min(max(value.x(), 60), STAMTRÆ_WIDTH - 30), STAMTRÆ_ROW / 2 + row * STAMTRÆ_ROW)
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            for couple in self.couples:
                couple.update_path()
            if self.child_of:
                self.child_of.update_path()
        return super().itemChange(change, value)

    def mousePressEvent(self, event):
        self.pressed_at = self.pos()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if event.button() == Qt.LeftButton and self.pos() == self.pressed_at:
            self.state = (self.state + 1) % 3
            self.update()
        self.changed()


def stamtræ_ancestors(person, depth=0):
    found = {person: depth}
    if person.child_of and depth < 3:
        for parent in (person.child_of.father, person.child_of.mother):
            for ancestor, d in stamtræ_ancestors(parent, depth + 1).items():
                found[ancestor] = min(d, found.get(ancestor, d))
    return found


def stamtræ_related(a, b):
    return bool(stamtræ_ancestors(a).keys() & stamtræ_ancestors(b).keys())


class CoupleItem(QGraphicsPathItem):
    def __init__(self, father, mother):
        super().__init__()
        self.father = father
        self.mother = mother
        self.children = []
        father.couples.append(self)
        mother.couples.append(self)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.update_path()

    def update_path(self):
        line = QLineF(self.father.pos(), self.mother.pos())
        normal = line.normalVector().unitVector()
        path = QPainterPath()
        for offset in ((3, -3) if line.length() and stamtræ_related(self.father, self.mother) else (0,)):
            side = line.translated(QPointF(normal.dx(), normal.dy()) * offset)
            path.moveTo(side.p1())
            path.lineTo(side.p2())
        middle = (self.father.pos() + self.mother.pos()) / 2
        for child in self.children:
            top = child.y() - STAMTRÆ_SIZE / 2
            path.moveTo(middle)
            path.lineTo(middle.x(), top - 14)
            path.lineTo(child.x(), top - 14)
            path.lineTo(child.x(), top)
        self.setPath(path)

    def shape(self):
        stroker = QPainterPathStroker()
        stroker.setWidth(10)
        return stroker.createStroke(self.path())

    def paint(self, painter, option, widget=None):
        selected = self.isSelected()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(HOVER if selected else BUTTON), 3 if selected else 2))
        painter.drawPath(self.path())


def stamtræ_connect(scene, a, b):
    if isinstance(a, CoupleItem):
        a, b = b, a
    if isinstance(a, PersonItem) and isinstance(b, PersonItem) and a.kind != b.kind:
        father, mother = (a, b) if a.kind == "M" else (b, a)
        couple = next((c for c in father.couples if c.mother is mother), None)
        if couple:
            stamtræ_remove_couple(couple)
        else:
            scene.addItem(CoupleItem(father, mother))
    elif isinstance(a, PersonItem) and isinstance(b, CoupleItem) and a not in (b.father, b.mother):
        old = a.child_of
        if old:
            old.children.remove(a)
            old.update_path()
            a.child_of = None
        if old is not b:
            a.child_of = b
            b.children.append(a)
            b.update_path()


def stamtræ_remove_couple(couple):
    for child in couple.children:
        child.child_of = None
    couple.father.couples.remove(couple)
    couple.mother.couples.remove(couple)
    couple.scene().removeItem(couple)


def stamtræ_delete(scene, items):
    for item in items:
        if item.scene() is None:
            continue
        if isinstance(item, CoupleItem):
            stamtræ_remove_couple(item)
        elif isinstance(item, PersonItem):
            for couple in list(item.couples):
                stamtræ_remove_couple(couple)
            if item.child_of:
                item.child_of.children.remove(item)
                item.child_of.update_path()
            scene.removeItem(item)


def stamtræ_update(scene):
    persons = [item for item in scene.items() if isinstance(item, PersonItem)]
    rows = {}
    for person in persons:
        rows.setdefault(person.gen(), []).append(person)
    for gen, row in rows.items():
        for n, person in enumerate(sorted(row, key=lambda p: p.x()), 1):
            person.name = f"{ROMAN[gen - 1]}-{n}"
            person.update()
    træ.nodes.clear()
    træ.connections.clear()
    for couple in {couple for person in persons for couple in person.couples}:
        couple.update_path()
        træ.add_connection("partner", couple.father.name, couple.mother.name)
        for child in couple.children:
            træ.add_connection("child", couple.father.name, child.name)
            træ.add_connection("child", couple.mother.name, child.name)
    for person in persons:
        træ.add_node(person.name, person.x(), person.y(), person.gen(), person.kind)
        node = træ.nodes[person.name]
        node.carrier = person.state == 1
        node.sick = person.state == 2
        if person.child_of:
            node.father = person.child_of.father.name
            node.mother = person.child_of.mother.name
    træ.M_amount = sum(person.kind == "M" for person in persons)
    træ.F_amount = len(persons) - træ.M_amount


def stamtræ_arrange(scene):
    rows = {}
    for person in (item for item in scene.items() if isinstance(item, PersonItem)):
        rows.setdefault(person.gen(), []).append(person)
    for gen in sorted(rows):
        units, seen = [], set()
        for person in sorted(rows[gen], key=lambda p: p.x()):
            unit, todo = [], [person]
            while todo:
                current = todo.pop()
                if current in seen:
                    continue
                seen.add(current)
                unit.append(current)
                partners = (c.mother if c.father is current else c.father for c in current.couples)
                todo += [p for p in partners if p.gen() == gen]
            if unit:
                units.append(sorted(unit, key=lambda p: p.x()))

        blocks = {}
        for unit in units:
            parents = [p.child_of for p in unit if p.child_of]
            blocks.setdefault(parents[0] if len(parents) == 1 else unit[0], []).append(unit)

        def center(block):
            parents = [p.child_of for unit in block for p in unit if p.child_of]
            if parents:
                return sum((c.father.x() + c.mother.x()) / 2 for c in parents) / len(parents)
            people = [p for unit in block for p in unit]
            return sum(p.x() for p in people) / len(people)

        placed, cursor = [], float("-inf")
        for block in sorted(blocks.values(), key=center):
            people = [p for unit in sorted(block, key=lambda u: u[0].x()) for p in unit]
            width = (len(people) - 1) * STAMTRÆ_GAP
            left = max(center(block) - width / 2, cursor)
            placed += [(p, left + i * STAMTRÆ_GAP) for i, p in enumerate(people)]
            cursor = left + width + STAMTRÆ_BLOCK_GAP

        low, high = min(x for _, x in placed), max(x for _, x in placed)
        start, end = 60, STAMTRÆ_WIDTH - 30
        if high - low > end - start:
            scale = (end - start) / (high - low)
            placed = [(p, start + (x - low) * scale) for p, x in placed]
        elif low < start or high > end:
            shift = start - low if low < start else end - high
            placed = [(p, x + shift) for p, x in placed]
        for person, x in placed:
            person.setPos(QPointF(x, person.y()))
    persons = [item for item in scene.items() if isinstance(item, PersonItem)]
    if persons:
        low, high = min(p.x() for p in persons), max(p.x() for p in persons)
        if high - low <= STAMTRÆ_WIDTH - 90:
            shift = (60 + STAMTRÆ_WIDTH - 30) / 2 - (low + high) / 2
            for person in persons:
                person.setPos(QPointF(person.x() + shift, person.y()))
    stamtræ_update(scene)


class StamtræSource(QPushButton):
    def __init__(self, kind, text):
        super().__init__(text)
        self.kind = kind
        self.start = None

    def mousePressEvent(self, event):
        self.start = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.start is None or (event.position().toPoint() - self.start).manhattanLength() < QApplication.startDragDistance():
            return super().mouseMoveEvent(event)
        self.start = None
        self.setDown(False)
        mime = QMimeData()
        mime.setData(STAMTRÆ_MIME, self.kind.encode())
        pixmap = QPixmap(STAMTRÆ_SIZE + 4, STAMTRÆ_SIZE + 4)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.translate(pixmap.width() / 2, pixmap.height() / 2)
        paint_person(painter, self.kind, 0, STAMTRÆ_SIZE, QPen(QColor(BUTTON), 2))
        painter.end()
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.setPixmap(pixmap)
        drag.setHotSpot(QPoint(pixmap.width() // 2, pixmap.height() // 2))
        drag.exec(Qt.CopyAction)


class StamtræView(QGraphicsView):
    def __init__(self, scene, changed):
        super().__init__(scene)
        self.changed = changed
        self.mode = "flyt"
        self.start = None
        self.temp = None
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.setRenderHint(QPainter.Antialiasing)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setStyleSheet(f"background: {BG}; border: none; border-radius: 6px;")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)

    def item_at(self, pos):
        return next((item for item in self.items(pos) if isinstance(item, (PersonItem, CoupleItem))), None)

    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat(STAMTRÆ_MIME):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if event.mimeData().hasFormat(STAMTRÆ_MIME):
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event):
        if not event.mimeData().hasFormat(STAMTRÆ_MIME):
            return super().dropEvent(event)
        person = PersonItem(bytes(event.mimeData().data(STAMTRÆ_MIME)).decode(), self.changed)
        self.scene().addItem(person)
        person.setPos(self.mapToScene(event.position().toPoint()))
        event.acceptProposedAction()
        self.changed()

    def mousePressEvent(self, event):
        pos = event.position().toPoint()
        self.start = self.item_at(pos) if self.mode == "forbind" and event.button() == Qt.LeftButton else None
        if not self.start:
            return super().mousePressEvent(event)
        point = self.mapToScene(pos)
        self.temp = self.scene().addLine(QLineF(point, point), QPen(QColor(HOVER), 2, Qt.DashLine))

    def mouseMoveEvent(self, event):
        if not self.temp:
            return super().mouseMoveEvent(event)
        line = self.temp.line()
        line.setP2(self.mapToScene(event.position().toPoint()))
        self.temp.setLine(line)

    def mouseReleaseEvent(self, event):
        if not self.temp:
            return super().mouseReleaseEvent(event)
        self.scene().removeItem(self.temp)
        self.temp = None
        stamtræ_connect(self.scene(), self.start, self.item_at(event.position().toPoint()))
        self.start = None
        self.changed()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            stamtræ_delete(self.scene(), self.scene().selectedItems())
            self.changed()
        else:
            super().keyPressEvent(event)


def stamtræ_panel():
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6,6,6,6)
    layout.setSpacing(6)

    scene = QGraphicsScene(0, 0, STAMTRÆ_WIDTH, STAMTRÆ_ROWS * STAMTRÆ_ROW)
    for i, numeral in enumerate(ROMAN[:STAMTRÆ_ROWS]):
        label = scene.addSimpleText(numeral)
        label.setBrush(QColor(SHORTCUT))
        label.setPos(14, STAMTRÆ_ROW / 2 + i * STAMTRÆ_ROW - 8)
    def changed():
        stamtræ_update(scene)
        show_results()
        record()

    view = StamtræView(scene, changed)
    view.setMinimumHeight(320)

    tip_style = calc_button_style + f"QToolTip {{ background-color: {BUTTON}; color: {TEXT}; border: 1px solid {HEADER}; }}"
    toolbar = QHBoxLayout()
    undo_btn, redo_btn = QToolButton(), QToolButton()
    for btn, mirror, tip, step in ((undo_btn, False, shortcut_tip("Fortryd", "Ctrl+Z"), -1), (redo_btn, True, shortcut_tip("Gentag", "Ctrl+Y"), 1)):
        btn.setIcon(nav_icon(mirror))
        btn.setIconSize(QSize(14, 14))
        btn.setToolTip(tip)
        btn.setFocusPolicy(Qt.NoFocus)
        btn.setEnabled(False)
        btn.setStyleSheet(f"""
            QToolButton {{ background: {SCROLL}; border: none; border-radius: 8px; padding: 5px; }}
            QToolButton:hover {{ background: {BG}; }}
            QToolTip {{ background-color: {BUTTON}; color: {TEXT}; border: 1px solid {HEADER}; }}
        """)
        btn.clicked.connect(lambda _=False, step=step: go(step))
        toolbar.addWidget(btn)
    for kind, text in (("M", "□  Mand"), ("F", "○  Kvinde")):
        source = StamtræSource(kind, text)
        source.setStyleSheet(tip_style)
        source.setToolTip("Træk ind i stamtræet")
        toolbar.addWidget(source)

    mode = SegmentedControl([
        ("Flyt", "flyt", "Flyt personer, og klik på en person for at skifte mellem rask, bærer og syg"),
        ("Forbind", "forbind", "Træk fra en mand til en kvinde for at lave et par, og fra parrets streg til et barn"),
    ])
    mode.changed.connect(lambda value: setattr(view, "mode", value))
    mode.setStyleSheet(f"SegmentedControl {{ background-color: {SCROLL}; border-radius: 12px; }}")
    mode.highlight.setStyleSheet(f"background-color: {SIDEBAR}; border-radius: 10px;")
    toolbar.addWidget(mode)

    arrange_btn = QPushButton("Orden")
    arrange_btn.setStyleSheet(tip_style)
    arrange_btn.setToolTip("Stil stamtræet pænt op")
    arrange_btn.clicked.connect(lambda: (stamtræ_arrange(scene), show_results(), record()))
    toolbar.addWidget(arrange_btn)

    clear_btn = QPushButton("Ryd")
    clear_btn.setStyleSheet(calc_button_style)
    toolbar.addWidget(clear_btn)

    def clear():
        for item in scene.items():
            if isinstance(item, (PersonItem, CoupleItem)):
                scene.removeItem(item)
        changed()

    clear_btn.clicked.connect(clear)

    history = []
    at = 0

    def snapshot():
        persons = [item for item in scene.items(Qt.AscendingOrder) if isinstance(item, PersonItem)]
        couples = [item for item in scene.items(Qt.AscendingOrder) if isinstance(item, CoupleItem)]
        return ([(p.kind, p.state, p.x(), p.y()) for p in persons],
                [(persons.index(c.father), persons.index(c.mother), [persons.index(k) for k in c.children]) for c in couples])

    def record():
        nonlocal at
        state = snapshot()
        if history and history[at] == state:
            return
        del history[at + 1:]
        history.append(state)
        at = len(history) - 1
        undo_btn.setEnabled(at > 0)
        redo_btn.setEnabled(False)

    def go(step):
        nonlocal at
        if not 0 <= at + step < len(history):
            return
        at += step
        for item in scene.items():
            if isinstance(item, (PersonItem, CoupleItem)):
                scene.removeItem(item)
        people, couples = history[at]
        persons = []
        for kind, state, x, y in people:
            person = PersonItem(kind, changed)
            person.state = state
            scene.addItem(person)
            person.setPos(x, y)
            persons.append(person)
        for father, mother, children in couples:
            couple = CoupleItem(persons[father], persons[mother])
            couple.children = [persons[i] for i in children]
            for child in couple.children:
                child.child_of = couple
            couple.update_path()
            scene.addItem(couple)
        stamtræ_update(scene)
        show_results()
        undo_btn.setEnabled(at > 0)
        redo_btn.setEnabled(at < len(history) - 1)

    QShortcut(QKeySequence.Undo, body, lambda: go(-1), Qt.WidgetWithChildrenShortcut)
    QShortcut(QKeySequence.Redo, body, lambda: go(1), Qt.WidgetWithChildrenShortcut)
    layout.addLayout(toolbar)
    layout.addWidget(view, stretch=1)

    legend = QLabel("□ rask    ◧ bærer    ■ syg    ═ i familie    ·    Delete sletter det valgte")
    legend.setStyleSheet(f"color: {HOVER};")
    layout.addWidget(legend)

    results = QHBoxLayout()
    results.setSpacing(16)
    chances = QGridLayout()
    chances.setVerticalSpacing(4)
    bars = {}
    for row, name in enumerate(predict.TYPES):
        label = QLabel(name)
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setTextVisible(False)
        bar.setFixedHeight(8)
        bar.setStyleSheet(f"QProgressBar {{ background: {BG}; border: none; border-radius: 4px; }} QProgressBar::chunk {{ background: {BUTTON}; border-radius: 4px; }}")
        percent = QLabel()
        percent.setFixedWidth(40)
        percent.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        percent.setStyleSheet(f"color: {BUTTON};")
        chances.addWidget(label, row, 0)
        chances.addWidget(bar, row, 1)
        chances.addWidget(percent, row, 2)
        bars[name] = (label, bar, percent)
    message = QLabel()
    message.setWordWrap(True)
    message.setStyleSheet(f"color: {HOVER};")
    chances.addWidget(message, len(predict.TYPES), 0, 1, 3)
    hint = QLabel("Procenten er ikke, hvor meget der er af hver type, men hvor sikker programmet er på, at det er den rigtige. Programmet har altså ikke altid ret.")
    hint.setWordWrap(True)
    hint.setStyleSheet(f"color: {HOVER};")
    chances.addWidget(hint, len(predict.TYPES) + 1, 0, 1, 3)
    chances.setRowStretch(len(predict.TYPES) + 2, 1)
    facts = QLabel()
    facts.setTextFormat(Qt.RichText)
    facts.setStyleSheet(f"color: {HOVER};")
    results.addLayout(chances, 3)
    results.addWidget(facts, 2, Qt.AlignTop)
    layout.addLayout(results)

    def show_results():
        træ.prepare_graph()
        chance, note = {}, ""
        if træ.M_sick_amount + træ.F_sick_amount == 0:
            note = "Markér mindst én syg person for at få et bud på arvegangen."
        else:
            try:
                chance = predict.predict(træ)
            except (OSError, ValueError, KeyError):
                note = "Modellen mangler eller passer ikke. Kør ml/train.py igen."
        best = max(chance, key=chance.get) if chance else None
        for name, (label, bar, percent) in bars.items():
            bar.setValue(round(chance.get(name, 0) * 100))
            percent.setText(f"{chance[name]:.0%}" if chance else "–")
            label.setStyleSheet(f"color: {BUTTON}; font-weight: {'bold' if name == best else 'normal'};")
        message.setText(note)
        message.setVisible(bool(note))
        ratio = lambda r: "∞" if math.isinf(r) else f"{r:.2f}"
        yes = lambda v: "ja" if v else "nej"
        rows = [
            ("Syge (mænd / kvinder)", f"{træ.M_sick_amount} / {træ.F_sick_amount}"),
            ("Bærere (mænd / kvinder)", f"{træ.M_carrier_amount} / {træ.F_carrier_amount}"),
            ("Forhold syge M:K", ratio(træ.MF_sick_ratio)),
            ("Forhold bærere M:K", ratio(træ.MF_carrier_ratio)),
            ("Generationsspring", yes(træ.gen_skip)),
        ] + [(text, yes(getattr(træ, attr))) for text, attr in STAMTRÆ_FACTS]
        facts.setText("<table>" + "".join(f"<tr><td>{a}</td><td style='padding-left: 10px; color: {BUTTON};'><b>{b}</b></td></tr>" for a, b in rows) + "</table>")

    show_results()
    record()
    body.scene = scene
    body.view = view
    return body

PANELS = {
    "unit": Panel("Enhed","Enhedsomregner", unit_panel),
    "pH": Panel("pH og pOH","pH og pOH Beregning", pH_panel),
    "balance": Panel("Afstemning","Reaktionsafstemning",afstemning_panel),
    "analysis": Panel("Analyse","Molekylær Analyse",analyse_panel),
    "bjerrum": Panel("Bjerrumdiagram","Bjerrumdiagram",bjerrum_panel, (450,450)),
    "udbytteprocent": Panel("Udbytteprocent","Udbytteprocent",udbytte_panel),
    "volumenprocent": Panel("Volumenprocent","Volumenprocent",volumen_panel),
    "masseprocent": Panel("Masseprocent", "Masseprocent",masse_panel),
    "mængdeberegning": Panel("Mængdeberegning","Mængdeberegning",mængde_panel),
    "dna_peptid": Panel("DNA Translation","DNA Translation",dna_peptid_panel),
    "rna_peptid": Panel("RNA Translation","RNA Translation",rna_peptid_panel),
    "puffer": Panel("Puffer", "pH i Puffer",puffer_panel),
    "h3o": Panel("H3O+ og OH-", "H3O+ og OH- koncentration fra pH",ph_konc_panel),
    "mutation": Panel("Mutation", "Mutationsanalyse", mut_panel),
    "stamtræ": Panel("Stamtræ", "Stamtræ", stamtræ_panel, (640, 520)),
}

class SegmentedControl(QWidget):
    changed = Signal(str)

    def __init__(self, options, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet(f"SegmentedControl {{ background-color: {SIDEBAR}; border-radius: 12px; }}")

        self.highlight = QWidget(self)
        self.highlight.setStyleSheet(f"background-color: {BG}; border-radius: 10px;")
        self.anim = QPropertyAnimation(self.highlight, b"geometry", self)
        self.anim.setDuration(200)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(2,2,2,2)
        layout.setSpacing(0)
        self.buttons = {}
        for label, value, tooltip in options:
            btn = QPushButton(label)
            btn.setToolTip(tooltip)
            btn.setFocusPolicy(Qt.NoFocus)
            btn.setStyleSheet(f"""
                QPushButton {{ background: transparent; color: {BUTTON}; border: none; font-weight: bold; padding: 3px 12px; }}
                QPushButton:hover {{ color: {HOVER}; }}
                QToolTip {{ background-color: {BUTTON}; color: {TEXT}; border: 1px solid {HEADER}; }}
            """)
            btn.clicked.connect(lambda _=False, v=value: (self.setCurrent(v), self.changed.emit(v)))
            layout.addWidget(btn)
            self.buttons[value] = btn
        self.current = options[0][1]

    def setCurrent(self, value):
        self.current = value
        self.anim.stop()
        self.anim.setStartValue(self.highlight.geometry())
        self.anim.setEndValue(self.buttons[value].geometry())
        self.anim.start()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.anim.stop()
        self.highlight.setGeometry(self.buttons[self.current].geometry())

class Dropdown(QWidget):
    def __init__(self, label, content, parent=None):
        super().__init__(parent)
        self.header = QPushButton(label)
        self.header.setFixedHeight(30)
        self.header.setCheckable(True)
        self.header.setStyleSheet(button_style)
        self.arrow = QLabel()
        self.arrow.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.arrow.setStyleSheet("background: transparent;")
        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(0,0,10,0)
        header_layout.addStretch()
        header_layout.addWidget(self.arrow)

        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet(f"""
            Dropdown {{ background-color: {BG}; border-radius: 8px; }}
            Dropdown QWidget {{ background: transparent; }}
        """)
        self.body = QWidget()
        body_layout = QVBoxLayout(self.body)
        body_layout.setContentsMargins(10,10,10,10)
        body_layout.addWidget(content)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        layout.addWidget(self.header)
        layout.addWidget(self.body)

        self.header.toggled.connect(self.toggle)
        self.toggle(False)

    def toggle(self, open):
        self.body.setVisible(open)
        self.arrow.setPixmap(QIcon(str(ASSETS_DIR / ("Dropdown.svg" if open else "Dropdown_Up.svg"))).pixmap(12,12))
        if self.parentWidget():
            self.layout().activate()
            self.parentWidget().layout().activate()


class RichButton(QPushButton):
    def __init__(self, label):
        super().__init__()
        self.source = label
        self.svg = label.endswith(".svg")
        self.label = QSvgWidget() if self.svg else QLabel(label)
        self.label.setAttribute(Qt.WA_TransparentForMouseEvents)
        layout = QHBoxLayout(self)
        vertical = 0 if self.svg else 4
        layout.setContentsMargins(4, vertical, 4, vertical)
        layout.addWidget(self.label, alignment=Qt.AlignCenter)
        self.set_hover(False)

    def set_hover(self, hover):
        if self.svg:
            self.label.load(str(ASSETS_DIR / (self.source.replace(".svg", "_Hover.svg") if hover else self.source)))
        else:
            self.label.setStyleSheet(f"color: {HOVER if hover else BUTTON}; font-size: 18px; font-family: 'DejaVu Sans'; background: transparent;")

    def sizeHint(self):
        return self.layout().sizeHint()

    def enterEvent(self, event):
        self.set_hover(True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.set_hover(False)
        super().leaveEvent(event)


SUPERSCRIPT = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")

def constant_value(value):
    if 1e-3 <= abs(value) < 1e5:
        return f"{value:.6g}"
    mantissa, exponent = f"{value:.4g}".split("e")
    return f"{mantissa}·10{str(int(exponent)).translate(SUPERSCRIPT)}"

def constant_unit(unit):
    part = lambda text: "·".join(re.sub(r"\^(-?\d+)", lambda m: m[1].translate(SUPERSCRIPT), u) for u in text.split())
    top, _, bottom = unit.partition("/")
    if not bottom:
        return part(top)
    if not top:
        return part(bottom) + "⁻¹"
    return f"{part(top)}/({part(bottom)})" if " " in bottom else f"{part(top)}/{part(bottom)}"

def constant_tip(name, latex):
    if latex not in CONSTANT_LATEX:
        return name
    value, unit = parser.CONSTANTS[CONSTANT_LATEX[latex]]
    return f"{name}: {constant_value(value)} {constant_unit(unit)}".strip()

def symbol_grid(symbols, insert, columns=6):
    grid_widget = QWidget()
    grid = QGridLayout(grid_widget)
    grid.setContentsMargins(0,0,0,0)
    grid.setSpacing(2)
    for i, (label, latex, *tip) in enumerate(symbols):
        btn = RichButton(label) if "<" in label or label.endswith(".svg") else QPushButton(label)
        btn.setFocusPolicy(Qt.NoFocus)
        btn.setStyleSheet(f"""
            QPushButton {{ color: {BUTTON}; font-size: 18px; font-family: 'DejaVu Sans'; border: none; padding: 4px; }}
            QPushButton:hover {{ color: {HOVER}; }}
            QToolTip {{ background-color: {BUTTON}; color: {TEXT}; border: 1px solid {HEADER}; }}
        """)
        if tip:
            btn.setToolTip(tip[0])
        btn.clicked.connect(lambda _=False, l=latex: insert(l))
        grid.addWidget(btn, i // columns, i % columns)
    return grid_widget

class Sidebar(QWidget):
    def __init__(self, buttons, parent=None, side="left"):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet(f"Sidebar {{ background-color: {SIDEBAR}; }}")

        content = QWidget()
        content.setStyleSheet(f"background-color: {SIDEBAR};")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(10,10,10,10)
        content_layout.setSpacing(14)

        for label, item in buttons:
            if isinstance(item, QWidget):
                content_layout.addWidget(Dropdown(label, item))
                continue
            btn = QPushButton(label)
            btn.setFixedHeight(30)
            btn.setStyleSheet(f"{button_style}")
            btn.clicked.connect(item)
            content_layout.addWidget(btn)
        content_layout.addStretch()

        scroll = QScrollArea()
        scroll.setFixedWidth(SIDEBAR_WIDTH)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet(f"""
            * {{ background-color: {SIDEBAR}; border: none; }}
            QScrollBar:vertical {{
                background: {BG};
                width: 14px;
                border-radius: 5px;
                margin: 8px 4px 8px 0px;
            }}
            QScrollBar::handle:vertical {{
                background: {SCROLL};
                border-radius: 5px;
                min-height: 30px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
        """)
        scroll.setWidget(content)

        self.panel = QWidget()
        self.panel.setMaximumWidth(0)
        sidebar_layout = QVBoxLayout(self.panel)
        sidebar_layout.setContentsMargins(0,0,0,0)
        sidebar_layout.addWidget(scroll)

        arrow = QIcon(str(ASSETS_DIR / "Arrow.svg")).pixmap(64,64)
        arrow_hover = QIcon(str(ASSETS_DIR / "Arrow_Hover.svg")).pixmap(64,64)
        flip = QTransform().rotate(180)
        if side == "right":
            arrow, arrow_hover = arrow.transformed(flip), arrow_hover.transformed(flip)
        arrow_icon = QIcon()
        arrow_icon.addPixmap(arrow.transformed(flip), QIcon.Normal, QIcon.Off)
        arrow_icon.addPixmap(arrow_hover.transformed(flip), QIcon.Active, QIcon.Off)
        arrow_icon.addPixmap(arrow, QIcon.Normal, QIcon.On)
        arrow_icon.addPixmap(arrow_hover, QIcon.Active, QIcon.On)

        self.handle = QToolButton()
        self.handle.setIcon(arrow_icon)
        self.handle.setAutoRaise(True)
        self.handle.setIconSize(QSize(20,20))
        self.handle.setCheckable(True)
        self.handle.setChecked(True)
        self.handle.setFixedWidth(24)
        self.handle.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        self.handle.setStyleSheet(f"""
            QToolButton {{
                background-color: {SIDEBAR};
                border: none;
            }}
        """)
        self.handle.toggled.connect(self.toggle_sidebar)

        self.anim = QPropertyAnimation(self.panel, b"maximumWidth", self)
        self.anim.setDuration(250)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.valueChanged.connect(self.relayout)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        if side == "right":
            layout.addWidget(self.handle)
            layout.addWidget(self.panel)
        else:
            layout.addWidget(self.panel)
            layout.addWidget(self.handle)
        for widget in self.findChildren(QWidget):
            if not isinstance(widget, QLineEdit):
                widget.setFocusPolicy(Qt.NoFocus)


    def relayout(self):
        self.layout().activate()
        self.parentWidget().layout().activate()

    def toggle_sidebar(self, collapsed):
        self.anim.stop()
        self.anim.setStartValue(self.panel.maximumWidth())
        self.anim.setEndValue(0 if collapsed else SIDEBAR_WIDTH)
        self.anim.start()

REGRESSION_MODELS = {"Lineær": "LinReg", "Proportional": "PropReg", "Eksponentiel": "ExpReg", "Kvadratisk": "KvadReg", "Logistisk": "LogistReg", "Harmonisk": "HarmReg"}

CONTEXT_SECTIONS = {
    "number": ["tal"],
    "expression": ["udtryk", "tal"],
    "assignment": ["ligning", "tal"],
    "equation": ["ligning"],
    "function": ["funktion"],
    "plot": ["plot"],
    "solve": ["løs"],
    "regression": ["regression"],
    "balance": ["afstem"],
    "bjerrum": ["bjerrum"],
}

def split_call(latex):
    m = re.fullmatch(r"\s*([^\W\d]\w*)\\left\((.*)\\right\)\s*", latex, re.S)
    if not m:
        return "", []
    args, depth, start = [], 0, 0
    for token in re.finditer(r"\\left|\\right|[(){},]", m[2]):
        depth += {r"\left": 1, r"\right": -1, "(": 1, ")": -1, "{": 1, "}": -1}.get(token[0], 0)
        if token[0] == "," and depth == 0:
            args.append(m[2][start:token.start()])
            start = token.end()
    args.append(m[2][start:])
    return m[1], [re.sub(r"^(\\[:,;! ]|\s)+", "", a).strip() for a in args]

def join_call(name, args):
    return rf"{name}\left({r',\:'.join(args)}\right)"

class ContextPanel(QWidget):
    inserted = Signal(str)
    replaced = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.latex = ""
        self.target = ""
        self.letters = []
        self.name = ""
        self.args = []
        self.hint = QLabel()
        self.hint.setWordWrap(True)

        add, edit = self.inserted, self.replaced
        self.plot = self.button("Plot", add, lambda: self.plot_line(self.latex))
        self.plot_both = self.button("Plot begge sider", add, lambda: join_call("Plot", self.latex.split("=", 1)))
        self.function_plot = self.button("Plot", add, lambda: self.plot_line(self.latex.split("=", 1)[0]))
        self.change_variable = self.button("Ændr variabel", edit, self.edit_variable)
        self.change_interval = self.button("Ændr interval", edit, lambda: self.edit_arg("Interval", self.ask_interval()))
        self.change_guess = self.button("Ændr startgæt", edit, lambda: self.edit_arg("StartGæt", self.ask_guess()))

        self.sections = {
            "udtryk": self.section("Udtryk", [
                self.plot,
                self.button("Differentiér", add, lambda: self.differentiate(self.latex)),
                self.button("Integrér", add, lambda: self.integrate(self.latex)),
            ]),
            "ligning": self.section("Ligning", [
                self.button("Løs", add, lambda: join_call("Løs", [self.latex])),
                self.button("Isolér", add, self.isolate),
                self.button("Løs numerisk", add, self.solve_numeric),
                self.button("Løs i interval", add, self.solve_interval),
                self.plot_both,
            ]),
            "tal": self.section("Tal og enheder", [
                self.button("Simplificér", add, lambda: join_call("Simplificer", [self.target])),
                self.button("Afrund", add, self.round_line),
                self.button("Konvertér", add, self.convert),
                self.button("SI", add, lambda: join_call("EnhedKonvertering", [self.target, "SI"])),
            ]),
            "funktion": self.section("Funktion", [
                self.function_plot,
                self.button("Differentiér", add, lambda: self.differentiate(self.latex.split("=", 1)[0])),
                self.button("Integrér", add, lambda: self.integrate(self.latex.split("=", 1)[0])),
            ]),
            "plot": self.section("Plot", [
                self.button("Ændr interval", edit, lambda: self.edit_arg("Interval", self.ask_interval())),
                self.button("Tilføj funktion", edit, self.add_function),
            ]),
            "løs": self.section("Løs", [self.change_variable, self.change_interval, self.change_guess]),
            "regression": self.section("Regression", [self.button("Skift model", edit, self.change_model)]),
            "afstem": self.section("Afstem", [self.button("Opløsning", edit, self.change_solution)]),
            "bjerrum": self.section("Bjerrumdiagram", [self.button("Eksportér", edit, self.export)]),
        }

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.hint)
        for section in self.sections.values():
            layout.addWidget(section)
        self.show_context("", "text")

    def section(self, title, buttons):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel(title))
        for btn in buttons:
            layout.addWidget(btn)
        return widget

    def button(self, text, signal, make):
        btn = QPushButton(text)
        btn.setFixedHeight(30)
        btn.setStyleSheet(button_style)
        def click():
            latex = make()
            if latex:
                signal.emit(latex)
        btn.clicked.connect(click)
        return btn

    def ask_text(self, label):
        text, ok = QInputDialog.getText(self, "Carbon", label)
        return text.strip() if ok and text.strip() else None

    def ask_item(self, label, items):
        if len(items) <= 1:
            return items[0] if items else None
        item, ok = QInputDialog.getItem(self, "Carbon", label, items, 0, False)
        return item if ok else None

    def ask_number(self, label, value):
        number, ok = QInputDialog.getDouble(self, "Carbon", label, value, -1e9, 1e9, 4)
        return f"{number:g}" if ok else None

    def ask_interval(self):
        start = self.ask_number("Fra x =", -10)
        end = self.ask_number("Til x =", 10) if start else None
        return rf"\left({start},{end}\right)" if end else None

    def ask_guess(self):
        guess = self.ask_text("Startgæt, f.eks. 1 eller 1, 2 ved flere variable")
        return rf"\left({guess}\right)" if guess and "," in guess else guess

    def round_line(self):
        decimals, ok = QInputDialog.getInt(self, "Carbon", "Hvor mange decimaler?", 2, 0, 10)
        return join_call("Round", [self.target, str(decimals)]) if ok else None

    def convert(self):
        unit = self.ask_text("Hvilken enhed vil du konvertere til?")
        return join_call("EnhedKonvertering", [self.target, unit]) if unit else None

    def plot_line(self, latex):
        interval = self.ask_interval()
        return join_call("Plot", [latex, f"Interval={interval}"]) if interval else None

    def differentiate(self, latex):
        var = self.ask_item("Differentiér med hensyn til hvilken variabel?", self.letters)
        return rf"\frac{{\differentialD}}{{\differentialD {var}}}\left({latex}\right)" if var else None

    def integrate(self, latex):
        var = self.ask_item("Integrér med hensyn til hvilken variabel?", self.letters)
        return rf"\int\left({latex}\right)\,\differentialD {var}" if var else None

    def isolate(self):
        var = self.ask_item("Hvilken variabel vil du isolere?", self.letters)
        return join_call("Løs", [self.latex, f"Variabel={var}"]) if var else None

    def solve_numeric(self):
        var = self.ask_item("Hvilken variabel vil du løse for?", self.letters)
        guess = self.ask_number("Startgæt", 1) if var else None
        return join_call("NumeriskLøs", [self.latex, f"Variabel={var}", f"StartGæt={guess}"]) if guess else None

    def solve_interval(self):
        interval = self.ask_interval()
        return join_call("Løs", [self.latex, f"Interval={interval}"]) if interval else None

    def edit_arg(self, key, value):
        if not value:
            return None
        args = [a for a in self.args if not re.match(rf"{key}\s*=", a)]
        return join_call(self.name, args + [f"{key}={value}"])

    def edit_variable(self):
        letters = interpreter.line_context(Latex_to_calc(self.args[0]), "formula")[1] or []
        return self.edit_arg("Variabel", self.ask_item("Hvilken variabel vil du løse for?", letters))

    def add_function(self):
        function = self.ask_text("Hvilken funktion vil du tilføje?")
        if not function:
            return None
        functions = [a for a in self.args if "=" not in a]
        options = [a for a in self.args if "=" in a]
        return join_call("Plot", functions + [function] + options)

    def change_model(self):
        model = self.ask_item("Hvilken model?", list(REGRESSION_MODELS))
        return join_call(REGRESSION_MODELS[model], self.args) if model else None

    def change_solution(self):
        solution = self.ask_item("Hvilken opløsning?", ["Ingen", "syre", "base"])
        if not solution:
            return None
        return join_call("Afstem", self.args[:1] + ([] if solution == "Ingen" else [solution]))

    def export(self):
        return None if "export" in self.args else join_call("BjerrumDiagram", self.args + ["export"])

    def show_context(self, latex, mode):
        calc = Latex_to_calc(latex)
        kind, data = interpreter.line_context(calc, mode)
        self.latex = latex
        self.name, self.args = split_call(latex)
        if kind in ("plot", "solve", "regression", "balance", "bjerrum") and self.name != data:
            kind = "other"
        self.target = data if kind == "assignment" else latex
        self.letters = data if kind in ("expression", "equation", "function") else []
        if kind == "assignment":
            self.letters = interpreter.line_context(calc, "formula")[1] or []
        shown = [s for s in CONTEXT_SECTIONS.get(kind, []) if s != "ligning" or self.letters]
        for key, section in self.sections.items():
            section.setVisible(key in shown)
        self.hint.setText("Placér markøren i en matematiklinje" if kind == "none" else "Ingen værktøjer til denne linje")
        self.hint.setVisible(not shown)
        self.plot.setVisible(self.letters == ["x"])
        self.plot_both.setVisible(self.letters == ["x"])
        self.function_plot.setVisible(self.letters == ["x"])
        self.change_variable.setVisible(self.name in ("Løs", "NumeriskLøs"))
        self.change_interval.setVisible(self.name in ("Løs", "SystemLøs"))
        self.change_guess.setVisible(self.name in ("NumeriskLøs", "SystemLøs"))

class PanelPage(QWidget):
    def __init__(self, keys, icon, parent=None):
        super().__init__(parent)
        self.keys = keys
        self.panels = {}
        self.logo = QIcon(str(ASSETS_DIR / icon))

        self.canvas = QWidget()
        self.canvas.setStyleSheet(f"background-color: {BG};")
        self.canvas.installEventFilter(self)

        sidebar = Sidebar([(PANELS[key].label, lambda _=False, k=key: self.show_panel(k)) for key in keys])

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        layout.addWidget(sidebar)
        layout.addWidget(self.canvas, stretch=1)

    def show_panel(self, key):
        panel = self.panels.get(key)
        if panel is None:
            spec = PANELS[key]
            panel = DraggablePanel(spec.title, spec.build(), self.canvas, PANEL_HELP[key])
            panel.resize(spec.size[0], panel.height())
            offset = 20 * len(self.panels)
            panel.move(20 + offset, 20 + offset)
            self.panels[key] = panel
            panel.fit_to_parent()

        panel.show()
        panel.raise_()

    def eventFilter(self, obj, event):
        if obj is self.canvas and event.type() == QEvent.Resize:
            for panel in self.panels.values():
                panel.fit_to_parent()
        if obj is self.canvas and event.type() == QEvent.Paint:
            margin = min(self.canvas.width(), self.canvas.height()) // 4
            painter = QPainter(self.canvas)
            painter.setOpacity(0.05)
            self.logo.paint(painter, self.canvas.rect().adjusted(margin, margin, -margin, -margin))
            painter.end()
        return super().eventFilter(obj, event)

class Tutorial(QWidget):
    def __init__(self, main):
        super().__init__(main)
        self.main = main
        self.index = -1
        self.hole = None
        self.arrow = None
        self.undo = None
        self.start_page = None
        self.setAttribute(Qt.WA_NoMousePropagation)
        self.hide()

        regneark = main.stack.widget(1)
        kemi = main.kemi_page
        button = main.page_buttons.button
        self.steps = [
            (regneark, lambda: [button(1)], "Her regner du i et ark, laver opgaver, afleveringen og eksamener. Alt sammen ved brug af formler, enheder og variabler.", None),
            (regneark, lambda: [main.line_type], "Vælg om linjen er matematik, tekst eller en formel der ikke regnes. Genvej: Ctrl+1, 2 og 3.", None),
            (regneark, lambda: [main.regneark_sidebar], "Indsæt definitioner, udtryk, konstanter, calculus, græske bogstaver og vektorer med et klik.", lambda: self.open_sidebar(main.regneark_sidebar)),
            (regneark, lambda: [main.interpreter_tabs], "Hav flere regneark åbne i faner, og navngiv dem. Ctrl+T åbner en ny.", None),
            (regneark, lambda: [b for b in regneark.findChildren(QToolButton) if b.text() in ("Indsæt", "Fil")], "Indsæt sektioner, billeder og sideskift. Under Fil kan du åbne, gemme og eksportere som PDF.", None),
            (kemi, lambda: [button(3)], "Små beregnere til kemi.", None),
            (kemi, lambda: [kemi.findChild(Sidebar)], "Vælg et værktøj her. Det åbner som et vindue du kan flytte rundt på.", lambda: self.open_sidebar(kemi.findChild(Sidebar))),
            (kemi, lambda: [kemi.panels["pH"].help_btn], "Tryk ? for at se hvordan værktøjet bruges, formlerne og et eksempel du kan prøve.", self.open_ph),
            (None, lambda: [button(4), button(5)], "Flere værktøjer til fysik og biotek, f.eks. DNA-oversættelse.", None),
            (None, lambda: [button(2)], "Tegn molekyler og strukturformler.", None),
            (None, lambda: [button(6)], "Det periodiske system med data om alle grundstoffer.", None),
            (None, lambda: [main.search], "Søg efter et værktøj, f.eks. \"pH\", og tryk Enter.", None),
            (None, lambda: [main.menu_btn], "Alle sider, Indstillinger (bl.a. ordbog og pK<sub>s</sub>-tabeller) og Nyheder.", None),
            (None, lambda: [b for b in main.drawer.findChildren(QPushButton) if b.text() == "Hjælp"], "Her kan du altid se rundvisningen igen.", self.open_drawer),
        ]

        self.bubble = QFrame(self)
        self.bubble.setObjectName("bubble")
        self.bubble.setFixedWidth(300)
        self.bubble.setStyleSheet(f"QFrame#bubble {{ background-color: {SIDEBAR}; border-radius: 8px; }} QLabel {{ color: {BUTTON}; background: transparent; font-family: 'Segoe UI'; font-size: 13px; }}")
        layout = QVBoxLayout(self.bubble)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        self.text = QLabel()
        self.text.setWordWrap(True)
        self.text.setTextFormat(Qt.RichText)
        layout.addWidget(self.text)
        row = QHBoxLayout()
        self.counter = QLabel()
        self.counter.setStyleSheet(f"color: {HOVER}; font-size: 11px;")
        row.addWidget(self.counter)
        row.addStretch()
        self.skip_btn = QPushButton("Spring over")
        self.back_btn = QPushButton("Tilbage")
        self.next_btn = QPushButton()
        for btn, action in ((self.skip_btn, self.finish), (self.back_btn, lambda: self.show_step(self.index - 1)), (self.next_btn, self.advance)):
            btn.setStyleSheet(calc_button_style)
            btn.setFocusPolicy(Qt.NoFocus)
            btn.clicked.connect(action)
            row.addWidget(btn)
        layout.addLayout(row)

    def open_sidebar(self, sidebar):
        collapsed = sidebar.handle.isChecked()
        sidebar.handle.setChecked(False)
        return lambda: sidebar.handle.setChecked(collapsed)

    def open_ph(self):
        page = self.main.kemi_page
        was_open = "pH" in page.panels and not page.panels["pH"].isHidden()
        page.show_panel("pH")
        return None if was_open else page.panels["pH"].hide

    def open_drawer(self):
        if not self.main.drawer_open:
            self.main.toggle_drawer()
        return lambda: self.main.drawer_open and self.main.toggle_drawer()

    def start(self):
        self.start_page = self.main.stack.currentWidget()
        self.setGeometry(self.main.rect())
        self.show()
        self.raise_()
        self.show_step(-1)

    def restore(self):
        if self.undo:
            self.undo()
        self.undo = None

    def show_step(self, index):
        self.restore()
        self.index = index
        self.bubble.hide()
        if index < 0:
            self.text.setText("<b>Velkommen til Carbon.</b><br>Vil du have en hurtig rundvisning?")
        else:
            page, _, text, enter = self.steps[index]
            if page is not None:
                self.main.slide_to(page)
            if enter:
                self.undo = enter()
            self.text.setText(text)
        self.counter.setText(f"{index + 1}/{len(self.steps)}" if index >= 0 else "")
        self.back_btn.setVisible(index > 0)
        self.next_btn.setText("Start rundvisning" if index < 0 else "Færdig" if index == len(self.steps) - 1 else "Næste")
        self.wait()

    def advance(self):
        if self.index == len(self.steps) - 1:
            self.finish()
        else:
            self.show_step(self.index + 1)

    def finish(self):
        self.restore()
        self.hide()
        self.main.slide_to(self.start_page)

    def wait(self):
        if self.isHidden():
            return
        animations = [self.main.slide_anim, self.main.drawer_anim] + [s.anim for s in self.main.findChildren(Sidebar)]
        if any(a.state() == QAbstractAnimation.Running for a in animations):
            QTimer.singleShot(30, self.wait)
            return
        self.place()
        self.bubble.show()

    def place(self):
        self.hole = None
        self.arrow = None
        if self.index >= 0:
            self.hole = QRect()
            for widget in self.steps[self.index][1]():
                self.hole = self.hole.united(QRect(widget.mapTo(self.main, QPoint(0, 0)), widget.size()))
            self.hole = self.hole.adjusted(-6, -6, 6, 6).intersected(self.rect())
        self.bubble.adjustSize()
        size = self.bubble.size()
        area = self.rect().adjusted(10, 10, -10, -10)
        spot = QRect(QPoint(0, 0), size)
        spot.moveCenter(area.center())
        if self.hole:
            h, gap = self.hole, 16
            options = {
                "below": QPoint(h.center().x() - size.width() // 2, h.bottom() + gap),
                "above": QPoint(h.center().x() - size.width() // 2, h.top() - gap - size.height()),
                "right": QPoint(h.right() + gap, h.center().y() - size.height() // 2),
                "left": QPoint(h.left() - gap - size.width(), h.center().y() - size.height() // 2),
            }
            for side, corner in options.items():
                rect = QRect(corner, size)
                if side in ("below", "above"):
                    rect.moveLeft(max(area.left(), min(rect.left(), area.right() - size.width())))
                else:
                    rect.moveTop(max(area.top(), min(rect.top(), area.bottom() - size.height())))
                if not area.contains(rect):
                    continue
                spot, b = rect, QRectF(rect)
                if side in ("below", "above"):
                    x = max(b.left() + 18, min(h.center().x(), b.right() - 18))
                    y = b.top() if side == "below" else b.bottom()
                    d = -10 if side == "below" else 10
                    self.arrow = QPolygonF([QPointF(x - 9, y), QPointF(x, y + d), QPointF(x + 9, y)])
                else:
                    y = max(b.top() + 18, min(h.center().y(), b.bottom() - 18))
                    x = b.left() if side == "right" else b.right()
                    d = -10 if side == "right" else 10
                    self.arrow = QPolygonF([QPointF(x, y - 9), QPointF(x + d, y), QPointF(x, y + 9)])
                break
        self.bubble.move(spot.topLeft())
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        shade = QPainterPath()
        shade.addRect(QRectF(self.rect()))
        if self.hole:
            hole = QPainterPath()
            hole.addRoundedRect(QRectF(self.hole), 8, 8)
            shade = shade.subtracted(hole)
        painter.fillPath(shade, QColor(0, 0, 0, 150))
        if self.hole:
            painter.setPen(QPen(QColor(BUTTON), 2))
            painter.drawRoundedRect(QRectF(self.hole).adjusted(1, 1, -1, -1), 8, 8)
        if self.arrow:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(SIDEBAR))
            painter.drawPolygon(self.arrow)
        painter.end()

    def resizeEvent(self, event):
        if not self.bubble.isHidden():
            self.place()

    def showEvent(self, event):
        self.grabKeyboard()

    def hideEvent(self, event):
        self.releaseKeyboard()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.finish()
        else:
            super().keyPressEvent(event)

class NameDialog(QInputDialog):
    submitted = Signal(str)

    def accept(self):
        name = self.textValue().strip()
        if name and self.labelText() != "Søger…":
            self.setLabelText("Søger…")
            self.submitted.emit(name)

class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        first_run = not _settings.allKeys()

        load_dict_from_settings("pKa_values", pKa_values)
        load_dict_from_settings("pKb_values", pKb_values)

        self.gen = 1
        self.close_confirmed = False

        self.setWindowTitle("Carbon")
        self.setWindowIcon(QIcon(str(ASSETS_DIR / "Carbon_Round.svg")))
        if sys.platform == "darwin":
            self.setWindowFlags(self.windowFlags() | Qt.ExpandedClientAreaHint | Qt.NoTitleBarBackgroundHint)
            self.setAttribute(Qt.WA_ContentsMarginsRespectsSafeArea, False)
        else:
            self.setWindowFlag(Qt.FramelessWindowHint)

        self.setStyleSheet(f"background-color: {BG};")
        self.setMinimumWidth(600)

        self.stack = QStackedWidget()
        self.slide_anim = QParallelAnimationGroup(self)
        self.slide_anim.finished.connect(self.slide_finished)
        self.setCentralWidget(self.stack)

        self.create_header()
        self.create_mainmenu()
        self.create_interpreter_page()
        self.create_molecule_page()
        self.kemi_page = PanelPage([
            "unit",
            "pH",
            "balance",
            "analysis",
            "bjerrum",
            "udbytteprocent",
            "volumenprocent",
            "masseprocent",
            "mængdeberegning",
            "puffer",
            "h3o"],
            "Kemi_Icon.svg")
        self.fysik_page = PanelPage([
            "unit"],
            "Fysik_Icon.svg")
        self.biotek_page = PanelPage([
            "unit",
            "dna_peptid",
            "rna_peptid",
            "mutation",
            "stamtræ"],
            "Biotek_Icon.svg")
        self.stack.addWidget(self.kemi_page)
        self.stack.addWidget(self.fysik_page)
        self.stack.addWidget(self.biotek_page)
        self.create_periodic_page()
        self.create_drawer()
        self.create_search()
        self.create_settings_page()

        self.history = [self.stack.currentWidget()]
        self.history_index = 0
        self.update_nav()

        self.update_page_title(self.stack.currentIndex())

        self.version_label = QLabel(version, self)
        self.version_label.setStyleSheet(f"color: {BUTTON}; font-size: 10px; background: transparent;")
        self.version_label.setAttribute(Qt.WA_TransparentForMouseEvents)

        self.create_changelog()
        self.tutorial = Tutorial(self)
        if first_run:
            _settings.setValue("changelog_seen", version)
            self.tutorial.start()
        elif _settings.value("changelog_seen") != version:
            self.open_changelog(quiet=True)

        point_cursor(self)

    def create_changelog(self):
        self.changelog = QWidget(self)
        self.changelog.setStyleSheet("background-color: rgba(0, 0, 0, 120);")
        self.changelog.setAttribute(Qt.WA_NoMousePropagation)
        self.changelog.hide()
        overlay = QVBoxLayout(self.changelog)

        card = QFrame()
        card.setObjectName("card")
        card.setStyleSheet(f"QFrame#card {{ background-color: {BG}; border-radius: 8px; }}")
        card.setFixedSize(420, 360)
        overlay.addWidget(card, alignment=Qt.AlignCenter)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)

        header = QWidget()
        header.setFixedHeight(28)
        header.setStyleSheet(f"""
            background-color: {HEADER};
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
        """)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(8, 0, 4, 0)
        title = QLabel(f"Nyheder i Carbon {version}")
        title.setStyleSheet(f"color: {BUTTON}; font-weight: bold; border: none;")
        header_layout.addWidget(title)
        header_layout.addStretch()
        close_btn = QPushButton("x")
        close_btn.setFixedSize(20, 20)
        close_btn.setStyleSheet(f"""
            QPushButton {{ background: transparent; border: none; color: {BUTTON}; font-weight: bold; font-size: 14px; }}
            QPushButton:hover {{ color: {HOVER}; }}
        """)
        close_btn.clicked.connect(self.close_changelog)
        QShortcut(QKeySequence(Qt.Key_Escape), self.changelog, self.close_changelog, Qt.WidgetWithChildrenShortcut)
        header_layout.addWidget(close_btn)
        layout.addWidget(header)

        body = QVBoxLayout()
        body.setContentsMargins(6,6,6,6)
        self.changelog_text = TextOutput()
        body.addWidget(self.changelog_text)
        layout.addLayout(body)

        self.network = QNetworkAccessManager(self)

    def open_changelog(self, quiet=False):
        reply = self.network.get(QNetworkRequest(QUrl(CHANGELOG_URL)))
        reply.finished.connect(lambda: self.show_changelog(reply, quiet))

    def show_changelog(self, reply, quiet=False):
        text = bytes(reply.readAll()).decode("utf-8", "replace")
        reply.deleteLater()
        self.changelog_ok = reply.error() == QNetworkReply.NoError and text.lstrip().startswith(("#", "-"))
        if quiet and not self.changelog_ok:
            return
        self.changelog_text.setMarkdown(text if self.changelog_ok else "Kunne ikke hente nyheder")
        self.changelog.setGeometry(self.rect())
        self.changelog.show()
        self.changelog.raise_()
        self.changelog.grabKeyboard()

    def close_changelog(self):
        self.changelog.releaseKeyboard()
        self.changelog.hide()
        if self.changelog_ok:
            _settings.setValue("changelog_seen", version)

    def create_drawer(self):
        self.drawer_max_width = 270
        self.drawer_open = False

        self.drawer = QFrame(self)
        self.drawer.setStyleSheet(f"background-color: {SCROLL};")
        shadow = QGraphicsDropShadowEffect(self.drawer)
        shadow.setBlurRadius(30)
        shadow.setOffset(0, 0)
        shadow.setColor(QColor(0, 0, 0, 170))
        self.drawer.setGraphicsEffect(shadow)
        
        outer = QVBoxLayout(self.drawer)
        outer.setContentsMargins(0,0,0,0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet(f"""
            QScrollArea {{ background: transparent; border: none; }}
            QScrollBar:vertical {{
                background: transparent;
                width: 8px;
            }}
            QScrollBar::handle:vertical {{
                background: {SIDEBAR};
                border-radius: 4px;
                min-height: 30px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
        """)
        outer.addWidget(scroll)

        content = QWidget()
        content.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(content)

        items = [
            ("Hovedmenu", self.open_menu, None),
            ("Regneark", self.open_interpreter, None),
            ("Molekyletegner", self.open_molecule, None),
            ("Kemi", self.open_kemi, self.kemi_page),
            ("Fysik", self.open_fysik, self.fysik_page),
            ("Biotek", self.open_biotek, self.biotek_page),
            ("Periodisk system", self.open_periodic, None),
            ("Indstillinger", self.open_settings, None),
            ("Nyheder", self.open_changelog, None),
            ("Hjælp", lambda: self.tutorial.start(), None),
            ("Afslut", self.close_app, None),
        ]

        self.drawer_items = items

        style = f"""
                QPushButton {{
                    color: white;
                    text-align: left;
                    padding: 8px;
                    border: none;
                    border-radius: 8px;
                    background: transparent;
                }}
                QPushButton:hover {{
                    background-color: {HEADER};
                }}
            """

        arrow = QIcon(str(ASSETS_DIR / "Arrow.svg")).pixmap(64,64)
        arrow_hover = QIcon(str(ASSETS_DIR / "Arrow_Hover.svg")).pixmap(64,64)
        up = QTransform().rotate(-90)
        down = QTransform().rotate(90)
        expand_icon = QIcon()
        expand_icon.addPixmap(arrow.transformed(up), QIcon.Normal, QIcon.Off)
        expand_icon.addPixmap(arrow_hover.transformed(up), QIcon.Active, QIcon.Off)
        expand_icon.addPixmap(arrow.transformed(down), QIcon.Normal, QIcon.On)
        expand_icon.addPixmap(arrow_hover.transformed(down), QIcon.Active, QIcon.On)

        for text, callback, page in items:
            btn = QPushButton(text)
            btn.setStyleSheet(style + "QPushButton { font-weight: bold; }")
            btn.clicked.connect(callback)
            btn.clicked.connect(self.toggle_drawer)
            if page is None:
                layout.addWidget(btn)
                continue

            expand = QToolButton()
            expand.setIcon(expand_icon)
            expand.setIconSize(QSize(14,14))
            expand.setCheckable(True)
            expand.setAutoRaise(True)
            expand.setStyleSheet("QToolButton { background: transparent; border: none; }")

            row = QHBoxLayout()
            row.addWidget(btn)
            row.addWidget(expand)
            layout.addLayout(row)

            panel_list = QWidget()
            panel_layout = QVBoxLayout(panel_list)
            panel_layout.setContentsMargins(20,0,0,0)
            for key in page.keys:
                panel_btn = QPushButton(PANELS[key].label)
                panel_btn.setStyleSheet(style)
                panel_btn.clicked.connect(lambda _=False, p=page, k=key: self.open_panel(p, k))
                panel_btn.clicked.connect(self.toggle_drawer)
                panel_layout.addWidget(panel_btn)
            panel_list.hide()
            expand.toggled.connect(panel_list.setVisible)
            layout.addWidget(panel_list)
        layout.addStretch()

        scroll.setWidget(content)

        self.drawer.hide()
        self.drawer_anim = QPropertyAnimation(self.drawer, b"pos")
        self.drawer_anim.setDuration(250)
        self.drawer_anim.setEasingCurve(QEasingCurve.OutCubic)
        self.drawer_anim.finished.connect(self.drawer_finished)

    def eventFilter(self, obj, event):
        if obj is self.header_container:
            if event.type() == event.Type.MouseButtonPress and event.button() == Qt.LeftButton:
                self.windowHandle().startSystemMove()
                return True
            if event.type() == event.Type.MouseButtonDblClick:
                self.toggle_maximized()
                return True
            if event.type() == event.Type.Resize:
                self.place_page_title()

        if obj is self.search and self.suggest.isVisible():
            if event.type() == event.Type.KeyPress:
                if event.key() in (Qt.Key_Up, Qt.Key_Down):
                    step = 1 if event.key() == Qt.Key_Down else -1
                    self.suggest.setCurrentRow((self.suggest.currentRow() + step) % self.suggest.count())
                    return True
                if event.key() == Qt.Key_Tab:
                    self.run_search()
                    return True
                if event.key() == Qt.Key_Escape:
                    self.suggest.hide()
                    return True
            elif event.type() == event.Type.FocusOut:
                self.suggest.hide()
        return super().eventFilter(obj, event)

    def toggle_drawer(self):
        top = self.toolbar.height()
        w = min(self.drawer_max_width, self.width())
        h = self.height() - top
        x = self.width() - w                      
        self.drawer.setFixedSize(w, h)

        shown = QPoint(x, top)
        hidden = QPoint(x, top - h)

        if not self.drawer_open:
            self.drawer.move(hidden)
            self.drawer.show()
            self.drawer.stackUnder(self.toolbar)
            self.drawer_anim.setStartValue(hidden)
            self.drawer_anim.setEndValue(shown)
        else:
            self.drawer_anim.setStartValue(shown)
            self.drawer_anim.setEndValue(hidden)

        self.drawer_open = not self.drawer_open
        self.drawer_anim.start()

    def drawer_finished(self):
        if not self.drawer_open:
            self.drawer.hide()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.version_label.adjustSize()
        self.version_label.move(
            self.width() - self.version_label.width() - 5,
            self.height() - self.version_label.height() - 1,
        )
        if getattr(self, "drawer_open", False):
            top = self.toolbar.height()
            w = min(self.drawer_max_width, self.width())
            h = self.height() - top
            self.drawer.setFixedSize(w, h)
            self.drawer.move(self.width() - w, top)
        if hasattr(self, "changelog"):
            self.changelog.setGeometry(self.rect())
        if hasattr(self, "tutorial"):
            self.tutorial.setGeometry(self.rect())


    def create_header(self):
        self.toolbar = QToolBar("Header")
        self.addToolBar(self.toolbar)
        self.toolbar.setStyleSheet(f"""
                QToolBar {{
                    background-color: {HEADER};
                    border: none;
                }}
                QToolButton {{
                    background-color: {HEADER};
                    border: none;
                }}
            """)
        self.toolbar.setIconSize(QSize(50, 50))
        self.toolbar.setFixedHeight(75)
        self.toolbar.setMovable(False)

        container = QWidget()
        container.setStyleSheet(f"background-color: {HEADER};")
        self.header_container = container
        outer = QVBoxLayout(container)
        outer.setContentsMargins(0,0,0,0)
        outer.setSpacing(0)

        window_row = QHBoxLayout()
        window_row.setSpacing(0)
        outer.addLayout(window_row)

        layout = QHBoxLayout()
        layout.setContentsMargins(5,0,0,0)
        layout.setSpacing(15)
        outer.addLayout(layout)

        self.page_buttons = QButtonGroup(self)

        def make_button(icon_path, tooltip, callback, page=None):
            btn = QToolButton()
            btn.setIcon(hover_icon(icon_path))
            btn.setAutoRaise(True)
            btn.setIconSize(QSize(32, 32))
            btn.setToolTip(tooltip)
            btn.clicked.connect(callback)
            btn.setStyleSheet(f"""
                    QToolButton {{
                        background-color: {HEADER};
                        border: none;
                        border-bottom: 3px solid transparent;
                        padding: 6px;
                    }}
                    QToolButton:checked {{
                        border-bottom: 3px solid {BUTTON};
                    }}
                    QToolTip {{
                    background-color: {BUTTON};
                    color: {TEXT};
                    border: 1px solid {HEADER};
                    }}
                """)
            if page is not None:
                btn.setCheckable(True)
                self.page_buttons.addButton(btn, page)
            return btn

        self.back_btn = make_button("Pointer.svg", "Tilbage", lambda: self.go_history(-1))
        self.forward_btn = make_button("Pointer.svg", "Frem", lambda: self.go_history(1))
        self.back_btn.setIcon(nav_icon(False))
        self.forward_btn.setIcon(nav_icon(True))
        min_btn = make_button("Minimize.svg", "Minimer", self.showMinimized)
        self.max_btn = make_button("Maximize.svg", "Maksimer", self.toggle_maximized)
        close_btn = make_button("Close.svg", "Luk", self.close)
        for btn in (self.back_btn, self.forward_btn, min_btn, self.max_btn, close_btn):
            btn.setIconSize(QSize(10,10))
            btn.setCursor(Qt.ArrowCursor)
            hover = "#da373c" if btn is close_btn else f"{SCROLL}"
            btn.setStyleSheet(f"""
                QToolButton {{ background-color: {HEADER}; border: none; padding: 8px 14px; }}
                QToolButton:hover {{ background-color: {hover}; }}
                QToolTip {{
                    background-color: {BUTTON};
                    color: {TEXT};
                    border: 1px solid {HEADER};
                }}
            """)
            window_row.addWidget(btn)
            if btn is self.forward_btn:
                window_row.addStretch()
        if sys.platform == "darwin":
            for btn in (min_btn, self.max_btn, close_btn):
                btn.hide()

        self.page_title = QToolButton(container)
        self.page_title.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.page_title.setIconSize(QSize(16,16))
        self.page_title.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.page_title.setStyleSheet(f"QToolButton {{ background: transparent; border: none; color: {BUTTON}; font-weight: bold; }}")

        layout.addWidget(
            make_button("Carbon_Borderless_transparent.svg", "Hovedmenu", self.open_menu, 0)
        )
        layout.addStretch()

        layout.addWidget(
            make_button("Interpreter_Icon.svg", "Regneark", self.open_interpreter, 1)
        )
        layout.addStretch()

        layout.addWidget(
            make_button("Marvin_Icon.svg", "Molekyletegner", self.open_molecule, 2)
        )
        layout.addStretch()

        layout.addWidget(
            make_button("Kemi_Icon.svg","Kemi", self.open_kemi, 3)
        )
        layout.addStretch()

        layout.addWidget(
            make_button("Fysik_Icon.svg", "Fysik", self.open_fysik, 4)
        )
        layout.addStretch()
        
        layout.addWidget(
            make_button("Biotek_Icon.svg", "Biotek", self.open_biotek, 5)
        )
        layout.addStretch()

        layout.addWidget(
            make_button("Periodisk_Icon.svg", "Periodisk system", self.open_periodic, 6)
        )
        layout.addStretch()

        self.search = QLineEdit()
        self.search.setPlaceholderText("Søg her...")
        self.search.setFixedWidth(200)
        self.search.setStyleSheet(f"""
            QLineEdit {{
                background-color: {BUTTON};
                color: {TEXT};
                border: none;
                border-radius: 8px;
                padding: 4px 10px;
            }}
        """)
        self.search.returnPressed.connect(self.run_search)
        layout.addWidget(self.search)

        self.menu_btn = make_button("Burger_Menu.svg", "", self.toggle_drawer)
        layout.addWidget(self.menu_btn)

        self.toolbar.addWidget(container)
        container.installEventFilter(self)
        self.stack.currentChanged.connect(self.update_page_button)
    
    def create_search(self):
        self.search_targets = {}
        for text, callback, page in self.drawer_items:
            if callback == self.close_app:
                continue
            self.search_targets[text] = callback
            for key in page.keys if page else []:
                self.search_targets[f"{PANELS[key].label} ({text})"] = lambda p=page, k=key: self.open_panel(p, k)

        self.suggest = QListWidget(self)
        self.suggest.setFocusPolicy(Qt.NoFocus)
        self.suggest.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.suggest.setCursor(Qt.PointingHandCursor)
        self.suggest.setStyleSheet(f"""
            QListWidget {{
                background-color: {SIDEBAR};
                border: none;
                border-radius: 8px;
                padding: 4px;
                font: 14px "Segoe UI";
                outline: none;
            }}
            QListWidget::item {{
                color: {BUTTON};
                padding: 3px 10px;
                border-radius: 4px;
            }}
            QListWidget::item:selected {{ background-color: {BG}; }}
            QScrollBar:vertical {{ background: transparent; width: 6px; }}
            QScrollBar::handle:vertical {{ background: {BG}; border-radius: 3px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
        """)
        self.suggest.itemClicked.connect(self.run_search)
        self.suggest.hide()

        self.search.textChanged.connect(self.update_search)
        self.search.installEventFilter(self)

    def update_search(self, text):
        text = text.strip().lower()
        self.suggest.clear()
        if text:
            self.suggest.addItems([t for t in self.search_targets if text in t.lower()])
        if not self.suggest.count():
            self.suggest.hide()
            return
        self.suggest.setCurrentRow(0)
        rows = min(self.suggest.count(), 7)
        self.suggest.setFixedSize(self.search.width(), rows * self.suggest.sizeHintForRow(0) + 8)
        self.suggest.move(self.search.mapTo(self, QPoint(0, self.search.height())))
        self.suggest.show()
        self.suggest.raise_()

    def run_search(self):
        item = self.suggest.currentItem()
        if not self.suggest.isVisible() or item is None:
            return
        self.search_targets[item.text()]()
        self.search.clear()

    def update_page_title(self, i):
        btn = self.page_buttons.button(i)
        self.page_title.setIcon(btn.icon() if btn else self.stack.widget(i).windowIcon())
        self.page_title.setText(btn.toolTip() if btn else self.stack.widget(i).windowTitle())
        self.page_title.adjustSize()
        self.place_page_title()

    def update_page_button(self, i):
        self.page_buttons.setExclusive(False)
        for btn in self.page_buttons.buttons():
            btn.setChecked(btn is self.page_buttons.button(i))
        self.page_buttons.setExclusive(True)

    def place_page_title(self):
        self.page_title.move(
            (self.header_container.width() - self.page_title.width()) // 2,
            self.header_container.layout().contentsMargins().top() + (self.max_btn.sizeHint().height() - self.page_title.height()) // 2,
        )


    def toggle_maximized(self):
        if self.isMaximized() or self.isFullScreen():
            self.showNormal()
        else:
            self.showMaximized()

    def fit_safe_area(self, margins):
        self.header_container.layout().setContentsMargins(margins.left(), margins.top(), margins.right(), 0)
        self.toolbar.setFixedHeight(75 + margins.top())

    def event(self, event):
        if event.type() == QEvent.WinIdChange and sys.platform == "win32":
            hwnd = int(self.winId())
            user32.SetWindowLongPtrW(hwnd, GWL_STYLE, user32.GetWindowLongPtrW(hwnd, GWL_STYLE) | WS_FRAME_STYLES)
            user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, SWP_FRAMECHANGED)
        if event.type() == QEvent.WinIdChange and sys.platform == "darwin":
            self.windowHandle().safeAreaMarginsChanged.connect(self.fit_safe_area, Qt.UniqueConnection)
            self.fit_safe_area(self.windowHandle().safeAreaMargins())
        return super().event(event)

    def nativeEvent(self, event_type, message):
        if bytes(event_type) != b"windows_generic_MSG":
            return False, 0
        msg = MSG.from_address(int(message))
        if msg.message == WM_NCCALCSIZE and msg.wParam:
            if user32.IsZoomed(msg.hwnd):
                info = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
                user32.GetMonitorInfoW(user32.MonitorFromRect(msg.lParam, 2), ctypes.byref(info))
                ctypes.memmove(msg.lParam, ctypes.byref(info.rcWork), ctypes.sizeof(RECT))
            return True, 0
        if msg.message == WM_NCHITTEST:
            if self.isFullScreen():
                return True, HTCLIENT
            pos, r, m = QCursor.pos(), self.frameGeometry(), 6
            edges = (pos.x() < r.left() + m, pos.x() > r.right() - m, pos.y() < r.top() + m, pos.y() > r.bottom() - m)
            if edges in HIT_TEST and not self.isMaximized():
                return True, HIT_TEST[edges]
            if self.childAt(self.mapFromGlobal(pos)) in (self.toolbar, self.header_container):
                return True, HTCAPTION
            return True, HTCLIENT
        return False, 0



    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == event.Type.WindowStateChange:
            maximized = self.isMaximized() or self.isFullScreen()
            self.max_btn.setIcon(hover_icon("Restore.svg" if maximized else "Maximize.svg"))
            self.max_btn.setToolTip("Gendan" if maximized else "Maksimer")

    def create_mainmenu(self):
        central = QWidget()

        layout = QVBoxLayout(central)
        layout.setContentsMargins(40,40,40,40)

        logo = QSvgWidget(str(ASSETS_DIR / "Carbon_Full.svg"))
        logo.renderer().setAspectRatioMode(Qt.KeepAspectRatio)
        logo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        logo.setMaximumSize(1000,411)
        logo.setMinimumSize(100,41)

        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(logo, 100)
        row.addStretch(1)

        layout.addStretch(1)
        layout.addLayout(row, 100)
        layout.addStretch(1)
        
        self.stack.addWidget(central)

    def create_interpreter_page(self):
        page = QWidget()
        page.setStyleSheet(f"background-color: {BG};")
        layout = QGridLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        def insert(latex):
            self.interpreter_view.page().runJavaScript(f"insertLatex({json.dumps(latex)})")
            self.interpreter_view.setFocus()

        self.definition_list = DefinitionList()
        self.definition_list.bridge.inserted.connect(insert)
        sidebar = Sidebar([
            ("Definitioner", self.definition_list),
            ("Udtryk", symbol_grid([
                ("a+b", r"#?+#?"),
                ("a−b", r"#?-#?"),
                ("a·b", r"#?\cdot#?"),
                ("Frac.svg", r"\frac{#?}{#?}"),
                ("a<sup>b</sup>", r"#?^{#?}"),
                ("a<sub>b</sub>", r"#?_{#?}"),
                ("SubSup.svg", r"#?^{#?}_{#?}"),
                ("Sqrt.svg", r"\sqrt{#?}"),
                ("(a)", r"\left(#?\right)"),
                ("[a]", r"\left[#?\right]"),
                ("{a}", r"\left\lbrace#?\right\rbrace"),
                ("|a|", r"\left|#?\right|"),
                ("f(x)", r"#?\left(#?\right)"),
                ("f(x)=", r"#?\left(#?\right)=#?"),
            ], insert, 4)),
            ("Konstanter", symbol_grid([(label, latex, constant_tip(name, latex)) for label, latex, name in [
                ("π", r"\pi", "Pi"),
                ("e", r"\exponentialE", "Eulers tal"),
                ("∞", r"\infty", "Uendelig"),
                ("i", r"\imaginaryI", "Imaginær enhed"),
                ("c", r"\mathit{c}", "Lyshastighed"),
                ("g", r"\mathit{g}", "Tyngdeacceleration"),
                ("G", r"\mathit{G}", "Gravitationskonstant"),
                ("h", r"\mathit{h}", "Plancks konstant"),
                ("ħ",r"\mathit{\hbar}", "Reduceret Plancks konstant"),
                ("q<sub>e</sub>", r"\mathit{e}", "Elementarladning"),
                ("k<sub>B</sub>", r"\mathit{k}_{B}", "Boltzmanns konstant"),
                ("N<sub>A</sub>", r"\mathit{N}_{A}", "Avogadros tal"),
                ("R", r"\mathit{R}", "Gaskonstant"),
                ("F", r"\mathit{F}", "Faradays konstant"),
                ("ε<sub>0</sub>", r"\mathit{\epsilon}_{0}", "Vakuumpermittivitet"),
                ("μ<sub>0</sub>", r"\mathit{\mu}_{0}", "Vakuumpermeabilitet"),
                ("σ", r"\mathit{\sigma}", "Stefan-Boltzmanns konstant"),
                ("m<sub>e</sub>", r"\mathit{m}_{e}", "Elektronmasse"),
                ("m<sub>p</sub>", r"\mathit{m}_{p}", "Protonmasse"),
                ("K<sub>w</sub>", r"\mathit{K}_{w}", "Vandets ionprodukt"),
                ("V<sub>m</sub>", r"\mathit{V}_{m}", "Molarvolumen"),
            ]], insert, 5)),
            ("Calculus", symbol_grid([
                ("∫", r"\int #?\,\differentialD #?"),
                ("Integral_ab.svg", r"\int_{#?}^{#?}#?\,\differentialD #?"),
                ("Ddx.svg", r"\frac{\differentialD}{\differentialD #?}\left(#?\right)"),
                ("Lim.svg", r"\lim_{#?\to#?}\left(#?\right)"),
                ("∑", r"\sum\left(#?\right)"),
                ("Sum.svg", r"\sum_{#?=#?}^{#?}\left(#?\right)"),
            ], insert)),
            ("Græsk", symbol_grid([(char, "\\" + name) for name, char in GREEK.items()], insert)),
            ("Vektorer",symbol_grid([
                ("a\u20D7",r"\overrightarrow{#?}"),
                ("a\u20D7 =",r"\overrightarrow{#?}=\left\lbrace#?\right\rbrace"),
                ("a\u20D7×b\u20D7",r"\overrightarrow{#?}\times\overrightarrow{#?}"),
                ("a\u20D7·b\u20D7",r"\overrightarrow{#?}\cdot\overrightarrow{#?}"),
                ("a\u20D7+b\u20D7",r"\overrightarrow{#?}+\overrightarrow{#?}"),
                ("a\u20D7−b\u20D7",r"\overrightarrow{#?}-\overrightarrow{#?}"),
                ("k·a\u20D7",r"{#?}\cdot\overrightarrow{#?}"),
                ("Det(a\u20D7)",r"\operatorname{Det}(#?)"),
                ("|a\u20D7|",r"\lvert\overrightarrow{#?}\rvert"),
                ("e\u20D7<sub>a\u20D7</sub>",r"{\overrightarrow{\mathnormal{e}}}_{\overrightarrow{#?}}"),
                ("∠(a\u20D7,b\u20D7)",r"\angle(\overrightarrow{#?},\overrightarrow{#?})"),
                ("Tvaervektor.svg",r"\overset{\text{\^{}}}{\overrightarrow{#?}}"),
                ("a\u20D7<sub>b\u20D7</sub>",r"{\overrightarrow{#?}}_{\overrightarrow{#?}}"),
            ],insert,3)),
        ])
        layout.addWidget(sidebar, 0, 0, 3, 1)

        bar = QWidget()
        bar.setStyleSheet(f"background-color: {SCROLL};")
        bar_layout = QHBoxLayout(bar)
        bar_layout.setContentsMargins(10,4,10,4)

        self.line_type = SegmentedControl([
            ("Mat", "math", shortcut_tip("Mat", "Ctrl+1")),
            ("Tekst", "text", shortcut_tip("Tekst", "Ctrl+2")),
            ("Formel", "formula", shortcut_tip("Regnes ikke", "Ctrl+3")),
        ])
        self.line_type.changed.connect(lambda mode: self.interpreter_view.page().runJavaScript(f"setMode({json.dumps(mode)})"))
        self.undo_btn = QToolButton()
        self.redo_btn = QToolButton()
        for btn, mirror, tip, js in ((self.undo_btn, False, shortcut_tip("Fortryd", "Ctrl+Z"), "undo()"), (self.redo_btn, True, shortcut_tip("Gentag", "Ctrl+Y"), "redo()")):
            btn.setIcon(nav_icon(mirror))
            btn.setIconSize(QSize(14, 14))
            btn.setToolTip(tip)
            btn.setFocusPolicy(Qt.NoFocus)
            btn.setEnabled(False)
            btn.setStyleSheet(f"""
                QToolButton {{ border: none; padding: 4px; }}
                QToolButton:hover {{ background: {SIDEBAR}; border-radius: 3px; }}
                QToolTip {{ background-color: {BUTTON}; color: {TEXT}; border: 1px solid {HEADER}; }}
            """)
            btn.clicked.connect(lambda _=False, js=js: self.interpreter_view.page().runJavaScript(js))
            bar_layout.addWidget(btn)
        bar_layout.addWidget(self.line_type)

        self.text_tools = QWidget()
        tools = QHBoxLayout(self.text_tools)
        tools.setContentsMargins(12, 0, 0, 0)
        tools.setSpacing(2)
        js = lambda code: self.interpreter_view.page().runJavaScript(code)
        self.size_box = QLineEdit("18")
        self.size_box.setAlignment(Qt.AlignCenter)
        self.size_box.setFixedWidth(30)
        self.size_box.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.size_box.setValidator(QIntValidator(8, 48, self.size_box))
        self.size_box.setStyleSheet(f"""
            QLineEdit {{ color: {BUTTON}; background: transparent; border: 1px solid {BUTTON}; border-radius: 3px; }}
            QLineEdit:disabled {{ color: {SIDEBAR}; border-color: {SIDEBAR}; }}
        """)

        def set_size(size):
            self.interpreter_view.page().runJavaScript(f"setSize({size})", 0, lambda size: self.size_box.setText(str(int(size))))

        def type_size():
            set_size(int(self.size_box.text()))
            self.focus_interpreter()

        self.size_box.returnPressed.connect(type_size)

        def pick_color(prop, title):
            dialog = QColorDialog(Qt.white, self)
            dialog.setWindowTitle(title)
            dialog.setStyleSheet(f"""
                QPushButton {{ background-color: {BUTTON}; color: {TEXT}; padding: 6px 14px; border: none; border-radius: 8px; }}
                QPushButton:hover {{ background-color: {HOVER}; }}
            """)
            if dialog.exec():
                js(f"format({json.dumps({prop: dialog.selectedColor().name()})})")

        def tool(text, tip, style="", layout=tools):
            btn = QToolButton()
            btn.setText(text)
            btn.setToolTip(tip)
            btn.setFocusPolicy(Qt.NoFocus)
            btn.setStyleSheet(tool_style + f"QToolButton {{ {style} }}")
            layout.addWidget(btn)
            return btn

        def color_menu(btn, prop, title):
            menu = QMenu(btn)
            menu.setStyleSheet(menu_style)
            menu.addAction("Vælg farve…", lambda: pick_color(prop, title))
            menu.addAction("Ingen farve", lambda: js(f"format({json.dumps({prop: 'none'})})"))
            btn.setMenu(menu)
            btn.setPopupMode(QToolButton.InstantPopup)

        tool("−", "Mindre tekst").clicked.connect(lambda: set_size(int(self.size_box.text() or 18) - 1))
        tools.addWidget(self.size_box)
        tool("+", "Større tekst").clicked.connect(lambda: set_size(int(self.size_box.text() or 18) + 1))
        self.bold_btn = tool("B", shortcut_tip("Fed", "Ctrl+B"), "font-weight: bold;")
        self.bold_btn.setCheckable(True)
        self.bold_btn.clicked.connect(lambda: js("format({fontSeries: 'b'}, 'toggle')"))
        self.italic_btn = tool("I", shortcut_tip("Kursiv", "Ctrl+I"), "font-style: italic;")
        self.italic_btn.setCheckable(True)
        self.italic_btn.clicked.connect(lambda: js("format({fontShape: 'it'}, 'toggle')"))
        def icon_tool(name, tip):
            btn = tool("", tip, "padding: 4px 6px 0px 6px;")
            btn.icon_name = name
            btn.default_icon = QIcon(str(ASSETS_DIR / f"{name}.svg"))
            btn.default_icon.addFile(str(ASSETS_DIR / f"{name}_Disabled.svg"), QSize(), QIcon.Disabled)
            btn.setIcon(btn.default_icon)
            btn.setIconSize(QSize(16, 16))
            return btn

        self.color_btn = icon_tool("Text_Color", "Tekstfarve")
        color_menu(self.color_btn, "color", "Tekstfarve")
        self.marker_btn = icon_tool("Highlighter", "Fremhævning")
        color_menu(self.marker_btn, "backgroundColor", "Fremhævningsfarve")
        icon_tool("Clear_Format", "Nulstil formatering").clicked.connect(lambda: self.interpreter_view.page().runJavaScript("resetStyle()", 0, lambda size: self.size_box.setText(str(int(size)))))
        bar_layout.addWidget(self.text_tools)
        insert_btn = QToolButton()
        insert_btn.setText("Indsæt")
        insert_btn.setToolTip("Indsæt")
        insert_btn.setFocusPolicy(Qt.NoFocus)
        insert_btn.setPopupMode(QToolButton.InstantPopup)
        insert_menu = ShortcutMenu(insert_btn)
        insert_menu.setStyleSheet(menu_style)
        add_section = lambda: (self.interpreter_view.page().runJavaScript("addSection()"), self.interpreter_view.setFocus())
        insert_menu.add("Sektion", add_section, "Ctrl+.")
        insert_menu.addAction("Billede", self.insert_picture)
        insert_menu.addAction("Sideskift", lambda: (self.interpreter_view.page().runJavaScript("addPageBreak()"), self.interpreter_view.setFocus()))
        insert_btn.setMenu(insert_menu)
        insert_btn.setStyleSheet(tool_style)
        bar_layout.addWidget(insert_btn)
        bar_layout.addStretch()

        zoom_tools = QWidget()
        zoom = QHBoxLayout(zoom_tools)
        zoom.setContentsMargins(12, 0, 0, 0)
        zoom.setSpacing(2)
        self.zoom_box = QLineEdit("100%")
        self.zoom_box.setAlignment(Qt.AlignCenter)
        self.zoom_box.setFixedWidth(44)
        self.zoom_box.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.zoom_box.setValidator(QRegularExpressionValidator(r"\d{1,3}%?", self.zoom_box))
        self.zoom_box.setStyleSheet(f"QLineEdit {{ color: {BUTTON}; background: transparent; border: 1px solid {BUTTON}; border-radius: 3px; }}")

        def set_zoom(percent):
            self.interpreter_view.setZoomFactor(min(max(percent, 25), 500) / 100)
            self.show_zoom()

        def type_zoom():
            set_zoom(int(self.zoom_box.text().rstrip("%")))
            self.focus_interpreter()

        self.zoom_box.returnPressed.connect(type_zoom)
        tool("−", "Zoom ud", layout=zoom).clicked.connect(lambda: set_zoom(round(self.interpreter_view.zoomFactor() * 100) - 10))
        zoom.addWidget(self.zoom_box)
        tool("+", "Zoom ind", layout=zoom).clicked.connect(lambda: set_zoom(round(self.interpreter_view.zoomFactor() * 100) + 10))
        bar_layout.insertWidget(bar_layout.indexOf(insert_btn), zoom_tools)

        file_btn = QToolButton()
        file_menu = ShortcutMenu(file_btn)
        file_menu.setStyleSheet(f"""
            QMenu {{ background-color: {BUTTON}; color: {TEXT}; border: none; }}
            QMenu::item {{ padding: 6px 20px; }}
            QMenu::item:selected {{ background-color: {HOVER}; }}
        """)
        file_menu.add("Åbn", self.open_regneark, "Ctrl+O")
        file_menu.add("Gem", self.save_regneark, "Ctrl+S")
        file_menu.add("Gem som", self.save_regneark_as, "Ctrl+Shift+S")
        file_menu.addAction("Eksportér som PDF", self.export_pdf)


        QShortcut(QKeySequence.Save, page, self.save_regneark, Qt.WidgetWithChildrenShortcut)
        QShortcut(QKeySequence.SaveAs, page, self.save_regneark_as, Qt.WidgetWithChildrenShortcut)
        QShortcut(QKeySequence.Open, page, self.open_regneark, Qt.WidgetWithChildrenShortcut)
        QShortcut(QKeySequence.AddTab, page, self.new_interpreter_tab, Qt.WidgetWithChildrenShortcut)
        QShortcut(QKeySequence.Close, page, lambda: self.close_interpreter_tab(self.interpreter_tabs.currentIndex()), Qt.WidgetWithChildrenShortcut)
        QShortcut(QKeySequence.NextChild, page, lambda: self.switch_tab(1), Qt.WidgetWithChildrenShortcut)
        QShortcut(QKeySequence.PreviousChild, page, lambda: self.switch_tab(-1), Qt.WidgetWithChildrenShortcut)
        QShortcut(QKeySequence("Ctrl+."), page, add_section, Qt.WidgetWithChildrenShortcut)

        file_btn.setText("Fil")
        file_btn.setToolTip("Fil")
        file_btn.setFocusPolicy(Qt.NoFocus)
        file_btn.setPopupMode(QToolButton.InstantPopup)
        file_btn.setMenu(file_menu)
        file_btn.setStyleSheet(tool_style)

        bar_layout.insertWidget(bar_layout.indexOf(insert_btn) + 1, file_btn)

        self.interpreter_tabs = QTabBar()
        self.interpreter_tabs.setExpanding(False)
        self.interpreter_tabs.setDrawBase(False)
        self.interpreter_tabs.setFocusPolicy(Qt.NoFocus)
        self.interpreter_tabs.setStyleSheet(f"""
            QTabBar::tab {{ background: transparent; border-bottom: 2px solid transparent; padding: 3px 0; margin-right: 2px; }}
            QTabBar::tab:selected {{ border-bottom: 2px solid {BUTTON}; }}
        """)
        self.interpreter_tabs.currentChanged.connect(self.show_interpreter_tab)
        self.interpreter_tabs.tabBarDoubleClicked.connect(self.rename_tab)

        new_tab = QToolButton()
        new_tab.setText("+")
        new_tab.setToolTip(shortcut_tip("Ny side", "Ctrl+T"))
        new_tab.setFocusPolicy(Qt.NoFocus)
        new_tab.setStyleSheet(f"""
            QToolButton {{ color: {BUTTON}; border: none; font-size: 18px; font-weight: bold; padding: 0 8px; }}
            QToolButton:hover {{ color: {HOVER}; }}
            QToolTip {{ background-color: {BUTTON}; color: {TEXT}; border: 1px solid {HEADER}; }}
        """)
        new_tab.clicked.connect(self.new_interpreter_tab)

        tab_strip = QWidget()
        tab_strip.setStyleSheet(f"background-color: {SCROLL};")
        tab_row = QHBoxLayout(tab_strip)
        tab_row.setContentsMargins(4,0,0,0)
        tab_row.setSpacing(0)
        tab_row.addWidget(self.interpreter_tabs)
        tab_row.addWidget(new_tab)
        tab_row.addStretch()

        self.interpreter_stack = QStackedWidget()

        self.regneark_sidebar = sidebar
        self.context_panel = ContextPanel()
        self.context_panel.inserted.connect(lambda latex: (self.interpreter_view.page().runJavaScript(f"addLineBelow({json.dumps(latex)})"), self.interpreter_view.setFocus()))
        self.context_panel.replaced.connect(lambda latex: (self.interpreter_view.page().runJavaScript(f"replaceLine({json.dumps(latex)})"), self.interpreter_view.setFocus()))
        self.context_sidebar = Sidebar([(None, self.context_panel)], side="right")
        layout.addWidget(self.context_sidebar, 0, 2, 3, 1)
        self.interpreter_stack.setContentsMargins(sidebar.handle.width(), 0, self.context_sidebar.handle.width(), 0)
        layout.addWidget(bar, 0, 1)
        layout.addWidget(tab_strip, 1, 1)
        layout.addWidget(self.interpreter_stack, 2, 0, 1, 3)
        layout.setRowStretch(2, 1)
        layout.setColumnStretch(1, 1)
        sidebar.raise_()
        self.context_sidebar.raise_()

        self.new_interpreter_tab()
        self.stack.addWidget(page)

    @property
    def interpreter_view(self):
        return self.interpreter_stack.currentWidget()

    def new_interpreter_tab(self):
        name = self.new_file_name()
        view = QWebEngineView()
        view.page().setBackgroundColor(QColor(SCROLL))
        channel = QWebChannel(view.page())
        bridge = _InterpreterBridge(view)
        bridge.modeChanged.connect(lambda mode: self.show_line_mode(mode) if view is self.interpreter_view else None)
        bridge.styleChanged.connect(lambda b, i, c, h: self.show_style(b, i, c, h) if view is self.interpreter_view else None)
        bridge.contextChanged.connect(lambda latex, mode: self.context_panel.show_context(latex, mode) if view is self.interpreter_view else None)
        bridge.escaped.connect(self.restore_window)
        bridge.dirtyChanged.connect(lambda dirty: self.set_dirty(view, dirty))
        bridge.historyChanged.connect(lambda u, r: self.update_history_buttons(u, r) if view is self.interpreter_view else None)
        bridge.definitionsChanged.connect(lambda defs: self.show_definitions(view, defs))
        bridge.wordAdded.connect(lambda word: self.update_spell_word(word, True))
        view.page().zoomFactorChanged.connect(lambda z: self.show_zoom() if view is self.interpreter_view else None)
        channel.registerObject("bridge", bridge)
        view.page().setWebChannel(channel)
        view.loadFinished.connect(lambda ok: self.interpreter_loaded(view))
        view.load(QUrl.fromLocalFile(str(resource_path("Assets_math_live/regneark.html"))))
        self.interpreter_stack.addWidget(view)
        index = self.interpreter_tabs.addTab("")
        self.set_tab_name(view, name)
        self.interpreter_tabs.setCurrentIndex(index)
        return view

    def new_file_name(self):
        names = [self.tab_name(i) for i in range(self.interpreter_tabs.count())]
        name, n = "Ny fil", 1
        while name in names:
            n += 1
            name = f"Ny fil {n}"
        return name

    def tab_name(self, index):
        return self.interpreter_tabs.tabButton(index, QTabBar.LeftSide).findChild(QLineEdit).text()

    def set_tab_name(self, view, name):
        pill = QLineEdit(name)
        pill.setAlignment(Qt.AlignCenter)
        pill.setFixedHeight(18)
        pill.setFocusPolicy(Qt.NoFocus)
        pill.setAttribute(Qt.WA_TransparentForMouseEvents)
        pill.setStyleSheet(f"background: transparent; color: {BUTTON}; border: none; font-size: 12px; padding: 0 8px;")
        self.fit_pill(pill)
        pill.textEdited.connect(lambda: self.resize_tab(pill))
        pill.editingFinished.connect(lambda: self.finish_rename(pill))
        pill.returnPressed.connect(self.focus_interpreter)

        escape = QShortcut(QKeySequence(Qt.Key_Escape), pill, lambda: (pill.setText(self.renaming), self.focus_interpreter()))
        escape.setContext(Qt.WidgetShortcut)

        close = QToolButton()
        close.setIcon(hover_icon("Close.svg"))
        close.setIconSize(QSize(8, 8))
        close.setFocusPolicy(Qt.NoFocus)
        close.setStyleSheet(f"""
            QToolButton {{ background: transparent; border: none; padding: 3px; }}
            QToolButton:hover {{ background: {BG}; border-radius: 3px; }}
        """)
        close.clicked.connect(lambda: self.close_interpreter_tab(self.interpreter_stack.indexOf(view)))

        dot = QLabel()
        dot.setObjectName("dirty")
        dot.setFixedSize(6,6)
        dot.setStyleSheet(f"background: {BUTTON}; border-radius: 3px;")
        policy = dot.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        dot.setSizePolicy(policy)
        dot.setVisible(bool(view.property("dirty")))

        tab = QWidget()
        tab.setFixedHeight(20)
        tab_layout = QHBoxLayout(tab)
        tab_layout.setContentsMargins(6, 0, 0, 0)
        tab_layout.setSpacing(4)
        tab_layout.addWidget(pill)
        tab_layout.addWidget(dot)
        tab_layout.addWidget(close)

        index = self.interpreter_stack.indexOf(view)
        old = self.interpreter_tabs.tabButton(index, QTabBar.LeftSide)
        self.interpreter_tabs.setTabButton(index, QTabBar.LeftSide, tab)
        if old:
            old.deleteLater()
        self.fit_tabs()

    def set_dirty(self, view, dirty):
        view.setProperty("dirty", dirty)
        index = self.interpreter_stack.indexOf(view)
        if index < 0:
            return
        self.interpreter_tabs.tabButton(index, QTabBar.LeftSide).findChild(QLabel, "dirty").setVisible(dirty)

    def close_interpreter_tab(self, index):
        view = self.interpreter_stack.widget(index)
        if view is None:
            return
        self.remove_interpreter_tab(view, bool(view.property("dirty")))

    def ask_close(self, title, text, accept="Luk"):
        msg = QMessageBox(self)
        msg.setWindowTitle(title)
        msg.setText(text)
        msg.setIcon(QMessageBox.NoIcon)
        msg.setStyleSheet(f"""
            QMessageBox {{ background-color: {BG}; }}
            QLabel {{ color: {BUTTON}; }}
            QPushButton {{ background-color: {BUTTON}; color: {TEXT}; padding: 6px 14px; border: none; border-radius: 8px; }}
            QPushButton:hover {{ background-color: {HOVER}; }}
        """)
        close = msg.addButton(accept, QMessageBox.AcceptRole)
        msg.setDefaultButton(msg.addButton("Annuller",QMessageBox.RejectRole))
        msg.exec()
        return msg.clickedButton() is close

    def remove_interpreter_tab(self, view, used):
        if self.interpreter_stack.indexOf(view) < 0:
            return
        if used:
            self.interpreter_tabs.setCurrentIndex(self.interpreter_stack.indexOf(view))
        if used and not self.ask_close("Luk side", f"Vil du lukke {self.tab_name(self.interpreter_stack.indexOf(view))}?\nDet, der ikke er gemt, går tabt."):
            return
        view.findChild(_InterpreterBridge).pool.terminate()
        if self.interpreter_tabs.count() == 1:
            self.new_interpreter_tab()
        index = self.interpreter_stack.indexOf(view)
        self.interpreter_stack.removeWidget(view)
        self.interpreter_tabs.removeTab(index)
        view.deleteLater()
        self.fit_tabs()

    def fit_tabs(self):
        self.interpreter_tabs.setMaximumWidth(self.interpreter_tabs.sizeHint().width())

    def fit_pill(self, pill):
        pill.ensurePolished()
        pill.setFixedWidth(pill.fontMetrics().horizontalAdvance(pill.text()) + 21)

    def resize_tab(self, pill):
        self.fit_pill(pill)
        pill.parentWidget().adjustSize()
        self.interpreter_tabs.setIconSize(self.interpreter_tabs.iconSize())
        self.fit_tabs()

    def rename_tab(self, index):
        if index < 0:
            return
        self.interpreter_tabs.setCurrentIndex(index)
        pill = self.interpreter_tabs.tabButton(index, QTabBar.LeftSide).findChild(QLineEdit)
        self.renaming = pill.text()
        pill.setAttribute(Qt.WA_TransparentForMouseEvents, False)
        pill.setFocus()
        pill.selectAll()

    def finish_rename(self, pill):
        pill.setText(pill.text().strip() or self.renaming)
        pill.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.resize_tab(pill)

    def show_line_mode(self, mode):
        self.line_type.setCurrent(mode)
        self.text_tools.setEnabled(mode == "text")
        if mode != "text":
            self.show_style(False, False)
        self.interpreter_view.page().runJavaScript("sizeOf(lastField ?? first)", 0, lambda size: self.size_box.setText(str(int(size))) if size else None)

    def show_definitions(self, view, defs):
        view.definitions = defs
        if view is self.interpreter_view:
            self.definition_list.set_definitions(defs)

    def show_interpreter_tab(self, index):
        self.interpreter_stack.setCurrentIndex(index)
        self.show_zoom()
        self.focus_interpreter()
        self.definition_list.set_definitions(getattr(self.interpreter_view, "definitions", "[]"))
        if getattr(self.interpreter_view, "loaded", False):
            self.interpreter_view.page().runJavaScript("modeOf(lastField ?? first)", 0, lambda mode: self.show_line_mode(mode) if mode else None)
            self.interpreter_view.page().runJavaScript("JSON.stringify([undoStack.length > 0, redoStack.length > 0])", 0, lambda h: self.update_history_buttons(*(json.loads(h) if h else (False, False))))
            self.interpreter_view.page().runJavaScript("sendStyle(lastField ?? first)")
            self.interpreter_view.page().runJavaScript("sendContext(lastField ?? first)")


    def interpreter_loaded(self, view):
        view.loaded = True
        view.page().runJavaScript(f"setAccent({json.dumps(BUTTON)}); setBackground({json.dumps(BG)})")
        if view is self.interpreter_view:
            self.show_interpreter_tab(self.interpreter_tabs.currentIndex())

    def update_history_buttons(self, can_undo, can_redo):
        self.undo_btn.setEnabled(can_undo)
        self.redo_btn.setEnabled(can_redo)

    def show_style(self, bold, italic, color="", highlight=""):
        self.bold_btn.setChecked(bold)
        self.italic_btn.setChecked(italic)
        for btn, c in ((self.color_btn, color), (self.marker_btn, highlight)):
            if not c or c == "none":
                btn.setIcon(btn.default_icon)
                continue
            svg = (ASSETS_DIR / f"{btn.icon_name}.svg").read_text(encoding="utf-8")
            pix = QPixmap(64, 64)
            pix.fill(Qt.transparent)
            painter = QPainter(pix)
            QSvgRenderer(svg.replace('d="M3 22h18"', f'd="M3 22h18" stroke="{c}"').encode()).render(painter)
            painter.end()
            btn.setIcon(QIcon(pix))

    def show_zoom(self):
        self.zoom_box.setText(f"{round(self.interpreter_view.zoomFactor() * 100)}%")

    def switch_tab(self, step):
        self.interpreter_tabs.setCurrentIndex((self.interpreter_tabs.currentIndex() + step) % self.interpreter_tabs.count())

    def focus_interpreter(self):
        self.interpreter_view.setFocus()
        self.interpreter_view.page().runJavaScript("(lastField ?? first).focus()")

    def insert_picture(self):
        path, _ = QFileDialog.getOpenFileName(self, "Indsæt billede", "", "Billeder (*.png *.jpg *.jpeg *.bmp *.gif *.webp)")
        image = QImage(path)
        if image.isNull():
            return
        if image.width() > 800:
            image = image.scaledToWidth(800, Qt.SmoothTransformation)
        buffer = QBuffer()
        buffer.open(QIODevice.WriteOnly)
        image.save(buffer, "PNG")
        url = "data:image/png;base64," + bytes(buffer.data().toBase64()).decode()
        self.interpreter_view.page().runJavaScript(f"insertPicture({json.dumps(url)})")
        self.interpreter_view.setFocus()

    def create_settings_page(self):
        language = QComboBox()
        language.addItem("Dansk")
        language.setFixedWidth(160)
        language.setStyleSheet(f"""
            QComboBox {{ background-color: {BUTTON}; color: {TEXT}; border: none; border-radius: 13px; padding: 4px 12px; }}
            QComboBox::drop-down {{ border: none; background: transparent; width: 28px; }}
            QComboBox::down-arrow {{ image: url({(ASSETS_DIR / "Dropdown_Up.svg").as_posix()}); width: 12px; height: 12px; }}
            QComboBox::down-arrow:on {{ image: url({(ASSETS_DIR / "Dropdown.svg").as_posix()}); }}
            QComboBox QAbstractItemView {{ background-color: {BUTTON}; color: {TEXT}; selection-background-color: {BG}; selection-color: {BUTTON}; accent-color: transparent; border: none; outline: none; }}
            QComboBox QAbstractItemView::item:hover {{ background-color: {HOVER}; color: {TEXT}; }}
        """)
        language.view().setFocusPolicy(Qt.NoFocus)

        self.word_table = word_table("spell_words", self.update_spell_word)
        self.settings_page = category_page("Indstillinger", [
            ("Tilpasning", [
                ("Animation mellem sider:", toggle_switch("slide_animation")),
                ("Sprog:", language),
                ("Ordbog:", self.word_table)
            ]),
            ("Data", [
                ("pKs tabel:", pk_table(pKa_values, "Navn", "pKs", "pKa_values")),
                ("pKb tabel:", pk_table(pKb_values, "Navn", "pKb", "pKb_values"))
            ]),
        ])
        self.settings_page.setWindowIcon(QIcon(str(ASSETS_DIR / "Settings_Icon.svg")))
        self.stack.addWidget(self.settings_page)

    def update_spell_word(self, word, known):
        js = f"spell.ignored.{'add' if known else 'delete'}({json.dumps(word)}); lines().forEach(spellSchedule)"
        for i in range(self.interpreter_stack.count()):
            self.interpreter_stack.widget(i).page().runJavaScript(js)

    def create_periodic_page(self):
        from mendeleev.fetch import fetch_table
        table = QWidget()
        table.setStyleSheet("background: transparent;")
        grid = QGridLayout(table)
        grid.setContentsMargins(16, 16, 16, 16)
        grid.setSpacing(3)
        grid.setRowMinimumHeight(8, 16)
        number_style = f"color: {HOVER}; font-size: 15px; padding: 0px 6px;"
        for group in range (1, 19):
            label = QLabel(str(group))
            label.setStyleSheet(number_style)
            grid.addWidget(label, 0, group, Qt.AlignCenter)
        for row, period in [(p, p) for p in range(1, 8)] + [(9, 6), (10, 7)]:
            label = QLabel(str(period))
            label.setStyleSheet(number_style)
            grid.addWidget(label, row, 0 if row < 8 else 3, Qt.AlignRight | Qt.AlignVCenter)

        self.element_info = QLabel()
        self.element_info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.element_info.setStyleSheet(f"color: {BUTTON}; font-size: 13px; padding-left: 12px;")
        self.element_info.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        grid.addWidget(self.element_info, 1, 3, 3, 5)

        legend = QGridLayout()
        legend.setSpacing(4)
        legend.setRowStretch(1, 1)
        for text, col, span in (("Metal", 0, 5), ("Ikkemetal", 6, 3)):
            header = QLabel(text)
            header.setAlignment(Qt.AlignCenter)
            header.setStyleSheet(f"color: {BUTTON}; font-weight: bold; border: 1px solid {BUTTON}; border-bottom: none; border-top-left-radius: 6px; border-top-right-radius: 6px; padding: 2px;")
            legend.addWidget(header, 0, col, 1, span)
        for col, series in ((0, 3), (1, 4), (3, 8), (4, 7), (6, 1), (7, 6), (8, 2)):
            legend.addWidget(VerticalLabel(*ELEMENT_SERIES[series]), 1, col)
        legend.addWidget(VerticalLabel(*ELEMENT_SERIES[5]), 0, 5, 2, 1)
        f_block = QVBoxLayout()
        f_block.setSpacing(4)
        for series in (9, 10):
            name, color = ELEMENT_SERIES[series]
            box = QLabel(name)
            box.setAlignment(Qt.AlignLeft | Qt.AlignTop)
            box.setStyleSheet(f"background-color: {color}; color: {TEXT}; border-radius: 3px; padding: 4px;")
            f_block.addWidget(box)
        legend.addLayout(f_block, 1, 2)
        grid.addLayout(legend, 1, 8, 3, 5)

        self.elements = {}
        for e in fetch_table("elements").itertuples():
            if math.isnan(e.group_id):
                row, col = e.period + 3, e.atomic_number - (58 if e.period == 6 else 90) + 4
            else:
                row, col = e.period, int(e.group_id)
            btn = QPushButton()
            btn.setFixedSize(78, 76)
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet(f"""
                QPushButton {{ background-color: {ELEMENT_SERIES[e.series_id][1]}; border: 2px solid transparent; border-radius: 4px; }}
                QPushButton:hover, QPushButton:checked {{ border-color: {BUTTON}; }}
            """)
            tile = QHBoxLayout(btn)
            tile.setContentsMargins(4, 2, 3, 3)
            tile.setSpacing(2)
            cell = QVBoxLayout()
            cell.setContentsMargins(0, 0, 0, 0)
            cell.setSpacing(0)
            tile.addLayout(cell, 1)
            for text, style in (
                (str(e.atomic_number), "font-size: 10px;"),
                (e.symbol, "font-size: 18px; font-weight: bold;"),
                (ELEMENT_NAMES[e.atomic_number - 1], "font-size: 9px;"),
                (element_mass(e), "font-size: 9px;"),
            ):
                label = QLabel(text)
                label.setStyleSheet(f"color: {TEXT}; background: transparent; {style}")
                label.setAttribute(Qt.WA_TransparentForMouseEvents)
                cell.addWidget(label)
            shells = QLabel(f"<div style='line-height: 80%;' align='right'>{'<br>'.join(map(str, electron_shells(e)))}</div>")
            shells.setStyleSheet(f"color: {TEXT}; background: transparent; font-size: 9px;")
            shells.setContentsMargins(0, 0, 0, 2)
            shells.setAttribute(Qt.WA_TransparentForMouseEvents)
            tile.addWidget(shells, 0, Qt.AlignRight | Qt.AlignTop)
            btn.clicked.connect(lambda _=False, e=e: self.show_element(e))
            grid.addWidget(btn, row, col)
            self.elements[e.symbol] = (btn, e)

        self.periodic_page = FitView()
        self.periodic_page.setScene(QGraphicsScene(self.periodic_page))
        self.periodic_page.scene().addWidget(table)
        self.periodic_page.setStyleSheet("background: transparent; border: none;")
        self.periodic_page.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.periodic_page.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.periodic_page.setRenderHint(QPainter.Antialiasing)
        self.periodic_page.setWindowTitle("Periodisk system")

        btn, e = self.elements["C"]
        btn.setChecked(True)
        self.show_element(e)
        self.stack.addWidget(self.periodic_page)

    def show_element(self, e):
        sup = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
        config = re.sub(r"([spdf])(\d*)", lambda m: m[1] + (m[2] or "1").translate(sup), e.electronic_configuration)
        rows = [
            ("Latinsk navn", LATIN_NAMES[e.atomic_number-1]),
            ("Atomnummer", e.atomic_number),
            ("Molarmasse", f"{element_mass(e)} g/mol"),
            ("Elektronegativitet", "–" if math.isnan(e.en_pauling) else str(e.en_pauling).replace(".", ",")),
            ("Elektronkonfiguration", config),
            ("Elektronskaller", ", ".join(map(str, electron_shells(e)))),
            ("Gruppe", "–" if math.isnan(e.group_id) else int(e.group_id)),
            ("Periode", e.period),
            ("Type", ELEMENT_SERIES[e.series_id][0]),
        ]
        self.element_info.setText(
            f"<span style='font-size: 30px; font-weight: bold;'>{e.symbol}</span>&nbsp;&nbsp;"
            f"<span style='font-size: 20px;'>{ELEMENT_NAMES[e.atomic_number - 1]}</span>"
            "<table cellspacing=1>" + "".join(f"<tr><td>{k}:&nbsp;&nbsp;</td><td><b>{v}</b></td></tr>" for k, v in rows) + "</table>"
        )

    def create_molecule_page(self):
        self.molecule_page = QWidget()
        layout = QVBoxLayout(self.molecule_page)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)

        bar = QWidget()
        bar.setStyleSheet(f"background-color: {SCROLL};")
        row = QHBoxLayout(bar)
        row.setContentsMargins(10,4,10,4)

        name_btn = QToolButton()
        name_btn.setText("Navn")
        name_btn.setToolTip("Navn")
        name_btn.setFocusPolicy(Qt.NoFocus)
        name_btn.setPopupMode(QToolButton.InstantPopup)
        name_menu = QMenu(name_btn)
        name_menu.setStyleSheet(menu_style)
        name_menu.addAction("Tegn ud fra navn…", self.name_to_structure)
        name_menu.addAction("Find navn", self.structure_to_name)
        name_btn.setMenu(name_menu)
        name_btn.setStyleSheet(tool_style)
        row.addWidget(name_btn)
        row.addStretch()
        layout.addWidget(bar)

        self.molecule_view = QWebEngineView()
        self.molecule_view.page().setBackgroundColor(QColor(BG))
        bridge = _KetcherBridge(self.molecule_view)
        bridge.smilesReady.connect(self.smiles_to_name)
        channel = QWebChannel(self.molecule_view.page())
        channel.registerObject("bridge", bridge)
        self.molecule_view.page().setWebChannel(channel)
        self.molecule_view.page().profile().downloadRequested.connect(self.save_molecule)
        self.molecule_view.loadFinished.connect(lambda ok: self.molecule_view.page().runJavaScript("document.documentElement.style.filter = 'invert(.75) hue-rotate(180deg)'"))
        self.molecule_view.load(QUrl.fromLocalFile(str(resource_path("Assets_Ketcher/index.html"))))
        layout.addWidget(self.molecule_view, stretch=1)

        self.stack.addWidget(self.molecule_page)


    def slide_to(self, page):
        current = self.stack.currentWidget()
        if page is current or self.slide_anim.state() == QParallelAnimationGroup.Running:
            return
        self.slide_target = page
        self.update_page_title(self.stack.indexOf(page))
        if not _settings.value("slide_animation", True, type=bool):
            self.slide_finished()
            return
        w = self.stack.width()
        d = 1 if self.stack.indexOf(page) > self.stack.currentIndex() else -1

        page.setGeometry(d*w, 0, w, self.stack.height())
        page.show()
        page.raise_()

        self.slide_anim.clear()
        for widget, start, end in [(current, 0, -d*w),(page, d*w,0)]:
            anim = QPropertyAnimation(widget, b"pos")
            anim.setDuration(200)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            anim.setStartValue(QPoint(start, 0))
            anim.setEndValue(QPoint(end, 0))
            self.slide_anim.addAnimation(anim)
        self.slide_anim.start()

    def slide_finished(self):
        self.stack.setCurrentWidget(self.slide_target)
        if self.slide_target is self.stack.widget(1):
            self.focus_interpreter()
        if self.slide_target is not self.history[self.history_index]:
            del self.history[self.history_index + 1:]
            self.history.append(self.slide_target)
            self.history_index += 1
        self.update_nav()

    def go_history(self, step):
        i = self.history_index + step
        if 0 <= i < len(self.history) and self.slide_anim.state() != QParallelAnimationGroup.Running:
            self.history_index = i
            self.slide_to(self.history[i])

    def update_nav(self):
        self.back_btn.setEnabled(self.history_index > 0)
        self.forward_btn.setEnabled(self.history_index < len(self.history) - 1)

    def open_panel(self, page, key):
        self.slide_to(page)
        page.show_panel(key)

    def open_menu(self):
        self.slide_to(self.stack.widget(0))

    def open_interpreter(self):
        self.slide_to(self.stack.widget(1))

    def save_regneark(self):
        view = self.interpreter_view
        path = view.property("path")
        if not path:
            return self.save_regneark_as()
        
        def write(data):
            try:
                text = json.dumps({"rows": json.loads(data)}, ensure_ascii=False, indent=2)
                Path(path).write_text(text, encoding="utf-8")
            except (OSError, TypeError, ValueError) as e:
                QMessageBox.warning(self, "Gem regneark", f"Filen kunne ikke gemmes:\n{e}")
                return
            view.page().runJavaScript(f"markSaved({json.dumps(data)})")

        view.page().runJavaScript("JSON.stringify(getSheet())", write)


    def save_regneark_as(self):
        path, _ = QFileDialog.getSaveFileName(self, "Gem regneark", self.tab_name(self.interpreter_tabs.currentIndex()) + ".crbn", "Regneark (*.crbn)")
        if not path:
            return
        index = self.tab_for_path(path)
        if index >= 0 and index != self.interpreter_tabs.currentIndex():
            QMessageBox.warning(self, "Gem regneark", f"{Path(path).name} er allerede åben i en anden fane.\nLuk den først, eller vælg et andet navn.")
            return
        self.set_tab_name(self.interpreter_view, Path(path).stem)
        self.interpreter_view.setProperty("path", path)
        self.save_regneark()

    def export_pdf(self):
        name = self.tab_name(self.interpreter_tabs.currentIndex())
        dialog = QInputDialog(self)
        dialog.setWindowTitle("Eksportér som PDF")
        dialog.setLabelText("Navn på forsiden (valgfrit):")
        dialog.setTextValue(_settings.value("pdf_creator", ""))
        dialog.setCancelButtonText("Annuller")
        dialog.setStyleSheet(dialog_style)
        point_cursor(dialog)
        if not dialog.exec(): return
        creator = dialog.textValue()
        path, _ = QFileDialog.getSaveFileName(self, "Eksportér som PDF", name + ".pdf", "PDF (*.pdf)")
        name = Path(path).stem
        if not path: return
        _settings.setValue("pdf_creator",creator)
        view = self.interpreter_view
        
        def write(data):
            view.page().setBackgroundColor(QColor(SCROLL))
            view.page().runJavaScript("refold()")
            try:
                if data.isEmpty():
                    raise OSError("PDF'en kunne ikke genereres")
                Path(path).write_bytes(data.data())
            except OSError as e:
                QMessageBox.warning(self, "Eksportér som PDF", f"Filen kunne ikke gemmes:\n{e}")
        layout = QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF(15, 15, 15, 15), QPageLayout.Millimeter)
        view.page().setBackgroundColor(Qt.white)
        view.page().runJavaScript(f"preparePrint({json.dumps(name)}, {json.dumps(creator)})", 0, lambda _: view.page().printToPdf(write, layout))
                   

    def open_periodic(self):
        self.slide_to(self.periodic_page)

    def open_molecule(self):
        self.slide_to(self.molecule_page)

    def name_to_structure(self):
        dialog = NameDialog(self)
        dialog.setWindowTitle("Tegn ud fra navn")
        dialog.setLabelText("Navn på engelsk, f.eks. acetic acid:")
        dialog.setCancelButtonText("Annuller")
        dialog.setStyleSheet(dialog_style)
        dialog.submitted.connect(lambda name: self.look_up_name(name, dialog))
        point_cursor(dialog)
        dialog.exec()

    def look_up_name(self, name, dialog):
        request = QNetworkRequest(QUrl(f"{PUBCHEM_URL}/name/property/SMILES/TXT"))
        request.setHeader(QNetworkRequest.ContentTypeHeader, "application/x-www-form-urlencoded")
        reply = self.network.post(request, b"name=" + bytes(QUrl.toPercentEncoding(name)))
        dialog.rejected.connect(reply.abort)

        def finished():
            if self.draw_smiles(reply):
                dialog.done(QDialog.Accepted)
            else:
                dialog.setLabelText("Ikke fundet. Prøv et andet navn på engelsk:")

        reply.finished.connect(finished)

    def draw_smiles(self, reply):
        lines = bytes(reply.readAll()).decode("utf-8", "replace").splitlines()
        found = reply.error() == QNetworkReply.NoError and bool(lines) and "<" not in lines[0]
        if found:
            self.molecule_view.page().runJavaScript(f'ketcher.setMolecule({json.dumps(lines[0])})')
        reply.deleteLater()
        return found

    def structure_to_name(self):
        self.molecule_view.page().runJavaScript("ketcher.getSmiles().then(s => bridge.setSmiles(s))")

    def save_molecule(self, download):
        path, _=QFileDialog.getSaveFileName(self, "Gem molekyle", os.path.join(download.downloadDirectory(), download.downloadFileName()))
        if not path:
            download.cancel()
            return
        download.setDownloadDirectory(os.path.dirname(path))
        download.setDownloadFileName(os.path.basename(path))
        download.accept()

    def smiles_to_name(self, smiles):
        if not smiles:
            return
        iupac_name = iupac.name(smiles)
        request = QNetworkRequest(QUrl(f"{PUBCHEM_URL}/smiles/property/Title/JSON"))
        request.setHeader(QNetworkRequest.ContentTypeHeader, "application/x-www-form-urlencoded")
        reply = self.network.post(request,b"smiles=" + bytes(QUrl.toPercentEncoding(smiles)))
        reply.finished.connect(lambda: self.show_name(reply, iupac_name))

    def show_name(self, reply, iupac_name):
        name = None
        if reply.error() == QNetworkReply.NoError:
            try:
                name = json.loads(bytes(reply.readAll()))["PropertyTable"]["Properties"][0].get("Title")
            except (ValueError, KeyError, IndexError, TypeError, AttributeError):
                pass
        reply.deleteLater()
        if name:
            name = iupac.en_to_da(name)
        msg = QMessageBox(self)
        msg.setWindowTitle("Navn")
        msg.setText(f"IUPAC-navn: {iupac_name or 'Kan ikke navngives endnu'}\nAlmindeligt navn: {name or 'Ikke fundet'}")
        msg.setIcon(QMessageBox.NoIcon)
        msg.setTextInteractionFlags(Qt.TextSelectableByMouse)
        msg.setStyleSheet(f"""
            QMessageBox {{ background-color: {BG}; }}
            QLabel {{ color: {BUTTON}; }}
            QPushButton {{ background-color: {BUTTON}; color: {TEXT}; padding: 6px 14px; border: none; border-radius: 8px; }}
            QPushButton:hover {{ background-color: {HOVER}; }}
        """)
        msg.addButton("OK", QMessageBox.AcceptRole)
        msg.exec()

    def open_kemi(self):
        self.slide_to(self.kemi_page)

    def open_fysik(self):
        self.slide_to(self.fysik_page)

    def open_biotek(self):
        self.slide_to(self.biotek_page)

    def open_settings(self):
        self.word_table.refresh()
        self.slide_to(self.settings_page)

    def open_regneark(self):
        path, _ = QFileDialog.getOpenFileName(self, "Åbn regneark", "", "Regneark (*.crbn)")
        if path:
            self.load_regneark(path)

    def load_regneark(self, path, view=None):
        index = self.tab_for_path(path)
        if view is None and index >= 0:
            self.interpreter_tabs.setCurrentIndex(index)
            self.open_interpreter()
            return
        try:
            rows = json.loads(Path(path).read_text(encoding="utf-8"))["rows"]
            if not isinstance(rows, list) or not all(isinstance(r, list) and 2 <= len(r) <= 5 and all(isinstance(x, str) for x in r) for r in rows):
                raise ValueError
        except(OSError, UnicodeError, ValueError, KeyError, TypeError, RecursionError):
            QMessageBox.warning(self, "Åbn regneark", "Filen kunne ikke åbnes. Den er måske beskadiget.")
            return
        current = self.interpreter_view
        if view is None and not current.property("path") and not current.property("dirty"):
            view = current
        view = view or self.new_interpreter_tab()
        self.set_tab_name(view, Path(path).stem)
        view.setProperty("path", path)
        if getattr(view, "loaded", False):
            view.page().runJavaScript(f"setSheet({json.dumps(rows)})")
        else:
            view.loadFinished.connect(lambda ok: view.page().runJavaScript(f"setSheet({json.dumps(rows)})"))
        self.open_interpreter()

    def tab_for_path(self, path):
        key = os.path.normcase(os.path.abspath(path))
        for i in range(self.interpreter_stack.count()):
            other = self.interpreter_stack.widget(i).property("path")
            if other and os.path.normcase(os.path.abspath(other)) == key:
                return i
        return -1
    
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.restore_window()

        elif event.key() == Qt.Key_F11:
            if not self.isFullScreen():
                self.showFullScreen()
            else:
                self.showMaximized()

    def restore_window(self):
        if self.isFullScreen():
            self.showNormal()

    def close_app(self):
        self.close()

    def closeEvent(self, event):
        views = [self.interpreter_stack.widget(i) for i in range(self.interpreter_stack.count())]
        dirty = [v for v in views if v.property("dirty")]
        if not self.close_confirmed and dirty:
            self.slide_to(self.stack.widget(1))
            self.interpreter_tabs.setCurrentIndex(self.interpreter_stack.indexOf(dirty[0]))
            names = ", ".join(self.tab_name(self.interpreter_stack.indexOf(v)) for v in dirty)
            if not self.ask_close("Luk Carbon", f"Vil du lukke Carbon?\n{names} er ikke gemt og ændringer vil gå tabt."):
                event.ignore()
                return
        for view in views:
            view.page().setWebChannel(None)
        _settings.sync()
        super().closeEvent(event)

def log_error(kind, value, tb):
    license_manager.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    text = "".join(traceback.format_exception(kind, value, tb))
    with open(license_manager.CONFIG_DIR / "fejl.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}\n{text}\n")

def report_error(kind, value, tb):
    log_error(kind, value, tb)
    QTimer.singleShot(0, lambda: QMessageBox.warning(None, "Carbon", f"Der skete en fejl:\n{value}"))

def preload(window, splash):
    pages = [window.interpreter_view.page(), window.definition_list.page()]
    scripts = ["typeof getSheet === 'function'", "typeof setDefinitions === 'function'"]
    names = ["regneark", "definitioner"]
    if resource_path("Assets_Ketcher/index.html").exists():
        pages.append(window.molecule_view.page())
        scripts.append("!!(window.ketcher && ketcher.editor)")
        names.append("molekyletegner")
    views = window.findChildren(MathInput) + window.findChildren(MathOutput)
    ready = [False] * len(pages)
    loop = QEventLoop()

    def poll():
        for i, (page, script) in enumerate(zip(pages, scripts)):
            if not ready[i]:
                page.runJavaScript(script, 0, lambda result, i=i: ready.__setitem__(i, bool(result)))
        done = sum(ready) + sum(v._loaded for v in views)
        splash.bar.setValue(int(55 + 45 * done / (len(ready) + len(views))))
        waiting = [name for name, r in zip(names, ready) if not r]
        splash.status("Indlæser " + " og ".join(waiting) if waiting else "Næsten færdig")
        if all(ready) and all(v._loaded for v in views):
            loop.quit()

    timer = QTimer()
    timer.timeout.connect(poll)
    timer.start(100)
    QTimer.singleShot(30000, loop.quit)
    loop.exec()
    timer.stop()

def main(app, splash):
    sys.excepthook = report_error
    threading.excepthook = lambda a: log_error(a.exc_type, a.exc_value, a.exc_traceback)
    if sys.platform == "win32" and getattr(sys, "frozen", False):
        register_crbn()

    license_manager.migrate_old_config()
    threading.Thread(target=quantity.update_unit_file, daemon=True).start()
    SKIP_LICENSE_CHECK = license_manager.start_check()

    if not SKIP_LICENSE_CHECK:
        splash.close()
        dialog = LicenseWindow()
        if dialog.exec() != QDialog.Accepted:
            sys.exit(0)
        splash.show()

    splash.status("Bygger GUI")
    window = MainWindow()
    app.window = window
    path = sys.argv[1] if len(sys.argv) > 1 else app.pending_file
    if path:
        window.load_regneark(path, window.interpreter_view)

    splash.progress(55)
    preload(window, splash)
    window.showMaximized()
    splash.finish(window)
    app.exec()