"""Main window for the Poster Splitter tool.

Lets the user import an image, position/resize/rotate it over a grid of
standard 8.5" x 11" printer sheets, and export each sheet as a pixel-exact
image so the printed pages can be assembled edge to edge into the original
image.
"""

import os

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QBrush, QColor, QImage, QPainter, QPainterPath, QPen, QPixmap
from PyQt5.QtWidgets import (
    QAction,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QGraphicsLineItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsView,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from artbotclark.poster_splitter.resizable_image_item import ResizableImageItem

LETTER_WIDTH_IN = 8.5
LETTER_HEIGHT_IN = 11.0
INITIAL_VIEW_SCALE = 60  # on-screen pixels per inch (display only, not export)


class ZoomableGraphicsView(QGraphicsView):
    """A QGraphicsView with mouse-wheel zoom, anchored under the cursor."""

    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setDragMode(QGraphicsView.NoDrag)

    def wheelEvent(self, event):
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self.scale(factor, factor)


class PosterSplitterWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.image_item = None
        self.image_path = None
        self._grid_items = []
        self.scene = QGraphicsScene(self)
        self.init_ui()
        self.rebuild_grid()

    # ------------------------------------------------------------------ UI
    def init_ui(self):
        self.setWindowTitle("ArtBot Clark - Poster Splitter")
        self.setGeometry(100, 100, 1200, 800)

        menubar = self.menuBar()
        file_menu = menubar.addMenu("File")
        open_action = QAction("Open Image...", self)
        open_action.triggered.connect(self.open_image)
        file_menu.addAction(open_action)
        export_action = QAction("Slice && Export...", self)
        export_action.triggered.connect(self.slice_and_export)
        file_menu.addAction(export_action)
        file_menu.addSeparator()
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        self.view = ZoomableGraphicsView(self.scene)

        controls = self._build_controls()

        right_layout = QVBoxLayout()
        fit_view_button = QPushButton("Fit View")
        fit_view_button.clicked.connect(self.fit_view)
        right_layout.addWidget(fit_view_button, 0)
        right_layout.addWidget(self.view, 1)

        top_row = QHBoxLayout()
        top_row.addWidget(controls, 0)
        top_row.addLayout(right_layout, 1)

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumHeight(90)

        main_layout = QVBoxLayout()
        main_layout.addLayout(top_row, 1)
        main_layout.addWidget(self.log_box, 0)

        central = QWidget()
        central.setLayout(main_layout)
        self.setCentralWidget(central)

    def _build_controls(self):
        panel = QWidget()
        panel.setMaximumWidth(320)
        layout = QVBoxLayout()

        # Grid & paper group
        grid_group = QGroupBox("Paper Grid")
        grid_layout = QVBoxLayout()

        self.open_button = QPushButton("Import Image...")
        self.open_button.clicked.connect(self.open_image)
        grid_layout.addWidget(self.open_button)

        rows_cols_layout = QHBoxLayout()
        self.cols_spin = QSpinBox()
        self.cols_spin.setRange(1, 50)
        self.cols_spin.setValue(3)
        self.rows_spin = QSpinBox()
        self.rows_spin.setRange(1, 50)
        self.rows_spin.setValue(3)
        rows_cols_layout.addWidget(QLabel("Cols:"))
        rows_cols_layout.addWidget(self.cols_spin)
        rows_cols_layout.addWidget(QLabel("Rows:"))
        rows_cols_layout.addWidget(self.rows_spin)
        grid_layout.addLayout(rows_cols_layout)

        self.orientation_combo = QComboBox()
        self.orientation_combo.addItems(["Portrait", "Landscape"])
        orientation_layout = QHBoxLayout()
        orientation_layout.addWidget(QLabel("Page Orientation:"))
        orientation_layout.addWidget(self.orientation_combo)
        grid_layout.addLayout(orientation_layout)

        self.dpi_spin = QSpinBox()
        self.dpi_spin.setRange(72, 1200)
        self.dpi_spin.setValue(300)
        self.dpi_spin.setSingleStep(25)
        dpi_layout = QHBoxLayout()
        dpi_layout.addWidget(QLabel("Export DPI:"))
        dpi_layout.addWidget(self.dpi_spin)
        grid_layout.addLayout(dpi_layout)

        grid_group.setLayout(grid_layout)
        layout.addWidget(grid_group)

        # Image transform group
        image_group = QGroupBox("Image Placement (inches)")
        image_layout = QVBoxLayout()

        self.center_x_spin = self._make_spin(-200, 200, 3)
        self.center_y_spin = self._make_spin(-200, 200, 3)
        cxy_layout = QHBoxLayout()
        cxy_layout.addWidget(QLabel("Center X:"))
        cxy_layout.addWidget(self.center_x_spin)
        cxy_layout.addWidget(QLabel("Y:"))
        cxy_layout.addWidget(self.center_y_spin)
        image_layout.addLayout(cxy_layout)

        self.width_spin = self._make_spin(0.25, 500, 3)
        self.height_spin = self._make_spin(0.25, 500, 3)
        wh_layout = QHBoxLayout()
        wh_layout.addWidget(QLabel("Width:"))
        wh_layout.addWidget(self.width_spin)
        wh_layout.addWidget(QLabel("Height:"))
        wh_layout.addWidget(self.height_spin)
        image_layout.addLayout(wh_layout)

        self.aspect_lock_checkbox = QCheckBox("Lock Aspect Ratio")
        self.aspect_lock_checkbox.setChecked(True)
        self.aspect_lock_checkbox.toggled.connect(self.on_aspect_lock_toggled)
        image_layout.addWidget(self.aspect_lock_checkbox)

        self.rotation_spin = self._make_spin(-3600, 3600, 1)
        rot_layout = QHBoxLayout()
        rot_layout.addWidget(QLabel("Rotation (deg):"))
        rot_layout.addWidget(self.rotation_spin)
        image_layout.addLayout(rot_layout)

        rotate_buttons_layout = QHBoxLayout()
        rotate_ccw = QPushButton("Rotate -90")
        rotate_ccw.clicked.connect(lambda: self._nudge_rotation(-90))
        rotate_cw = QPushButton("Rotate +90")
        rotate_cw.clicked.connect(lambda: self._nudge_rotation(90))
        rotate_buttons_layout.addWidget(rotate_ccw)
        rotate_buttons_layout.addWidget(rotate_cw)
        image_layout.addLayout(rotate_buttons_layout)

        action_buttons_layout = QHBoxLayout()
        center_button = QPushButton("Center in Grid")
        center_button.clicked.connect(self.center_image)
        fit_button = QPushButton("Fit to Grid")
        fit_button.clicked.connect(self.fit_image_to_grid)
        action_buttons_layout.addWidget(center_button)
        action_buttons_layout.addWidget(fit_button)
        image_layout.addLayout(action_buttons_layout)

        image_group.setLayout(image_layout)
        layout.addWidget(image_group)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        layout.addWidget(self.status_label)

        layout.addStretch(1)

        self.export_button = QPushButton("Slice && Export")
        self.export_button.clicked.connect(self.slice_and_export)
        layout.addWidget(self.export_button)

        panel.setLayout(layout)

        self.cols_spin.valueChanged.connect(self.rebuild_grid)
        self.rows_spin.valueChanged.connect(self.rebuild_grid)
        self.orientation_combo.currentTextChanged.connect(self.rebuild_grid)
        self.dpi_spin.valueChanged.connect(self.update_status_label)
        self.center_x_spin.valueChanged.connect(self.apply_controls_to_item)
        self.center_y_spin.valueChanged.connect(self.apply_controls_to_item)
        self.width_spin.valueChanged.connect(self.on_width_changed)
        self.height_spin.valueChanged.connect(self.on_height_changed)
        self.rotation_spin.valueChanged.connect(self.apply_controls_to_item)

        return panel

    @staticmethod
    def _make_spin(minimum, maximum, decimals):
        spin = QDoubleSpinBox()
        spin.setRange(minimum, maximum)
        spin.setDecimals(decimals)
        spin.setSingleStep(0.1 if decimals >= 2 else 1.0)
        return spin

    # --------------------------------------------------------------- grid
    def page_size_in(self):
        if self.orientation_combo.currentText() == "Landscape":
            return LETTER_HEIGHT_IN, LETTER_WIDTH_IN
        return LETTER_WIDTH_IN, LETTER_HEIGHT_IN

    def grid_size_in(self):
        page_w, page_h = self.page_size_in()
        return self.cols_spin.value() * page_w, self.rows_spin.value() * page_h

    def rebuild_grid(self):
        for item in self._grid_items:
            self.scene.removeItem(item)
        self._grid_items = []

        rows = self.rows_spin.value()
        cols = self.cols_spin.value()
        page_w, page_h = self.page_size_in()

        checker_colors = (QColor(255, 255, 255), QColor(232, 232, 238))
        for r in range(rows):
            for c in range(cols):
                rect_item = QGraphicsRectItem(c * page_w, r * page_h, page_w, page_h)
                rect_item.setBrush(QBrush(checker_colors[(r + c) % 2]))
                rect_item.setPen(QPen(Qt.NoPen))
                rect_item.setZValue(-10)
                self.scene.addItem(rect_item)
                self._grid_items.append(rect_item)

        cut_pen = QPen(QColor(200, 40, 40))
        cut_pen.setCosmetic(True)
        cut_pen.setStyle(Qt.DashLine)
        for c in range(cols + 1):
            line = QGraphicsLineItem(c * page_w, 0, c * page_w, rows * page_h)
            line.setPen(cut_pen)
            line.setZValue(-5)
            self.scene.addItem(line)
            self._grid_items.append(line)
        for r in range(rows + 1):
            line = QGraphicsLineItem(0, r * page_h, cols * page_w, r * page_h)
            line.setPen(cut_pen)
            line.setZValue(-5)
            self.scene.addItem(line)
            self._grid_items.append(line)

        border_pen = QPen(QColor(20, 20, 20))
        border_pen.setCosmetic(True)
        border_pen.setWidth(2)
        border = QGraphicsRectItem(0, 0, cols * page_w, rows * page_h)
        border.setPen(border_pen)
        border.setBrush(QBrush(Qt.NoBrush))
        border.setZValue(-4)
        self.scene.addItem(border)
        self._grid_items.append(border)

        self.scene.setSceneRect(-4, -4, cols * page_w + 8, rows * page_h + 8)
        self.update_status_label()

    def fit_view(self):
        self.view.fitInView(QRectF(0, 0, *self.grid_size_in()), Qt.KeepAspectRatio)

    # -------------------------------------------------------------- image
    def open_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Image", "", "Image Files (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp)"
        )
        if not path:
            return
        pixmap = QPixmap(path)
        if pixmap.isNull():
            QMessageBox.warning(self, "Error", f"Could not load image:\n{path}")
            return

        if self.image_item is not None:
            self.scene.removeItem(self.image_item)
            self.image_item = None

        grid_w, grid_h = self.grid_size_in()
        px_w, px_h = pixmap.width(), pixmap.height()
        scale = min(grid_w / px_w, grid_h / px_h)
        width_in, height_in = px_w * scale, px_h * scale

        item = ResizableImageItem(pixmap, width_in, height_in)
        item.setZValue(10)
        self.scene.addItem(item)
        item.set_center_in(QPointF(grid_w / 2.0, grid_h / 2.0))
        item.geometryChanged.connect(self.sync_controls_from_item)

        self.image_item = item
        self.image_path = path

        self.aspect_lock_checkbox.setChecked(True)
        item.set_aspect_locked(True)
        item.setSelected(True)

        self.sync_controls_from_item()
        self.fit_view()
        self.log(f"Loaded image: {os.path.basename(path)} ({px_w}x{px_h}px)")

    def on_aspect_lock_toggled(self, checked):
        if self.image_item:
            self.image_item.set_aspect_locked(checked)

    def on_width_changed(self, value):
        if self.aspect_lock_checkbox.isChecked() and self.image_item:
            w, h = self.image_item.size_in()
            if w > 0:
                new_h = value * (h / w)
                self.height_spin.blockSignals(True)
                self.height_spin.setValue(new_h)
                self.height_spin.blockSignals(False)
        self.apply_controls_to_item()

    def on_height_changed(self, value):
        if self.aspect_lock_checkbox.isChecked() and self.image_item:
            w, h = self.image_item.size_in()
            if h > 0:
                new_w = value * (w / h)
                self.width_spin.blockSignals(True)
                self.width_spin.setValue(new_w)
                self.width_spin.blockSignals(False)
        self.apply_controls_to_item()

    def _nudge_rotation(self, delta):
        self.rotation_spin.setValue((self.rotation_spin.value() + delta) % 360)

    def apply_controls_to_item(self):
        if not self.image_item:
            return
        # Read every target value up front: applying one setter can trigger the
        # item's geometryChanged signal, which re-syncs these spin boxes from
        # the item's (still stale) state and would otherwise clobber the
        # values read afterwards.
        width, height = self.width_spin.value(), self.height_spin.value()
        center_x, center_y = self.center_x_spin.value(), self.center_y_spin.value()
        rotation = self.rotation_spin.value()

        self.image_item.set_size_in(width, height, keep_center=True)
        self.image_item.set_center_in(QPointF(center_x, center_y))
        self.image_item.set_rotation_deg(rotation)
        self.update_status_label()

    def sync_controls_from_item(self):
        if not self.image_item:
            return
        spins = (
            self.center_x_spin,
            self.center_y_spin,
            self.width_spin,
            self.height_spin,
            self.rotation_spin,
        )
        for spin in spins:
            spin.blockSignals(True)
        center = self.image_item.center_in()
        w, h = self.image_item.size_in()
        self.center_x_spin.setValue(center.x())
        self.center_y_spin.setValue(center.y())
        self.width_spin.setValue(w)
        self.height_spin.setValue(h)
        self.rotation_spin.setValue(self.image_item.rotation())
        for spin in spins:
            spin.blockSignals(False)
        self.update_status_label()

    def center_image(self):
        if not self.image_item:
            return
        grid_w, grid_h = self.grid_size_in()
        self.center_x_spin.setValue(grid_w / 2.0)
        self.center_y_spin.setValue(grid_h / 2.0)

    def fit_image_to_grid(self):
        if not self.image_item:
            return
        grid_w, grid_h = self.grid_size_in()
        self.aspect_lock_checkbox.setChecked(False)
        self.rotation_spin.setValue(0)
        self.width_spin.setValue(grid_w)
        self.height_spin.setValue(grid_h)
        self.center_x_spin.setValue(grid_w / 2.0)
        self.center_y_spin.setValue(grid_h / 2.0)

    # ------------------------------------------------------------- status
    def update_status_label(self):
        rows, cols = self.rows_spin.value(), self.cols_spin.value()
        page_w, page_h = self.page_size_in()
        grid_w, grid_h = cols * page_w, rows * page_h
        dpi = self.dpi_spin.value()
        page_px_w, page_px_h = round(page_w * dpi), round(page_h * dpi)

        text = (
            f"Grid: {cols} x {rows} sheets ({self.orientation_combo.currentText()} Letter)\n"
            f"Full size: {grid_w:.2f}\" x {grid_h:.2f}\"\n"
            f"Export DPI: {dpi}  ->  {page_px_w} x {page_px_h} px per sheet"
        )
        if self.image_item:
            w, h = self.image_item.size_in()
            text += f"\nImage: {w:.2f}\" x {h:.2f}\" at {self.image_item.rotation():.1f} deg"
            img_rect = self.image_item.image_polygon_scene().boundingRect()
            if not QRectF(0, 0, grid_w, grid_h).contains(img_rect):
                text += "\n⚠ Image extends beyond the grid; those areas will not be printed."
        self.status_label.setText(text)

    def log(self, message):
        self.log_box.append(message)

    # ------------------------------------------------------------- export
    def slice_and_export(self):
        if not self.image_item:
            QMessageBox.warning(self, "No Image", "Import an image before exporting.")
            return

        out_dir = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if not out_dir:
            return

        rows, cols = self.rows_spin.value(), self.cols_spin.value()
        page_w, page_h = self.page_size_in()
        dpi = self.dpi_spin.value()
        page_px_w, page_px_h = round(page_w * dpi), round(page_h * dpi)
        base_name = (
            os.path.splitext(os.path.basename(self.image_path))[0] if self.image_path else "poster"
        )

        self.scene.clearSelection()
        for item in self._grid_items:
            item.setVisible(False)

        image_path = QPainterPath()
        image_path.addPolygon(self.image_item.image_polygon_scene())

        exported = 0
        try:
            for r in range(rows):
                for c in range(cols):
                    cell_rect = QRectF(c * page_w, r * page_h, page_w, page_h)
                    if not image_path.intersects(cell_rect):
                        continue
                    page_image = QImage(page_px_w, page_px_h, QImage.Format_ARGB32)
                    page_image.fill(Qt.white)
                    painter = QPainter(page_image)
                    painter.setRenderHint(QPainter.Antialiasing)
                    painter.setRenderHint(QPainter.SmoothPixmapTransform)
                    self.scene.render(
                        painter, QRectF(0, 0, page_px_w, page_px_h), cell_rect, Qt.IgnoreAspectRatio
                    )
                    painter.end()
                    filename = f"{base_name}_row{r + 1:02d}_col{c + 1:02d}.png"
                    page_image.save(os.path.join(out_dir, filename), "PNG")
                    exported += 1
        finally:
            for item in self._grid_items:
                item.setVisible(True)

        self._export_assembly_guide(out_dir, base_name)

        self.log(
            f"Exported {exported} page(s) to {out_dir} at {dpi} DPI "
            f"({page_px_w}x{page_px_h}px each)."
        )
        QMessageBox.information(
            self, "Export Complete", f"Exported {exported} page(s) to:\n{out_dir}"
        )

    def _export_assembly_guide(self, out_dir, base_name):
        rows, cols = self.rows_spin.value(), self.cols_spin.value()
        grid_w, grid_h = self.grid_size_in()

        guide_scale = 60
        px_w = max(1, round(grid_w * guide_scale))
        px_h = max(1, round(grid_h * guide_scale))
        max_dim = 2200
        if max(px_w, px_h) > max_dim:
            factor = max_dim / max(px_w, px_h)
            px_w = max(1, round(px_w * factor))
            px_h = max(1, round(px_h * factor))

        guide_image = QImage(px_w, px_h, QImage.Format_ARGB32)
        guide_image.fill(Qt.white)
        painter = QPainter(guide_image)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        self.scene.render(
            painter, QRectF(0, 0, px_w, px_h), QRectF(0, 0, grid_w, grid_h), Qt.KeepAspectRatio
        )

        painter.setPen(QPen(QColor(20, 20, 20)))
        font = painter.font()
        font.setPointSize(max(8, px_w // 120))
        painter.setFont(font)
        cell_px_w, cell_px_h = px_w / cols, px_h / rows
        for r in range(rows):
            for c in range(cols):
                label_pos = QPointF(c * cell_px_w + 4, r * cell_px_h + 14)
                painter.drawText(label_pos, f"R{r + 1}C{c + 1}")
        painter.end()

        guide_image.save(os.path.join(out_dir, f"{base_name}_assembly_guide.png"), "PNG")
