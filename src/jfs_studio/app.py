"""Application start-up: icon, palette and main window."""
import base64, sys

from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import QApplication

from . import theme
from .icon import ICON_PNG
from .window import Main


def main():
    if sys.platform == "win32":    # gives the taskbar our icon rather than Python's
        import ctypes; ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("JFSStudio")
    app = QApplication(sys.argv)
    icon = QPixmap(); icon.loadFromData(base64.b64decode(ICON_PNG)); app.setWindowIcon(QIcon(icon))
    theme.apply(theme.saved())     # each theme sets its own light palette, even when Windows is in dark mode
    w = Main(); w.show(); sys.exit(app.exec())
