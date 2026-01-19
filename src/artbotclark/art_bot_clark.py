from PyQt5.QtWidgets import QApplication, QMainWindow, QAction, QPushButton, QVBoxLayout, QWidget, QDialog, QLabel, QTextEdit, QComboBox, QFileDialog, QSpinBox, QHBoxLayout, QScrollArea, QLineEdit, QGroupBox, QSizePolicy
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt
import sys
import base64
import os

from openai import OpenAI, BadRequestError, OpenAIError

from artbotclark.utils.app_data_utils import save_app_data, load_app_data, get_user_data_dir
from artbotclark.utils.key_encryption import encrypt_key_pin, decrypt_key_pin

from artbotclark.dialogs.select_profile_dialog import SelectProfileDialog
from artbotclark.dialogs.pin_dialog import PinDialog
from artbotclark.dialogs.add_profile_dialog import AddProfileDialog
from artbotclark.dialogs.clickable_image_label import ClickableImageLabel
from artbotclark.dialogs.image_viewer_dialog import ImageViewerDialog


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.current_profile = None
        self.decrypted_key = None
        self.selected_image_path = None
        self.initUI()
        self.load_default_image()
        self.load_last_profile()

    def initUI(self):
        self.setWindowTitle('ArtBot Clark')
        self.setGeometry(100, 100, 600, 800)
        
        # Central widget
        central_widget = QWidget()
        main_layout = QVBoxLayout()
        
        # Mode selector
        self.mode_label = QLabel('Mode:')
        self.mode_selector = QComboBox()
        self.mode_selector.addItems(['Image Variation', 'Image Editing'])
        self.mode_selector.currentTextChanged.connect(self.update_ui_for_mode)
        
        # Existing elements
        self.current_profile_label = QLabel("Current Profile: None")
        self.text_box = QTextEdit()
        self.text_box.setReadOnly(True)
        self.text_box.setMaximumHeight(60)  # ~3 lines tall, still scrollable

        # New elements
        self.prompt_label = QLabel('Prompt:')
        self.prompt_text = QTextEdit()
        self.prompt_text.setMaximumHeight(100)
        
        self.select_image_button = QPushButton('Select Image')
        self.select_image_button.clicked.connect(self.select_image)
        self.image_preview = QLabel()
        self.image_preview.setMinimumSize(150, 150)
        self.image_preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.image_preview.setStyleSheet("border: 1px solid black;")
        self.image_path_display = QLineEdit()
        self.image_path_display.setReadOnly(True)
        self.image_path_display.setPlaceholderText('No image selected')
        self.image_path_display.setMinimumWidth(260)
        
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

        # Prompt group (left)
        prompt_group = QGroupBox('Prompt')
        prompt_layout = QVBoxLayout()
        prompt_layout.setSpacing(6)
        prompt_layout.setContentsMargins(8, 8, 8, 8)
        prompt_layout.addWidget(self.mode_label, 0)
        prompt_layout.addWidget(self.mode_selector, 0)
        prompt_layout.addWidget(self.current_profile_label, 0)
        prompt_layout.addWidget(self.prompt_label, 0)
        prompt_layout.addWidget(self.prompt_text, 0)
        prompt_layout.addWidget(self.select_image_button, 0)
        prompt_layout.addWidget(self.image_preview, 1)
        prompt_layout.addWidget(self.image_path_display, 0)
        prompt_layout.addWidget(self.model_label, 0)
        prompt_layout.addWidget(self.model_selector, 0)
        prompt_layout.addWidget(self.size_label, 0)
        prompt_layout.addLayout(size_layout, 0)
        prompt_layout.addWidget(self.num_images_label, 0)
        prompt_layout.addWidget(self.num_images_input, 0)
        prompt_layout.addWidget(self.send_button, 0)
        prompt_group.setLayout(prompt_layout)

        # Generated images group (right)
        images_group = QGroupBox('Generated Images')
        images_layout = QVBoxLayout()
        images_layout.addWidget(self.generated_images_label)
        images_layout.addWidget(self.scroll_area)
        self.save_all_button = QPushButton('Save All Images')
        self.save_all_button.clicked.connect(self.save_all_images)
        images_layout.addWidget(self.save_all_button)
        images_group.setLayout(images_layout)

        top_row = QHBoxLayout()
        top_row.setSpacing(10)
        top_row.addWidget(prompt_group, 0)
        top_row.addWidget(images_group, 1)

        main_layout.addLayout(top_row)
        main_layout.addWidget(self.text_box)

        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)
        
        # Menu bar
        menubar = self.menuBar()
        actions_menu = menubar.addMenu('Profile')
        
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
        if mode == 'Image Variation':
            self.prompt_text.setEnabled(False)
            self.select_image_button.setEnabled(True)
            self.image_preview.setEnabled(True)
            # Enforce model requirement for Image Variation
            self.model_selector.clear()
            self.model_selector.addItems(['dall-e-2'])
            self.model_selector.setCurrentIndex(0)
            self.model_selector.setEnabled(False)
        elif mode == 'Image Editing':
            self.prompt_text.setEnabled(True)
            self.select_image_button.setEnabled(True)
            self.image_preview.setEnabled(True)
            # Restrict to Image Editing models
            self.model_selector.clear()
            self.model_selector.addItems(['gpt-image-1', 'gpt-image-1-mini', 'gpt-image-1.5', 'dall-e-2'])
            self.model_selector.setEnabled(True)

    def load_last_profile(self):
        try:
            data = load_app_data('json', 'last_profile.json')
            profile_name = data.get('name')
            if profile_name:
                # Load the profile data
                profile_data = load_app_data('json', f'{profile_name}.json')
                encrypted = profile_data['encrypted_key']
                # Prompt for PIN
                pin_dialog = PinDialog(profile_name)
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

    def validate_image_variation_rules(self, image_path: str, model: str) -> bool:
        # Enforce model is 'dall-e-2'
        if model != 'dall-e-2':
            self.log_message("Image Variation requires model 'dall-e-2'. Setting model accordingly.")
            idx = self.model_selector.findText('dall-e-2')
            if idx != -1:
                self.model_selector.setCurrentIndex(idx)
            model = 'dall-e-2'

        # Must be PNG format
        _, ext = os.path.splitext(image_path.lower())
        if ext != '.png':
            self.log_message("Image Variation requires a PNG image.")
            return False

        # Must be under 4MB
        try:
            size_bytes = os.path.getsize(image_path)
        except Exception:
            self.log_message("Unable to read image file size.")
            return False
        if size_bytes > 4 * 1024 * 1024:
            self.log_message("Image Variation requires image under 4MB.")
            return False

        # Must be square
        pixmap = QPixmap(image_path)
        if pixmap.isNull():
            self.log_message("Failed to load image for validation.")
            return False
        sz = pixmap.size()
        if sz.width() != sz.height():
            self.log_message("Image Variation requires a square image (width==height).")
            return False

        # Optionally ensure size inputs match image dims
        self.width_input.setValue(sz.width())
        self.height_input.setValue(sz.height())
        return True

    def validate_image_editing_rules(self, image_path: str, model: str) -> bool:
        # If model is dall-e-2, apply same rules as variation
        if model == 'dall-e-2':
            return self.validate_image_variation_rules(image_path, model)
        
        # For gpt-image models: PNG, JPG, WEBP only, under 50 MB
        _, ext = os.path.splitext(image_path.lower())
        if ext not in ['.png', '.jpg', '.jpeg', '.webp']:
            self.log_message("Image Editing requires a PNG, JPG, or WEBP image.")
            return False

        # Must be under 50MB
        try:
            size_bytes = os.path.getsize(image_path)
        except Exception:
            self.log_message("Unable to read image file size.")
            return False
        if size_bytes > 50 * 1024 * 1024:
            self.log_message("Image Editing requires image under 50MB.")
            return False

        # Sync size inputs with actual image
        pixmap = QPixmap(image_path)
        if not pixmap.isNull():
            sz = pixmap.size()
            self.width_input.setValue(sz.width())
            self.height_input.setValue(sz.height())
        
        return True

    def load_default_image(self):
        # Handle both development and bundled scenarios
        if getattr(sys, 'frozen', False):
            # Running as bundled executable
            base_path = sys._MEIPASS
        else:
            # Running from source
            base_path = os.path.dirname(os.path.dirname(__file__))
    
        default_image_path = os.path.join(base_path, 'resources', 'banana_clark_square.png')
        if os.path.exists(default_image_path):
            self.selected_image_path = default_image_path
            pixmap = QPixmap(default_image_path)
            target_size = self.image_preview.size()
            if target_size.width() == 0 or target_size.height() == 0:
                target_size = self.image_preview.minimumSize()
            self.image_preview.setPixmap(pixmap.scaled(target_size, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self.image_path_display.setText(default_image_path)
            # Update size inputs to image size
            size = pixmap.size()
            self.width_input.setValue(size.width())
            self.height_input.setValue(size.height())
            self.log_message(f"Default image loaded: {default_image_path}, Size: {size.width()}x{size.height()}")
        else:
            self.image_path_display.clear()
            self.log_message("Default image not found.")

    def open_image_viewer(self, label: 'ClickableImageLabel'):
        dlg = ImageViewerDialog(label.original_pixmap, self)
        dlg.exec_()

    def rescale_generated_images(self):
        # Rescale all generated image labels to the current viewport width
        target_w = self.scroll_area.viewport().width()
        if target_w <= 0:
            target_w = 400
        for i in range(self.generated_images_layout.count()):
            w = self.generated_images_layout.itemAt(i).widget()
            if isinstance(w, ClickableImageLabel) and w.original_pixmap:
                w.setPixmap(w.original_pixmap.scaled(target_w, target_w, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.rescale_generated_images()

    def save_all_images(self):
        directory = QFileDialog.getExistingDirectory(self, 'Select Directory to Save Images')
        if not directory:
            return
        count = 0
        for i in range(self.generated_images_layout.count()):
            w = self.generated_images_layout.itemAt(i).widget()
            if isinstance(w, ClickableImageLabel) and w.original_pixmap:
                count += 1
                path = os.path.join(directory, f'generated_{count:03d}.png')
                w.original_pixmap.save(path)
        self.log_message(f"Saved {count} images to {directory}")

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
                pin_dialog = PinDialog(selected_profile)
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
                    self.log_message("PIN entry cancelled. No profile loaded.")
                    self.current_profile = None
                    self.current_profile_label.setText("Current Profile: None")
                    self.decrypted_key = None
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
                data_dir = get_user_data_dir()
                filepath = os.path.join(data_dir, f'{selected_profile}.json')
                if os.path.exists(filepath):
                    os.remove(filepath)
                if selected_profile == self.current_profile:
                    self.current_profile = None
                    self.current_profile_label.setText("Current Profile: None")
                    self.decrypted_key = None
                    # Remove last_profile reference if it was this one
                    try:
                        os.remove(os.path.join(data_dir, 'last_profile.json'))
                    except:
                        pass
                self.log_message(f"Profile '{selected_profile}' removed.")
            except:
                self.log_message("Error loading profile.")

    def select_image(self):
        file_path, _ = QFileDialog.getOpenFileName(self, 'Select Image', '', 'Image Files (*.png *.jpg *.jpeg *.bmp *.gif)')
        if file_path:
            self.selected_image_path = file_path
            pixmap = QPixmap(file_path)
            target_size = self.image_preview.size()
            if target_size.width() == 0 or target_size.height() == 0:
                target_size = self.image_preview.minimumSize()
            self.image_preview.setPixmap(pixmap.scaled(target_size, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self.image_path_display.setText(file_path)
            # Update size inputs to image size
            size = pixmap.size()
            self.width_input.setValue(size.width())
            self.height_input.setValue(size.height())
            self.log_message(f"Image selected: {file_path}, Size: {size.width()}x{size.height()}")
            # If we already have generated images, rescale them to new viewport width
            self.rescale_generated_images()
        else:
            self.selected_image_path = None
            self.image_preview.clear()
            self.image_path_display.clear()
            self.log_message("Image selection cancelled.")

    def send_prompt(self):
        if not self.decrypted_key:
            self.log_message("No profile selected or decrypted.")
            return
        
        client = OpenAI(api_key=self.decrypted_key)

        mode = self.mode_selector.currentText()
        prompt = self.prompt_text.toPlainText().strip()
        model = self.model_selector.currentText()
        image = self.selected_image_path
        width = self.width_input.value()
        height = self.height_input.value()
        num_images = self.num_images_input.value()
        size = f"{width}x{height}"

        if not prompt and mode != 'Image Variation':
            self.log_message("Please enter a prompt.")
            return
        
        self.log_message(f"Sending prompt: {prompt}, Model: {model}, Image: {image}, Size: {size}, Num Images: {num_images}")

        try:
            if self.mode_selector.currentText() == 'Image Variation':
                if not image:
                    self.log_message("Please select an image for variation.")
                    return
                # Validate rules for Image Variation
                if not self.validate_image_variation_rules(image, model):
                    return
                with open(image, "rb") as f:
                    resp = client.images.create_variation(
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
                
                # Validate rules for Image Editing
                if not self.validate_image_editing_rules(image, model):
                    return
                
                with open(image, "rb") as f:
                    resp = client.images.edit(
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

        except BadRequestError as e:
            self.log_message(f"Bad request error: {e}")
            
        except OpenAIError as e:
            self.log_message(f"OpenAI error: {e}")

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
                label = ClickableImageLabel()
                label.main_window = self
                label.set_original_pixmap(pixmap)
                # Scale to viewport width while preserving aspect ratio
                target_w = self.scroll_area.viewport().width()
                if target_w <= 0:
                    target_w = 400
                label.setPixmap(pixmap.scaled(target_w, target_w, Qt.KeepAspectRatio, Qt.SmoothTransformation))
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