from PyQt5.QtWidgets import QDialog, QListWidget, QPushButton, QVBoxLayout, QMessageBox


class SelectProfileDialog(QDialog):
    def __init__(self, profiles, parent=None):
        super().__init__(parent)
        self.profiles = profiles
        self.selected_profile = None
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Select Profile')

        layout = QVBoxLayout()

        self.list_widget = QListWidget()
        for p in self.profiles:
            self.list_widget.addItem(p)

        self.select_button = QPushButton('Select')
        self.select_button.clicked.connect(self.select_profile)

        layout.addWidget(self.list_widget)
        layout.addWidget(self.select_button)

        self.setLayout(layout)

    def select_profile(self):
        current = self.list_widget.currentItem()
        if current:
            self.selected_profile = current.text()
            self.accept()
        else:
            QMessageBox.warning(self, 'Error', 'Please select a profile.')