from PyQt6.QtWidgets import QWidget, QFormLayout, QDoubleSpinBox, QLabel
from cad_app.core.geometry import Box, Sphere, Cylinder

class PropertiesWidget(QWidget):
    def __init__(self, scene, parent=None):
        super().__init__(parent)
        self.scene = scene
        self.layout = QFormLayout(self)
        self.current_entity = None
        self.update_callback = None

    def set_update_callback(self, callback):
        self.update_callback = callback

    def update_selection(self):
        # Clear layout
        while self.layout.count():
            item = self.layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        entity = self.scene.selected_entity
        self.current_entity = entity
        
        if not entity:
            self.layout.addRow(QLabel("No selection"))
            return

        self.layout.addRow(QLabel(f"Type: {type(entity).__name__}"))
        self.layout.addRow(QLabel(f"ID: {entity.id}"))

        # Position
        self._add_spinbox("Pos X", entity.position[0], lambda v: self._set_pos(0, v))
        self._add_spinbox("Pos Y", entity.position[1], lambda v: self._set_pos(1, v))
        self._add_spinbox("Pos Z", entity.position[2], lambda v: self._set_pos(2, v))

        # Specific properties
        if isinstance(entity, Box):
            self._add_spinbox("Width", entity.width, lambda v: setattr(entity, 'width', v))
            self._add_spinbox("Height", entity.height, lambda v: setattr(entity, 'height', v))
            self._add_spinbox("Depth", entity.depth, lambda v: setattr(entity, 'depth', v))
        elif isinstance(entity, Sphere):
            self._add_spinbox("Radius", entity.radius, lambda v: setattr(entity, 'radius', v))
        elif isinstance(entity, Cylinder):
            self._add_spinbox("Radius", entity.radius, lambda v: setattr(entity, 'radius', v))
            self._add_spinbox("Height", entity.height, lambda v: setattr(entity, 'height', v))

    def _add_spinbox(self, label, value, setter):
        spin = QDoubleSpinBox()
        spin.setRange(-1000.0, 1000.0)
        spin.setSingleStep(0.1)
        spin.setValue(value)
        spin.valueChanged.connect(lambda v: self._on_change(setter, v))
        self.layout.addRow(label, spin)

    def _set_pos(self, index, value):
        if self.current_entity:
            self.current_entity.position[index] = value

    def _on_change(self, setter, value):
        setter(value)
        if self.update_callback:
            self.update_callback()
