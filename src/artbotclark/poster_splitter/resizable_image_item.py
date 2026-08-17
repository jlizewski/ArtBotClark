"""A movable, resizable, rotatable image item used on the paper grid canvas.

All geometry (position, width, height) is expressed in scene units where
1 scene unit == 1 inch, so the item's size always corresponds exactly to
real-world print dimensions.
"""

import math

from PyQt5.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen, QPixmap
from PyQt5.QtWidgets import QGraphicsItem, QGraphicsObject

HANDLE_SIZE_IN = 0.16
ROTATE_HANDLE_GAP_IN = 0.35
MIN_SIZE_IN = 0.25

_CORNER_HANDLES = ("tl", "tr", "bl", "br")
_OPPOSITE = {"tl": "br", "tr": "bl", "bl": "tr", "br": "tl"}


def _corner_point(name, w, h):
    x = w if "r" in name else 0.0
    y = h if "b" in name else 0.0
    return QPointF(x, y)


def _rotate_vec(point, cos_a, sin_a):
    return QPointF(point.x() * cos_a - point.y() * sin_a, point.x() * sin_a + point.y() * cos_a)


class ResizableImageItem(QGraphicsObject):
    """An image that can be dragged, resized from its corners, and rotated."""

    geometryChanged = pyqtSignal()

    def __init__(self, pixmap: QPixmap, width_in: float, height_in: float, parent=None):
        super().__init__(parent)
        self._pixmap = pixmap
        self._width = max(MIN_SIZE_IN, width_in)
        self._height = max(MIN_SIZE_IN, height_in)
        self._aspect_locked = True
        self._active_handle = None
        self._anchor_scene = QPointF()
        self._start_w = self._width
        self._start_h = self._height
        self._rotate_start_angle = 0.0
        self._rotate_start_pointer_angle = 0.0

        self.setFlags(
            QGraphicsItem.ItemIsMovable
            | QGraphicsItem.ItemIsSelectable
            | QGraphicsItem.ItemSendsGeometryChanges
        )
        self.setTransformOriginPoint(self._width / 2.0, self._height / 2.0)

    # --- geometry helpers ----------------------------------------------
    def set_aspect_locked(self, locked: bool):
        self._aspect_locked = locked

    def aspect_locked(self) -> bool:
        return self._aspect_locked

    def size_in(self):
        return self._width, self._height

    def center_in(self) -> QPointF:
        return self.pos() + self.transformOriginPoint()

    def set_center_in(self, center: QPointF):
        self.setPos(center - self.transformOriginPoint())
        self.geometryChanged.emit()

    def set_size_in(self, width_in: float, height_in: float, keep_center: bool = True):
        width_in = max(MIN_SIZE_IN, width_in)
        height_in = max(MIN_SIZE_IN, height_in)
        center = self.center_in() if keep_center else None
        self.prepareGeometryChange()
        self._width, self._height = width_in, height_in
        new_origin = QPointF(width_in / 2.0, height_in / 2.0)
        self.setTransformOriginPoint(new_origin)
        if keep_center and center is not None:
            self.setPos(center - new_origin)
        self.update()
        self.geometryChanged.emit()

    def set_rotation_deg(self, angle: float):
        self.setRotation(angle % 360.0)
        self.geometryChanged.emit()

    def image_polygon_scene(self):
        """The image's actual (rotated) rectangle mapped into scene coordinates."""
        return self.mapToScene(QRectF(0, 0, self._width, self._height))

    # --- QGraphicsItem interface ----------------------------------------
    def boundingRect(self) -> QRectF:
        pad = HANDLE_SIZE_IN + ROTATE_HANDLE_GAP_IN
        return QRectF(-pad, -pad, self._width + 2 * pad, self._height + 2 * pad)

    def shape(self) -> QPainterPath:
        path = QPainterPath()
        path.addRect(0, 0, self._width, self._height)
        return path

    def contains(self, point: QPointF) -> bool:
        if QRectF(0, 0, self._width, self._height).contains(point):
            return True
        if self.isSelected():
            for rect in self._handle_rects().values():
                if rect.contains(point):
                    return True
        return False

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.setRenderHint(QPainter.Antialiasing)
        target = QRectF(0, 0, self._width, self._height)
        painter.drawPixmap(target, self._pixmap, QRectF(self._pixmap.rect()))

        if self.isSelected():
            pen = QPen(QColor(40, 120, 220))
            pen.setWidthF(0.02)
            painter.setPen(pen)
            painter.setBrush(QBrush(Qt.NoBrush))
            painter.drawRect(target)
            self._paint_handles(painter)

    def _handle_rects(self):
        h = HANDLE_SIZE_IN
        rects = {}
        for name in _CORNER_HANDLES:
            c = _corner_point(name, self._width, self._height)
            rects[name] = QRectF(c.x() - h / 2, c.y() - h / 2, h, h)
        rotate_center = QPointF(self._width / 2.0, -ROTATE_HANDLE_GAP_IN)
        rects["rotate"] = QRectF(rotate_center.x() - h / 2, rotate_center.y() - h / 2, h, h)
        return rects

    def _paint_handles(self, painter: QPainter):
        painter.setPen(QPen(QColor(40, 120, 220), 0))
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        for name, rect in self._handle_rects().items():
            if name == "rotate":
                painter.drawLine(
                    QPointF(self._width / 2.0, 0), QPointF(self._width / 2.0, -ROTATE_HANDLE_GAP_IN)
                )
                painter.drawEllipse(rect)
            else:
                painter.drawRect(rect)

    def _handle_at(self, local_pos: QPointF):
        if not self.isSelected():
            return None
        for name, rect in self._handle_rects().items():
            if rect.contains(local_pos):
                return name
        return None

    # --- mouse interaction -------------------------------------------------
    def mousePressEvent(self, event):
        handle = self._handle_at(event.pos())
        if handle:
            self._active_handle = handle
            if handle == "rotate":
                center = self.center_in()
                delta = event.scenePos() - center
                self._rotate_start_pointer_angle = math.degrees(math.atan2(delta.y(), delta.x()))
                self._rotate_start_angle = self.rotation()
            else:
                opposite = _OPPOSITE[handle]
                anchor_local = _corner_point(opposite, self._width, self._height)
                self._anchor_scene = self.mapToScene(anchor_local)
                self._start_w, self._start_h = self._width, self._height
            event.accept()
            return
        self._active_handle = None
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._active_handle == "rotate":
            center = self.center_in()
            delta = event.scenePos() - center
            angle_now = math.degrees(math.atan2(delta.y(), delta.x()))
            new_angle = self._rotate_start_angle + (angle_now - self._rotate_start_pointer_angle)
            self.setRotation(new_angle % 360.0)
            self.geometryChanged.emit()
            event.accept()
            return
        if self._active_handle in _CORNER_HANDLES:
            self._resize_to(event.scenePos())
            event.accept()
            return
        super().mouseMoveEvent(event)
        self.geometryChanged.emit()

    def mouseReleaseEvent(self, event):
        if self._active_handle:
            self._active_handle = None
            event.accept()
            self.geometryChanged.emit()
            return
        super().mouseReleaseEvent(event)
        self.geometryChanged.emit()

    def _resize_to(self, scene_pos: QPointF):
        handle = self._active_handle
        theta = math.radians(self.rotation())
        cos_t, sin_t = math.cos(theta), math.sin(theta)

        # Un-rotate the pointer's scene-space offset from the fixed anchor
        # corner into the rectangle's own (unrotated) local axes.
        v = scene_pos - self._anchor_scene
        vl = QPointF(v.x() * cos_t + v.y() * sin_t, -v.x() * sin_t + v.y() * cos_t)

        sign_x = 1.0 if "r" in handle else -1.0
        sign_y = 1.0 if "b" in handle else -1.0
        new_w = max(MIN_SIZE_IN, sign_x * vl.x())
        new_h = max(MIN_SIZE_IN, sign_y * vl.y())

        if self._aspect_locked and self._start_h > 0:
            ratio = self._start_w / self._start_h
            if abs(new_w - self._start_w) >= abs(new_h - self._start_h):
                new_h = new_w / ratio
            else:
                new_w = new_h * ratio
            new_w = max(MIN_SIZE_IN, new_w)
            new_h = max(MIN_SIZE_IN, new_h)

        opposite = _OPPOSITE[handle]
        origin_new = QPointF(new_w / 2.0, new_h / 2.0)
        anchor_local_new = _corner_point(opposite, new_w, new_h)
        rotated = _rotate_vec(anchor_local_new - origin_new, cos_t, sin_t)
        pos_new = self._anchor_scene - rotated - origin_new

        self.prepareGeometryChange()
        self._width, self._height = new_w, new_h
        self.setTransformOriginPoint(origin_new)
        self.setPos(pos_new)
        self.update()
        self.geometryChanged.emit()
