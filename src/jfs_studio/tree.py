"""The archive file list."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHeaderView, QTreeWidget


class FileTree(QTreeWidget):
    def __init__(self):
        super().__init__(); self.setHeaderLabels(["Name", "Contents", "Size"]); self.setAlternatingRowColors(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        h = self.header(); h.setStretchLastSection(False); h.setMinimumSectionSize(40); h.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        width, size = self.viewport().width(), self.fontMetrics().horizontalAdvance("000,000.0 KB") + 16
        wide = width >= 430; rest = max(width - size, 80); name = rest * 55 // 100 if wide else rest
        self.setColumnHidden(1, not wide); self.setColumnWidth(0, name); self.setColumnWidth(2, size)
        if wide: self.setColumnWidth(1, rest - name)
