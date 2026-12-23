"""Themes: a base Qt style, a palette, a font and a .qss file from the themes folder."""
import os

from PyQt6.QtCore import QSettings
from PyQt6.QtGui import QColor, QFont, QPalette
from PyQt6.QtWidgets import QApplication

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "themes")
DEFAULT = "xp"
# name: (menu label, Qt style, font, window, button, highlight, disabled text, .qss file)
THEMES = {
    "xp":     ("Windows XP", "Windows", "Tahoma", "#ece9d8", "#ece9d8", "#316ac5", "#a1a192", "xp.qss"),
    "98":     ("Windows 98", "Windows", "Microsoft Sans Serif", "#c0c0c0", "#c0c0c0", "#000080", "#808080", "win98.qss"),
    "modern": ("Modern", "Fusion", "", "#f3f4f6", "#f3f4f6", "#2563a8", "#a0a6b0", ""),
}

def saved():
    name = QSettings("JFSStudio", "JFSStudio").value("theme", DEFAULT)
    return name if name in THEMES else DEFAULT

def apply(name, remember=False):
    app = QApplication.instance()
    if app.property("systemFont") is None: app.setProperty("systemFont", app.font())
    _, base, family, window, button, highlight, disabled, sheet = THEMES[name]
    app.setStyleSheet(""); app.setStyle(base)
    p, R = QPalette(QColor(button), QColor(window)), QPalette.ColorRole    # the constructor derives the bevel colours
    for role, c in ((R.Window, window), (R.Button, button), (R.WindowText, "#000000"), (R.Text, "#000000"),
                    (R.ButtonText, "#000000"), (R.Base, "#ffffff"), (R.AlternateBase, "#ffffff" if family else "#f7f8fa"),
                    (R.Highlight, highlight), (R.HighlightedText, "#ffffff"), (R.PlaceholderText, "#6b6b6b"),
                    (R.ToolTipBase, "#ffffe1"), (R.ToolTipText, "#000000")):
        p.setColor(role, QColor(c))
    for role in (R.WindowText, R.Text, R.ButtonText):
        p.setColor(QPalette.ColorGroup.Disabled, role, QColor(disabled))
    app.setPalette(p)
    font = QFont(app.property("systemFont"))    # set here, not in the .qss, so editor zoom keeps working
    if family: font.setFamilies([family, "Tahoma", "Arial"]); font.setPointSize(8)
    app.setFont(font)
    if sheet:
        with open(os.path.join(FOLDER, sheet), encoding="utf-8") as f:
            app.setStyleSheet(f.read().replace("@DIR@", FOLDER.replace("\\", "/")))
    if remember: QSettings("JFSStudio", "JFSStudio").setValue("theme", name)
