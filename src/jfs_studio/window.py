"""The main window."""
import os, re

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QTextCursor
from PyQt6.QtWidgets import (QApplication, QFileDialog, QInputDialog, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
                             QMessageBox, QProgressDialog, QSplitter, QStyle, QTabWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from .editor import Editor
from .formats import detect, encode
from .names import builtin_names, name_table
from .sources import Archive, Folder
from .tree import FileTree


class Main(QMainWindow):
    def __init__(self):
        super().__init__(); self.src = None; self.names = builtin_names()
        self.setWindowTitle("JFS Editor"); self.resize(1280, 800)
        bar = self.addToolBar("Main"); bar.setMovable(False)
        for menu, items in (("&File", [("Open Archive", "Ctrl+O", self.open_archive), ("Open Folder", "Ctrl+Shift+O", self.open_folder),
                ("Load Name List", "", self.load_names), ("Save", "Ctrl+S", self.save), ("Export File", "Ctrl+E", self.export)]),
                ("&Search", [("Find Next", "F3", self.find), ("Replace All", "Ctrl+H", self.replace), ("Search All Files", "Ctrl+Shift+F", self.search_all),
                             ("Go to Line", "Ctrl+G", self.goto)])):
            m = self.menuBar().addMenu(menu)
            for label, key, fn in items:
                a = QAction(label, self); a.setShortcut(key); a.triggered.connect(lambda _, fn=fn: self.safe(fn)); m.addAction(a); bar.addAction(a)
        self.needle = QLineEdit(placeholderText="Find / search text"); self.needle.setMaximumWidth(260)
        self.needle.returnPressed.connect(self.find); bar.addWidget(self.needle)
        self.filter = QLineEdit(placeholderText="Filter by name or contents"); self.filter.textChanged.connect(self.apply_filter)
        self.tree = FileTree()
        self.tree.itemActivated.connect(lambda it, _: self.safe(lambda: self.open_file(it.data(0, Qt.ItemDataRole.UserRole))))
        left = QWidget(); box = QVBoxLayout(left); box.setContentsMargins(6, 6, 0, 6); box.addWidget(self.filter); box.addWidget(self.tree)
        self.tabs = QTabWidget(tabsClosable=True, documentMode=True, movable=True); self.tabs.tabCloseRequested.connect(self.close_tab)
        self.results = QListWidget(); self.results.hide()
        self.results.itemActivated.connect(lambda it: self.open_file(*it.data(Qt.ItemDataRole.UserRole)))
        right = QSplitter(Qt.Orientation.Vertical); right.addWidget(self.tabs); right.addWidget(self.results); right.setSizes([600, 180])
        split = QSplitter(); split.addWidget(left); split.addWidget(right); split.setSizes([440, 840]); split.setStretchFactor(1, 1); split.setChildrenCollapsible(False); left.setMinimumWidth(260); self.setCentralWidget(split)
        self.statusBar().showMessage("Open a .jfs archive or an extracted folder.")

    def safe(self, fn):
        try: fn()
        except Exception as e: QMessageBox.critical(self, "JFS Studio", str(e))
    def editor(self): return self.tabs.currentWidget()
    def dirty(self): return [self.tabs.widget(i) for i in range(self.tabs.count()) if self.tabs.widget(i).document().isModified()]
    def confirm(self, what):
        return QMessageBox.question(self, "Unsaved changes", what) == QMessageBox.StandardButton.Yes
    def closeEvent(self, ev):
        if self.dirty() and not self.confirm("Discard unsaved changes and exit?"): ev.ignore()

    def read_names(self, path):
        with open(path, encoding="latin-1") as f:
            self.names.update(name_table(f))    # an external list adds to or overrides the built-in one
    def load_names(self):
        p = QFileDialog.getOpenFileName(self, "FileNames.list", "", "Name list (*.list);;All (*)")[0]
        if p:
            self.read_names(p)
            if isinstance(self.src, Archive): self.set_source(Archive(self.src.path, self.names))
    def open_archive(self):
        p = QFileDialog.getOpenFileName(self, "Open archive", "", "JFS archive (*.jfs)")[0]
        if not p: return
        for c in (os.path.join(os.path.dirname(p), x) for x in ("FileNames.list", "Projects/FileNames.list")):
            if os.path.exists(c): self.read_names(c)
        self.set_source(Archive(p, self.names))
    def open_folder(self):
        p = QFileDialog.getExistingDirectory(self, "Open extracted folder")
        if p: self.set_source(Folder(p))
    def set_source(self, src):
        if self.dirty() and not self.confirm("Discard unsaved changes?"): return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self.src = src; self.tabs.clear(); self.tree.clear(); self.results.hide(); nodes = {}
            folder_icon, file_icon = (self.style().standardIcon(i) for i in (QStyle.StandardPixmap.SP_DirIcon, QStyle.StandardPixmap.SP_FileIcon))
            folders_first = lambda n: [(i == n.count("/"), p.lower()) for i, p in enumerate(n.split("/"))]
            for name in sorted(src.files, key=folders_first):
                parts = name.split("/"); parent = self.tree.invisibleRootItem()
                for i in range(1, len(parts)):
                    key = "/".join(parts[:i])
                    if key not in nodes:
                        nodes[key] = QTreeWidgetItem(parent, [parts[i-1]]); nodes[key].setIcon(0, folder_icon)
                        nodes[key].setTextAlignment(2, Qt.AlignmentFlag.AlignRight)
                    parent = nodes[key]
                hint = ""
                if "__Unknown" in name and src.size(name) < 300_000:
                    kind, text = detect(src.read(name))
                    hint = "binary" if kind == "binary" else " ".join(text[:200].split())[:60]
                size = src.size(name)
                it = QTreeWidgetItem(parent, [parts[-1], hint, f"{size/1024:,.1f} KB"]); it.setData(0, Qt.ItemDataRole.UserRole, name)
                it.setTextAlignment(2, Qt.AlignmentFlag.AlignRight)
                it.setIcon(0, file_icon); it.setToolTip(0, name); it.setToolTip(1, hint)
            for node in nodes.values():
                node.setText(2, f"{node.childCount():,} item{'s' * (node.childCount() != 1)}")
            self.setWindowTitle(f"JFS Studio - {src.path}"); self.statusBar().showMessage(f"{len(src.files):,} files")
        finally: QApplication.restoreOverrideCursor()
    def apply_filter(self, text):
        t = text.lower()
        def walk(it):
            kids = [walk(it.child(i)) for i in range(it.childCount())]
            show = any(kids) if kids else t in (it.data(0, Qt.ItemDataRole.UserRole) or "").lower() + " " + it.text(1).lower()
            it.setHidden(not show); it.setExpanded(bool(t) and show); return show
        for i in range(self.tree.topLevelItemCount()): walk(self.tree.topLevelItem(i))

    def open_file(self, name, line=None):
        if not name: return
        ed = next((self.tabs.widget(i) for i in range(self.tabs.count()) if self.tabs.widget(i).name == name), None)
        if not ed:
            ed = Editor(name, self.src.read(name)); self.tabs.addTab(ed, name.split("/")[-1])
            ed.modificationChanged.connect(lambda m, ed=ed: self.tabs.setTabText(self.tabs.indexOf(ed), ed.name.split("/")[-1] + (" *" if m else "")))
        self.tabs.setCurrentWidget(ed); self.statusBar().showMessage(f"{name}  |  {ed.kind}")
        if line: ed.setTextCursor(QTextCursor(ed.document().findBlockByNumber(line - 1))); ed.centerCursor()
    def close_tab(self, i):
        if not self.tabs.widget(i).document().isModified() or self.confirm("Discard changes to this file?"): self.tabs.removeTab(i)
    def save(self):
        ed = self.editor()
        if not ed or ed.kind == "binary" or not ed.document().isModified(): return
        self.src.write(ed.name, encode(ed.kind, ed.toPlainText(), ed.crlf))
        ed.document().setModified(False); self.statusBar().showMessage(f"Saved {ed.name} (original kept as .bak)")
    def export(self):
        ed = self.editor()
        if not ed: return
        p = QFileDialog.getSaveFileName(self, "Export (saved version)", ed.name.split("/")[-1])[0]
        if p:
            with open(p, "wb") as f: f.write(self.src.read(ed.name))

    def find(self):
        ed, t = self.editor(), self.needle.text()
        if ed and t and not ed.find(t):
            ed.moveCursor(QTextCursor.MoveOperation.Start); ed.find(t)
    def replace(self):
        ed, t = self.editor(), self.needle.text()
        if not ed or not t or ed.isReadOnly(): return
        new, ok = QInputDialog.getText(self, "Replace All", f"Replace '{t}' with:")
        if ok:
            text, n = re.subn(re.escape(t), lambda _: new, ed.toPlainText(), flags=re.I)
            c = ed.textCursor(); c.select(QTextCursor.SelectionType.Document); c.insertText(text)
            self.statusBar().showMessage(f"{n} replaced")
    def goto(self):
        ed = self.editor()
        if ed:
            n, ok = QInputDialog.getInt(self, "Go to Line", "Line:", 1, 1, ed.blockCount())
            if ok: self.open_file(ed.name, n)
    def search_all(self):
        t = self.needle.text().lower()
        if not t or not self.src: return
        self.results.clear(); self.results.show()
        dlg = QProgressDialog("Searching...", "Stop", 0, len(self.src.files), self); dlg.setWindowModality(Qt.WindowModality.WindowModal)
        for i, name in enumerate(self.src.files):
            dlg.setValue(i)
            if dlg.wasCanceled() or self.results.count() >= 2000: break
            if self.src.size(name) > 2_000_000: continue
            kind, text = detect(self.src.read(name))
            if kind == "binary": continue
            for n, line in enumerate(text.split("\n"), 1):
                if t in line.lower():
                    it = QListWidgetItem(f"{name}:{n}    {line.strip()[:120]}"); it.setData(Qt.ItemDataRole.UserRole, (name, n)); self.results.addItem(it)
        dlg.setValue(len(self.src.files)); self.statusBar().showMessage(f"{self.results.count()} matches")
