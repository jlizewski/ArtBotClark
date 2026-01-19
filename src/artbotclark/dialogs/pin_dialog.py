from PyQt5.QtWidgets import QDialog, QLabel, QLineEdit, QPushButton, QVBoxLayout, QMessageBox


class PinDialog(QDialog):
    def __init__(self, profile_name=None):
        super().__init__()
        self.pin = None
        self.profile_name = profile_name
        self.initUI()

    def initUI(self):
        if self.profile_name:
            title = f'Enter PIN for {self.profile_name}'
        else:
            title = 'Enter PIN'
        self.setWindowTitle(title)

        layout = QVBoxLayout()

        if self.profile_name:
            self.profile_label = QLabel(f'Profile: {self.profile_name}')
            layout.addWidget(self.profile_label)

        self.pin_label = QLabel('Enter PIN:')
        self.pin_input = QLineEdit()
        self.pin_input.setEchoMode(QLineEdit.Password)

        self.ok_button = QPushButton('OK')
        self.ok_button.clicked.connect(self.accept_pin)

        layout.addWidget(self.pin_label)
        layout.addWidget(self.pin_input)
        layout.addWidget(self.ok_button)

        self.setLayout(layout)

    def accept_pin(self):
        pin = self.pin_input.text().strip()
        if not pin:
            QMessageBox.warning(self, 'Error', 'Please enter a PIN.')
            return
        self.pin = pin
        self.accept()