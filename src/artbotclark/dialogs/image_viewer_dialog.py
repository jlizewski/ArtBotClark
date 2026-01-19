from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFileDialog
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt


class ImageViewerDialog(QDialog):
    def __init__(self, pixmap: QPixmap, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Image Viewer')
        self.pixmap = pixmap

        v = QVBoxLayout()
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        scaled = self.pixmap.scaled(800, 800, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.image_label.setPixmap(scaled)

        btns = QHBoxLayout()
        self.save_btn = QPushButton('Save Image')
        self.close_btn = QPushButton('Close')
        btns.addWidget(self.save_btn)
        btns.addWidget(self.close_btn)

        v.addWidget(self.image_label)
        v.addLayout(btns)
        self.setLayout(v)

        self.save_btn.clicked.connect(self.save_image)
        self.close_btn.clicked.connect(self.accept)

    def save_image(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Save Image', 'generated.png', 'PNG Image (*.png);;JPEG Image (*.jpg *.jpeg);;All Files (*)')
        if path:
            self.pixmap.save(path)
