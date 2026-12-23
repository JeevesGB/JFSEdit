"""Find, replace and search-all controls, and the matching rules they share."""
import re

from PyQt6.QtCore import Qt, QRegularExpression as RX, pyqtSignal
from PyQt6.QtGui import QKeySequence, QShortcut, QTextCursor, QTextDocument
from PyQt6.QtWidgets import (QCheckBox, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPushButton, QToolButton,
                             QVBoxLayout, QWidget)


def pattern(text, word, escape=re.escape):
    p = escape(text)
    return rf"(?<!\w){p}(?!\w)" if word else p

def qt_regex(text, case, word):
    opts = RX.PatternOption.UseUnicodePropertiesOption
    if not case: opts |= RX.PatternOption.CaseInsensitiveOption
    return RX(pattern(text, word, RX.escape), opts)

def button(text, slot, tip=""):
    b = QPushButton(text); b.setToolTip(tip); b.setAutoDefault(False); b.clicked.connect(lambda _: slot()); return b

def close_button(slot):
    b = QToolButton(text="✕", autoRaise=True); b.setObjectName("close"); b.setToolTip("Close (Esc)"); b.clicked.connect(lambda _: slot()); return b


class FindBar(QWidget):
    """Sits above the editor tabs. `editor` returns the current editor or None."""
    changed = pyqtSignal()

    def __init__(self, editor):
        super().__init__(); self.editor = editor
        self.needle = QLineEdit(placeholderText="Find in this file"); self.new = QLineEdit(placeholderText="Replace with")
        for line in (self.needle, self.new): line.setAcceptDrops(False)    # lets a dropped archive reach the window
        self.case, self.word = QCheckBox("Match case"), QCheckBox("Whole word")
        self.status = QLabel(); self.status.setMinimumWidth(90)
        self.prev_button = button("Previous", lambda: self.find(True), "Shift+F3")
        self.next_button = button("Next", self.find, "F3")
        self.one_button = button("Replace", self.replace_one)
        self.all_button = button("Replace All", self.replace_all)
        grid = QGridLayout(self); grid.setContentsMargins(6, 6, 6, 4)
        for col, w in enumerate((self.needle, self.prev_button, self.next_button, self.case, self.word, self.status)):
            grid.addWidget(w, 0, col)
        grid.addWidget(self.new, 1, 0); grid.addWidget(self.one_button, 1, 1); grid.addWidget(self.all_button, 1, 2)
        grid.addWidget(close_button(self.close_bar), 0, 6); grid.setColumnStretch(0, 1)
        self.needle.textChanged.connect(lambda _: (self.status.clear(), self.refresh()))
        self.needle.returnPressed.connect(self.find); self.new.returnPressed.connect(self.replace_one)
        QShortcut(QKeySequence("Shift+Return"), self.needle, lambda: self.find(True), context=Qt.ShortcutContext.WidgetShortcut)
        self.refresh(); self.hide()

    def open(self, field=None):
        ed = self.editor()
        selected = ed.textCursor().selectedText() if ed else ""
        if selected and "\u2029" not in selected: self.needle.setText(selected)
        self.show(); field = field or self.needle; field.setFocus(); field.selectAll(); self.refresh()

    def close_bar(self):
        self.hide()
        if self.editor(): self.editor().setFocus()

    def refresh(self):
        ed, has_text = self.editor(), bool(self.needle.text())
        for b in (self.prev_button, self.next_button): b.setEnabled(bool(ed) and has_text)
        editable = bool(ed) and not ed.isReadOnly()
        self.new.setEnabled(editable)
        for b in (self.one_button, self.all_button): b.setEnabled(editable and has_text)
        self.changed.emit()

    def regex(self): return qt_regex(self.needle.text(), self.case.isChecked(), self.word.isChecked())

    def flags(self):    # Qt ignores case in document searches unless this flag is set, whatever the pattern says
        return QTextDocument.FindFlag.FindCaseSensitively if self.case.isChecked() else QTextDocument.FindFlag(0)

    def find(self, backward=False):
        ed = self.editor()
        if not ed or not self.needle.text(): return
        flags = self.flags()
        if backward: flags |= QTextDocument.FindFlag.FindBackward
        rx, doc = self.regex(), ed.document()
        hit = doc.find(rx, ed.textCursor(), flags); wrapped = hit.isNull()
        if wrapped:
            start = QTextCursor(doc)
            if backward: start.movePosition(QTextCursor.MoveOperation.End)
            hit = doc.find(rx, start, flags)
        if hit.isNull(): self.status.setText("No matches"); return
        ed.setTextCursor(hit); ed.centerCursor(); self.status.setText("Wrapped" if wrapped else "")

    def replace_one(self):
        ed = self.editor()
        if not ed or ed.isReadOnly() or not self.needle.text(): return
        c = ed.textCursor()
        if c.hasSelection():
            hit = ed.document().find(self.regex(), c.selectionStart(), self.flags())
            if not hit.isNull() and (hit.selectionStart(), hit.selectionEnd()) == (c.selectionStart(), c.selectionEnd()):
                c.insertText(self.new.text()); ed.setTextCursor(c)
        self.find()

    def replace_all(self):
        ed = self.editor()
        if not ed or ed.isReadOnly() or not self.needle.text(): return
        rx, doc, n = self.regex(), ed.document(), 0
        edit = QTextCursor(doc); edit.beginEditBlock()    # one Ctrl+Z undoes the lot
        hit = doc.find(rx, 0, self.flags())
        while not hit.isNull():
            edit.setPosition(hit.selectionStart()); edit.setPosition(hit.selectionEnd(), QTextCursor.MoveMode.KeepAnchor)
            edit.insertText(self.new.text()); n += 1
            hit = doc.find(rx, edit.position(), self.flags())
        edit.endEditBlock()
        self.status.setText(f"{n:,} replaced")


class SearchPanel(QWidget):
    """Search All Files: the search box and its results."""
    def __init__(self, run):
        super().__init__()
        self.needle = QLineEdit(placeholderText="Search all files"); self.needle.setAcceptDrops(False)
        self.case, self.word = QCheckBox("Match case"), QCheckBox("Whole word")
        self.button = button("Search All", run); self.count = QLabel()
        self.results = QListWidget()
        row = QHBoxLayout()
        row.addWidget(self.needle, 1)
        for w in (self.button, self.case, self.word, self.count, close_button(self.hide)): row.addWidget(w)
        box = QVBoxLayout(self); box.setContentsMargins(6, 4, 6, 6); box.addLayout(row); box.addWidget(self.results)
        self.needle.returnPressed.connect(run); self.needle.textChanged.connect(lambda t: self.button.setEnabled(bool(t)))
        self.button.setEnabled(False); self.hide()

    def open(self, selected=""):
        if selected and "\u2029" not in selected: self.needle.setText(selected)
        self.show(); self.needle.setFocus(); self.needle.selectAll()

    def clear(self):
        self.results.clear(); self.count.clear()

    def matcher(self):
        flags = 0 if self.case.isChecked() else re.IGNORECASE
        return re.compile(pattern(self.needle.text(), self.word.isChecked()), flags).search
