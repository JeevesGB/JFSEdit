"""The text editor tab: highlighting and line numbers."""
from PyQt6.QtCore import Qt, QRegularExpression as RX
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
    def __init__(self, ed): super().__init__(ed); self.ed = ed
    def paintEvent(self, ev):
        p = QPainter(self); p.fillRect(ev.rect(), QColor("#eef0f3")); p.setPen(QColor("#6b7280"))
        ed = self.ed; b = ed.firstVisibleBlock()
        while b.isValid():
            y = ed.blockBoundingGeometry(b).translated(ed.contentOffset()).top()
            if y > ev.rect().bottom(): break
            p.drawText(0, int(y), self.width() - 8, ed.fontMetrics().height(), Qt.AlignmentFlag.AlignRight, str(b.blockNumber() + 1))
            b = b.next()

class Editor(QPlainTextEdit):
    def __init__(self, name, data):
        super().__init__()
        self.name = name; self.kind, text = detect(data); self.crlf = "\r\n" in text and self.kind != "script"
        f = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont); f.setPointSize(11); self.setFont(f)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap); self.setTabStopDistance(4 * self.fontMetrics().horizontalAdvance(" "))
        self.setPlainText(text.replace("\r\n", "\n")); self.setReadOnly(self.kind == "binary")
        if self.kind != "binary": self.hl = Highlighter(self.document())
        self.gutter = Gutter(self); self.setViewportMargins(60, 0, 0, 0)
        self.updateRequest.connect(lambda *_: self.gutter.update())
        self.cursorPositionChanged.connect(self.mark); self.mark()
    def mark(self):
        s = QTextEdit.ExtraSelection(); s.format.setBackground(QColor("#fff6cc"))
        s.format.setProperty(QTextFormat.Property.FullWidthSelection, True); s.cursor = self.textCursor(); s.cursor.clearSelection()
        self.setExtraSelections([s])
    def resizeEvent(self, ev):
        super().resizeEvent(ev); r = self.contentsRect(); self.gutter.setGeometry(r.left(), r.top(), 60, r.height())
