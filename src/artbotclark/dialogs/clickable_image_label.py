from PyQt5.QtWidgets import QLabel
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt


class ClickableImageLabel(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.original_pixmap = None
        self.main_window = None
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet("border: 1px solid #ccc;")

    def set_original_pixmap(self, pixmap: QPixmap):
        self.original_pixmap = pixmap

    def mouseDoubleClickEvent(self, event):
        if self.main_window and self.original_pixmap:
            self.main_window.open_image_viewer(self)
