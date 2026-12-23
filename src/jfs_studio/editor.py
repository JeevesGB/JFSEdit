"""The text editor tab: highlighting and line numbers."""
from PyQt6.QtCore import Qt, QRegularExpression as RX, pyqtProperty, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPainter, QSyntaxHighlighter, QTextCharFormat, QTextFormat
from PyQt6.QtWidgets import QPlainTextEdit, QTextEdit, QWidget

from .formats import detect


def style(color, bold=False, italic=False):
    f = QTextCharFormat(); f.setForeground(QColor(color)); f.setFontItalic(italic)
    if bold: f.setFontWeight(QFont.Weight.Bold)
    return f

class Highlighter(QSyntaxHighlighter):
    RULES = [(r"^\s*[A-Za-z_]\w*", style("#0b3d91")), (r"(?<![\w.])-?\d+(\.\d+)?([eE][-+]?\d+)?(?![\w.])", style("#8a4b00")),
             (r"\b[\w\\/]+\.[A-Za-z]\w{1,5}\b", style("#6f2da8")), (r'"(\\.|[^"\\])*"', style("#0a6b2d")),
             (r"\[[A-Za-z_]\w*\]", style("#a31515", True)), (r"//.*$", style("#6a737d", italic=True))]
    def highlightBlock(self, text):
        for pattern, fmt in self.RULES:
            it = RX(pattern).globalMatch(text)
            while it.hasNext():
                m = it.next(); self.setFormat(m.capturedStart(), m.capturedLength(), fmt)

class Gutter(QWidget):
    def __init__(self, ed):
        super().__init__(ed); self.ed = ed; self._paper, self._ink = QColor("#eef0f3"), QColor("#6b7280")
    # a theme's .qss can set these with qproperty-paper and qproperty-ink
    @pyqtProperty(QColor)
    def paper(self): return self._paper
    @paper.setter
    def paper(self, c): self._paper = c; self.update()
    @pyqtProperty(QColor)
    def ink(self): return self._ink
    @ink.setter
    def ink(self, c): self._ink = c; self.update()
    def paintEvent(self, ev):
        p = QPainter(self); p.fillRect(ev.rect(), self._paper); p.setPen(self._ink)
        ed = self.ed; b = ed.firstVisibleBlock()
        while b.isValid():
            y = ed.blockBoundingGeometry(b).translated(ed.contentOffset()).top()
            if y > ev.rect().bottom(): break
            p.drawText(0, int(y), self.width() - 8, ed.fontMetrics().height(), Qt.AlignmentFlag.AlignRight, str(b.blockNumber() + 1))
            b = b.next()

class Editor(QPlainTextEdit):
    zoom = pyqtSignal(int)    # Ctrl+wheel: +1 or -1

    def __init__(self, name, data, size=11, wrap=False):
        super().__init__()
        self.name = name; self.kind, text = detect(data); self.crlf = "\r\n" in text and self.kind != "script"
        self.setPlainText(text.replace("\r\n", "\n")); self.setReadOnly(self.kind == "binary")
        if self.kind != "binary": self.hl = Highlighter(self.document())
        self.gutter = Gutter(self); self.set_size(size); self.set_wrap(wrap)
        self.blockCountChanged.connect(lambda _: self.fit_gutter())
        self.updateRequest.connect(lambda *_: self.gutter.update())
        self.cursorPositionChanged.connect(self.mark); self.mark()
    def mark(self):
        s = QTextEdit.ExtraSelection(); s.format.setBackground(QColor("#fff6cc"))
        s.format.setProperty(QTextFormat.Property.FullWidthSelection, True); s.cursor = self.textCursor(); s.cursor.clearSelection()
        self.setExtraSelections([s])
    def resizeEvent(self, ev):
        super().resizeEvent(ev); r = self.contentsRect(); self.gutter.setGeometry(r.left(), r.top(), self.gutter_width(), r.height())
    def set_size(self, size):
        f = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont); f.setPointSize(size)
        self.setFont(f); self.gutter.setFont(f); self.setTabStopDistance(4 * self.fontMetrics().horizontalAdvance(" "))
        self.fit_gutter()
    def set_wrap(self, on):
        mode = QPlainTextEdit.LineWrapMode
        self.setLineWrapMode(mode.WidgetWidth if on else mode.NoWrap); self.gutter.update()
    def gutter_width(self):
        return max(60, self.fontMetrics().horizontalAdvance("9" * len(str(self.blockCount()))) + 16)
    def fit_gutter(self):
        w, r = self.gutter_width(), self.contentsRect()
        self.setViewportMargins(w, 0, 0, 0); self.gutter.setGeometry(r.left(), r.top(), w, r.height())
    def wheelEvent(self, ev):
        if ev.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if ev.angleDelta().y(): self.zoom.emit(1 if ev.angleDelta().y() > 0 else -1)
            ev.accept()
        else: super().wheelEvent(ev)
    # Dropped files are left for the window to open, not pasted into the text as a path.
    def dragEnterEvent(self, ev):
        if ev.mimeData().hasUrls(): ev.ignore()
        else: super().dragEnterEvent(ev)
    def dragMoveEvent(self, ev):
        if ev.mimeData().hasUrls(): ev.ignore()
        else: super().dragMoveEvent(ev)
    def dropEvent(self, ev):
        if ev.mimeData().hasUrls(): ev.ignore()
        else: super().dropEvent(ev)
