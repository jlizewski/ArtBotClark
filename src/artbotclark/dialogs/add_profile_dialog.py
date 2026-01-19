from PyQt5.QtWidgets import QDialog, QLabel, QLineEdit, QPushButton, QVBoxLayout, QMessageBox

from artbotclark.utils.app_data_utils import save_app_data
from artbotclark.utils.key_encryption import encrypt_key_pin

from .pin_dialog import PinDialog


class AddProfileDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.main_window = parent
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Add OpenAI Key Profile')

        layout = QVBoxLayout()

        self.name_label = QLabel('Profile Name:')
        self.name_input = QLineEdit()

        self.key_label = QLabel('OpenAI Key:')
        self.key_input = QLineEdit()
        self.key_input.setEchoMode(QLineEdit.Password)

        self.save_button = QPushButton('Save Profile')
        self.save_button.clicked.connect(self.save_profile)

        layout.addWidget(self.name_label)
        layout.addWidget(self.name_input)
        layout.addWidget(self.key_label)
        layout.addWidget(self.key_input)
        layout.addWidget(self.save_button)

        self.setLayout(layout)

    def save_profile(self):
        name = self.name_input.text().strip()
        key = self.key_input.text().strip()

        if not name or not key:
            QMessageBox.warning(self, 'Error', 'Please fill in all fields.')
            return

        # Open PIN dialog
        pin_dialog = PinDialog()
        if pin_dialog.exec_() == QDialog.Accepted:
            pin = pin_dialog.pin

            # Encrypt the key with PIN
            encrypted_b64 = encrypt_key_pin(key, pin)

            # Create profile dict
            profile = {
                'name': name,
                'encrypted_key': encrypted_b64,
            }

            # Save to JSON file
            filename = f'{name}.json'
            save_app_data(profile, 'json', filename)

            self.main_window.log_message(f'Profile "{name}" saved successfully.')

            # Clear fields
            self.name_input.clear()
            self.key_input.clear()
        else:
            self.main_window.log_message('Profile saving cancelled.')