from app_data_utils import save_app_data, load_app_data, get_user_data_dir
from key_encryption import encrypt_key_pin, decrypt_key_pin
from PyQt5.QtWidgets import QApplication, QMainWindow, QAction, QMenu, QPushButton, QVBoxLayout, QWidget, QDialog, QLabel, QLineEdit, QMessageBox, QTextEdit, QListWidget, QComboBox, QFileDialog, QSpinBox, QHBoxLayout, QScrollArea
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt
import sys
import base64
import os
from openai import OpenAI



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



class PinDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.pin = None
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Enter PIN')
        
        layout = QVBoxLayout()
        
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


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.current_profile = None
        self.decrypted_key = None
        self.selected_image_path = None
        self.initUI()
        self.load_last_profile()

    def initUI(self):
        self.setWindowTitle('ArtBot Clark')
        self.setGeometry(100, 100, 600, 800)
        
        # Central widget
        central_widget = QWidget()
        layout = QVBoxLayout()
        
        # Mode selector
        self.mode_label = QLabel('Mode:')
        self.mode_selector = QComboBox()
        self.mode_selector.addItems(['Image Generation', 'Image Variation', 'Image Editing'])
        self.mode_selector.currentTextChanged.connect(self.update_ui_for_mode)
        
        # Existing elements
        self.current_profile_label = QLabel("Current Profile: None")
        self.text_box = QTextEdit()
        self.text_box.setReadOnly(True)
        
        # New elements
        self.prompt_label = QLabel('Prompt:')
        self.prompt_text = QTextEdit()
        self.prompt_text.setMaximumHeight(100)
        
        self.select_image_button = QPushButton('Select Image')
        self.select_image_button.clicked.connect(self.select_image)
        self.image_preview = QLabel()
        self.image_preview.setFixedSize(200, 200)
        self.image_preview.setStyleSheet("border: 1px solid black;")
        
        self.model_label = QLabel('AI Model:')
        self.model_selector = QComboBox()
        self.model_selector.addItems(['gpt-4', 'gpt-3.5-turbo', 'dall-e-3', 'dall-e-2'])
        
        self.size_label = QLabel('Image Size (WxH):')
        size_layout = QHBoxLayout()
        self.width_input = QSpinBox()
        self.width_input.setRange(1, 4096)
        self.width_input.setValue(1024)
        self.x_label = QLabel('x')
        self.height_input = QSpinBox()
        self.height_input.setRange(1, 4096)
        self.height_input.setValue(1024)
        size_layout.addWidget(self.width_input)
        size_layout.addWidget(self.x_label)
        size_layout.addWidget(self.height_input)
        
        self.num_images_label = QLabel('Number of Images:')
        self.num_images_input = QSpinBox()
        self.num_images_input.setRange(1, 10)
        self.num_images_input.setValue(1)
        
        self.send_button = QPushButton('Send Prompt')
        self.send_button.clicked.connect(self.send_prompt)
        
        # Generated images display
        self.generated_images_label = QLabel('Generated Images:')
        self.scroll_area = QScrollArea()
        self.scroll_widget = QWidget()
        self.generated_images_layout = QVBoxLayout(self.scroll_widget)
        self.scroll_area.setWidget(self.scroll_widget)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setMaximumHeight(400)  # Limit height

        # Add to layout
        layout.addWidget(self.mode_label)
        layout.addWidget(self.mode_selector)
        layout.addWidget(self.current_profile_label)
        layout.addWidget(self.prompt_label)
        layout.addWidget(self.prompt_text)
        layout.addWidget(self.select_image_button)
        layout.addWidget(self.image_preview)
        layout.addWidget(self.model_label)
        layout.addWidget(self.model_selector)
        layout.addWidget(self.size_label)
        layout.addLayout(size_layout)
        layout.addWidget(self.num_images_label)
        layout.addWidget(self.num_images_input)
        layout.addWidget(self.send_button)
        layout.addWidget(self.generated_images_label)
        layout.addWidget(self.scroll_area)
        layout.addWidget(self.text_box)
        
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)
        
        # Menu bar
        menubar = self.menuBar()
        actions_menu = menubar.addMenu('Actions')
        
        add_profile_action = QAction('Add Profile', self)
        add_profile_action.triggered.connect(self.open_add_profile)
        actions_menu.addAction(add_profile_action)
        
        select_profile_action = QAction('Select Profile', self)
        select_profile_action.triggered.connect(self.select_profile)
        actions_menu.addAction(select_profile_action)
        
        remove_profile_action = QAction('Remove Profile', self)
        remove_profile_action.triggered.connect(self.remove_profile)
        actions_menu.addAction(remove_profile_action)
        
        # Update UI for default mode
        self.update_ui_for_mode()

    def update_ui_for_mode(self):
        mode = self.mode_selector.currentText()
        if mode == 'Image Generation':
            self.prompt_text.setEnabled(True)
            self.select_image_button.setEnabled(False)
            self.image_preview.setEnabled(False)
        elif mode == 'Image Variation':
            self.prompt_text.setEnabled(False)
            self.select_image_button.setEnabled(True)
            self.image_preview.setEnabled(True)
        elif mode == 'Image Editing':
            self.prompt_text.setEnabled(True)
            self.select_image_button.setEnabled(True)
            self.image_preview.setEnabled(True)

    def load_last_profile(self):
        try:
            data = load_app_data('json', 'last_profile.json')
            profile_name = data.get('name')
            if profile_name:
                # Load the profile data
                profile_data = load_app_data('json', f'{profile_name}.json')
                encrypted = profile_data['encrypted_key']
                # Prompt for PIN
                pin_dialog = PinDialog()
                if pin_dialog.exec_() == QDialog.Accepted:
                    pin = pin_dialog.pin
                    try:
                        self.decrypted_key = decrypt_key_pin(encrypted, pin)
                        self.current_profile = profile_name
                        self.current_profile_label.setText(f"Current Profile: {profile_name}")
                        self.log_message(f"Profile '{profile_name}' loaded and decrypted.")
                    except:
                        self.log_message("Incorrect PIN for last profile. Starting with no profile.")
                        self.current_profile = None
                        self.decrypted_key = None
                else:
                    self.log_message("PIN entry cancelled. Starting with no profile.")
                    self.current_profile = None
                    self.decrypted_key = None
        except:
            self.current_profile = None
            self.decrypted_key = None

    def log_message(self, msg):
        self.text_box.append(msg)

    def get_profiles(self):
        data_dir = get_user_data_dir()
        if not os.path.exists(data_dir):
            return []
        profiles = []
        for file in os.listdir(data_dir):
            if file.endswith('.json') and file != 'last_profile.json':
                try:
                    data = load_app_data('json', file)
                    if 'name' in data:
                        profiles.append(data['name'])
                except:
                    pass
        return profiles

    def open_add_profile(self):
        dialog = AddProfileDialog(self)
        dialog.exec_()

    def select_profile(self):
        profiles = self.get_profiles()
        if not profiles:
            self.log_message("No profiles found.")
            return
        dialog = SelectProfileDialog(profiles, self)
        if dialog.exec_() == QDialog.Accepted:
            selected_profile = dialog.selected_profile
            try:
                data = load_app_data('json', f'{selected_profile}.json')
                encrypted = data['encrypted_key']
                pin_dialog = PinDialog()
                if pin_dialog.exec_() == QDialog.Accepted:
                    pin = pin_dialog.pin
                    try:
                        decrypted_key = decrypt_key_pin(encrypted, pin)
                        self.current_profile = selected_profile
                        self.current_profile_label.setText(f"Current Profile: {selected_profile}")
                        self.decrypted_key = decrypted_key
                        # Save last profile
                        last_profile = {'name': selected_profile}
                        save_app_data(last_profile, 'json', 'last_profile.json')
                        self.log_message(f"Profile '{selected_profile}' selected. Decrypted key: {decrypted_key}")
                    except:
                        self.log_message("Incorrect PIN.")
                else:
                    self.log_message("PIN entry cancelled.")
            except:
                self.log_message("Error loading profile.")

    def remove_profile(self):
        profiles = self.get_profiles()
        if not profiles:
            self.log_message("No profiles found.")
            return
        dialog = SelectProfileDialog(profiles, self)
        if dialog.exec_() == QDialog.Accepted:
            selected_profile = dialog.selected_profile
            try:
                data = load_app_data('json', f'{selected_profile}.json')
                encrypted = data['encrypted_key']
                pin_dialog = PinDialog()
                if pin_dialog.exec_() == QDialog.Accepted:
                    pin = pin_dialog.pin
                    try:
                        decrypt_key_pin(encrypted, pin)  # Check PIN
                        data_dir = get_user_data_dir()
                        filepath = os.path.join(data_dir, f'{selected_profile}.json')
                        os.remove(filepath)
                        if selected_profile == self.current_profile:
                            self.current_profile = None
                            self.current_profile_label.setText("Current Profile: None")
                            self.decrypted_key = None
                            # Optionally remove last_profile if it was this one
                            try:
                                os.remove(os.path.join(data_dir, 'last_profile.json'))
                            except:
                                pass
                        self.log_message(f"Profile '{selected_profile}' removed.")
                    except:
                        self.log_message("Incorrect PIN.")
                else:
                    self.log_message("PIN entry cancelled.")
            except:
                self.log_message("Error loading profile.")

    def select_image(self):
        file_path, _ = QFileDialog.getOpenFileName(self, 'Select Image', '', 'Image Files (*.png *.jpg *.jpeg *.bmp *.gif)')
        if file_path:
            self.selected_image_path = file_path
            pixmap = QPixmap(file_path)
            self.image_preview.setPixmap(pixmap.scaled(200, 200, Qt.KeepAspectRatio))
            # Update size inputs to image size
            size = pixmap.size()
            self.width_input.setValue(size.width())
            self.height_input.setValue(size.height())
            self.log_message(f"Image selected: {file_path}, Size: {size.width()}x{size.height()}")
        else:
            self.selected_image_path = None
            self.image_preview.clear()
            self.log_message("Image selection cancelled.")

    def send_prompt(self):
        if not self.decrypted_key:
            self.log_message("No profile selected or decrypted.")
            return
        
        client = OpenAI(api_key=self.decrypted_key)

        prompt = self.prompt_text.toPlainText().strip()
        model = self.model_selector.currentText()
        image = self.selected_image_path
        width = self.width_input.value()
        height = self.height_input.value()
        num_images = self.num_images_input.value()
        if not prompt:
            self.log_message("Please enter a prompt.")
            return
        # Placeholder for API call
        size = f"{width}x{height}"
        self.log_message(f"Sending prompt: {prompt}, Model: {model}, Image: {image}, Size: {size}, Num Images: {num_images}")

        if self.mode_selector.currentText() == 'Image Generation':
            resp = client.images.generate(
                model=model,
                prompt=prompt,
                n=num_images,
                size=size
            )

            if len(resp.data) == 0:
                self.log_message("No images generated.")
                return

            urls = [img.url for img in resp.data]
            self.display_generated_images(urls)

        elif self.mode_selector.currentText() == 'Image Variation':
            if not image:
                self.log_message("Please select an image for variation.")
                return
            with open(image, "rb") as f:
                resp = client.images.create_variation(
                    model=model,
                    image=f,
                    n=num_images,
                    size=size
                )

                if len(resp.data) == 0:
                    self.log_message("No images generated.")
                    return

                urls = [img.url for img in resp.data]
                self.display_generated_images(urls)

        elif self.mode_selector.currentText() == 'Image Editing':
            if not image:
                self.log_message("Please select an image for editing.")
                return
            
            with open(image, "rb") as f:
                resp = client.images.create_edit(
                    model=model,
                    image=f,
                    prompt=prompt,
                    n=num_images,
                    size=size
                )

                if len(resp.data) == 0:
                    self.log_message("No images generated.")
                    return

                urls = [img.url for img in resp.data]
                self.display_generated_images(urls)
        

    def display_generated_images(self, urls):
        # Clear previous images
        for i in reversed(range(self.generated_images_layout.count())):
            widget = self.generated_images_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        import urllib.request
        for url in urls:
            try:
                with urllib.request.urlopen(url) as response:
                    data = response.read()
                pixmap = QPixmap()
                pixmap.loadFromData(data)
                label = QLabel()
                label.setPixmap(pixmap.scaled(200, 200, Qt.KeepAspectRatio))
                self.generated_images_layout.addWidget(label)
                self.log_message(f"Displayed image from {url}")
            except Exception as e:
                self.log_message(f"Failed to load image from {url}: {str(e)}")


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()