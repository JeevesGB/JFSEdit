"""Application start-up: icon, palette and main window."""
import base64, sys

from PyQt6.QtGui import QColor, QIcon, QPalette, QPixmap
from PyQt6.QtWidgets import QApplication

from .icon import ICON_PNG
from .window import Main


def main():
    if sys.platform == "win32":    # gives the taskbar our icon rather than Python's
        import ctypes; ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("JFSStudio")
    app = QApplication(sys.argv); app.setStyle("Fusion")
    icon = QPixmap(); icon.loadFromData(base64.b64decode(ICON_PNG)); app.setWindowIcon(QIcon(icon))
    p, R = QPalette(), QPalette.ColorRole
    for role, c in ((R.Window, "#f3f4f6"), (R.WindowText, "#111827"), (R.Base, "#ffffff"), (R.AlternateBase, "#f7f8fa"),
                    (R.Text, "#111827"), (R.Button, "#f3f4f6"), (R.ButtonText, "#111827"), (R.Highlight, "#2563a8"),
                    (R.HighlightedText, "#ffffff"), (R.PlaceholderText, "#6b7280"), (R.ToolTipBase, "#ffffff"), (R.ToolTipText, "#111827")):
        p.setColor(role, QColor(c))
    app.setPalette(p)     # explicit light palette, even when Windows is in dark mode
    w = Main(); w.show(); sys.exit(app.exec())
