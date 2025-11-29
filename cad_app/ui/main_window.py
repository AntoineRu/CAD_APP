from PyQt6.QtWidgets import (QMainWindow, QDockWidget, QToolBar, QFileDialog, 
                             QMessageBox, QInputDialog, QDialog, QVBoxLayout,
                             QHBoxLayout, QLabel, QDoubleSpinBox, QPushButton, QComboBox)
from PyQt6.QtGui import QAction
from PyQt6.QtCore import Qt

from cad_app.core.scene import Scene
from cad_app.core.geometry import Box, Sphere, Cylinder
from cad_app.core.sketch import Sketch, SketchPlane, SketchRectangle, SketchCircle, SketchPolygon
from cad_app.core.operations import (ExtrudeOperation, RevolveOperation, ExtrudeCutOperation,
                                     PatternOperation, MirrorOperation)
from cad_app.ui.viewport import ViewportWidget
from cad_app.ui.tree_widget import SceneTreeWidget
from cad_app.ui.properties_widget import PropertiesWidget
import numpy as np

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Python CAD App - Advanced")
        self.resize(1400, 900)

        self.scene = Scene()

        # Central Widget - Viewport
        self.viewport = ViewportWidget(self.scene)
        self.setCentralWidget(self.viewport)

        # Dock Widgets
        self._create_docks()

        # Toolbars
        self._create_primitives_toolbar()
        self._create_sketch_toolbar()
        self._create_operations_toolbar()

        # Connect signals
        self.properties_widget.set_update_callback(self.viewport.update)
        self.tree_widget.itemClicked.connect(self.on_tree_selection_changed)

    def _create_docks(self):
        # Scene Tree Dock
        self.tree_dock = QDockWidget("Scene Tree", self)
        self.tree_widget = SceneTreeWidget(self.scene)
        self.tree_dock.setWidget(self.tree_widget)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.tree_dock)

        # Properties Dock
        self.prop_dock = QDockWidget("Properties", self)
        self.properties_widget = PropertiesWidget(self.scene)
        self.prop_dock.setWidget(self.properties_widget)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.prop_dock)

    def _create_primitives_toolbar(self):
        toolbar = QToolBar("Primitives")
        self.addToolBar(toolbar)

        # Add Box
        action_box = QAction("Add Box", self)
        action_box.triggered.connect(lambda: self.add_entity(Box()))
        toolbar.addAction(action_box)

        # Add Sphere
        action_sphere = QAction("Add Sphere", self)
        action_sphere.triggered.connect(lambda: self.add_entity(Sphere()))
        toolbar.addAction(action_sphere)

        # Add Cylinder
        action_cylinder = QAction("Add Cylinder", self)
        action_cylinder.triggered.connect(lambda: self.add_entity(Cylinder()))
        toolbar.addAction(action_cylinder)

        toolbar.addSeparator()

        # Delete
        action_delete = QAction("Delete", self)
        action_delete.triggered.connect(self.delete_selected)
        toolbar.addAction(action_delete)

        toolbar.addSeparator()

        # Export
        action_export = QAction("Export .geo", self)
        action_export.triggered.connect(self.export_geo)
        toolbar.addAction(action_export)

    def _create_sketch_toolbar(self):
        toolbar = QToolBar("Sketch")
        self.addToolBar(toolbar)

        # Create Sketch
        action_sketch = QAction("New Sketch", self)
        action_sketch.triggered.connect(self.create_sketch)
        toolbar.addAction(action_sketch)

    def _create_operations_toolbar(self):
        toolbar = QToolBar("Operations")
        self.addToolBar(toolbar)

        # Extrude
        action_extrude = QAction("Extrude", self)
        action_extrude.triggered.connect(self.extrude_sketch)
        toolbar.addAction(action_extrude)

        # Revolve
        action_revolve = QAction("Revolve", self)
        action_revolve.triggered.connect(self.revolve_sketch)
        toolbar.addAction(action_revolve)

        # Extrude Cut
        action_cut = QAction("Extrude Cut", self)
        action_cut.triggered.connect(self.extrude_cut)
        toolbar.addAction(action_cut)

        toolbar.addSeparator()

        # Pattern
        action_pattern = QAction("Pattern", self)
        action_pattern.triggered.connect(self.create_pattern)
        toolbar.addAction(action_pattern)

        # Mirror
        action_mirror = QAction("Mirror", self)
        action_mirror.triggered.connect(self.create_mirror)
        toolbar.addAction(action_mirror)

    def add_entity(self, entity):
        self.scene.add_entity(entity)
        self.tree_widget.refresh()
        self.viewport.update()

    def delete_selected(self):
        if self.scene.selected_entity:
            self.scene.remove_entity(self.scene.selected_entity)
            self.tree_widget.refresh()
            self.properties_widget.update_selection()
            self.viewport.update()
        elif self.scene.selected_sketch:
            self.scene.remove_sketch(self.scene.selected_sketch)
            self.tree_widget.refresh()
            self.properties_widget.update_selection()
            self.viewport.update()
        else:
            QMessageBox.warning(self, "Delete", "No entity or sketch selected")

    def create_sketch(self):
        # Create a simple sketch on XY plane
        plane = SketchPlane(origin=[0, 0, 0], normal=[0, 0, 1])
        sketch = Sketch(plane)
        
        # Ask user if they want to draw interactively or use primitive
        mode, ok = QInputDialog.getItem(self, "Sketch Mode", "Select mode:", 
                                        ["Interactive Polyline", "Primitive Shape"], 0, False)
        if not ok:
            return

        if mode == "Interactive Polyline":
            self.scene.add_sketch(sketch)
            self.tree_widget.refresh()
            self.viewport.start_sketch_mode(sketch)
            QMessageBox.information(self, "Sketch Mode", 
                                  "Click on the grid to draw points.\n"
                                  "Click near the start point to close the loop and finish.")
        else:
            # Primitive Shape logic
            shape, ok = QInputDialog.getItem(self, "Sketch Shape", "Select shape:", 
                                            ["Rectangle", "Circle", "Triangle"], 0, False)
            if not ok:
                return
            
            if shape == "Rectangle":
                size, ok = QInputDialog.getDouble(self, "Size", "Enter size:", 2.0, 0.1, 100.0, 1)
                if ok:
                    sketch.add_element(SketchRectangle([-size/2, -size/2], size, size))
            elif shape == "Circle":
                radius, ok = QInputDialog.getDouble(self, "Radius", "Enter radius:", 1.0, 0.1, 100.0, 1)
                if ok:
                    sketch.add_element(SketchCircle([0, 0], radius))
            elif shape == "Triangle":
                size, ok = QInputDialog.getDouble(self, "Size", "Enter size:", 2.0, 0.1, 100.0, 1)
                if ok:
                    points = [[0, size], [-size, -size], [size, -size]]
                    sketch.add_element(SketchPolygon(points))
            
            self.scene.add_sketch(sketch)
            self.tree_widget.refresh()
            self.viewport.update()

    def extrude_sketch(self):
        if not self.scene.selected_sketch:
            QMessageBox.warning(self, "Extrude", "Please select a sketch first")
            return
        
        distance, ok = QInputDialog.getDouble(self, "Extrude", "Enter extrusion distance:", 1.0, 0.1, 100.0, 1)
        if ok:
            op = ExtrudeOperation(self.scene.selected_sketch, distance)
            result = op.execute()
            if result:
                self.add_entity(result)

    def revolve_sketch(self):
        if not self.scene.selected_sketch:
            QMessageBox.warning(self, "Revolve", "Please select a sketch first")
            return
        
        angle, ok = QInputDialog.getDouble(self, "Revolve", "Enter angle (degrees):", 360.0, 1.0, 360.0, 1)
        if ok:
            # Revolve around Y axis by default
            axis_origin = [0, 0, 0]
            axis_direction = [0, 1, 0]
            op = RevolveOperation(self.scene.selected_sketch, axis_origin, axis_direction, angle)
            result = op.execute()
            if result:
                self.add_entity(result)

    def extrude_cut(self):
        if not self.scene.selected_entity:
            QMessageBox.warning(self, "Extrude Cut", "Please select a target entity first")
            return
        
        # For simplicity, create a simple circle sketch at the center of selected entity
        plane = SketchPlane(origin=self.scene.selected_entity.position, normal=[0, 0, 1])
        sketch = Sketch(plane)
        
        radius, ok = QInputDialog.getDouble(self, "Hole Radius", "Enter hole radius:", 0.5, 0.1, 100.0, 1)
        if not ok:
            return
        
        sketch.add_element(SketchCircle([0, 0], radius))
        
        distance, ok = QInputDialog.getDouble(self, "Cut Depth", "Enter cut depth:", 1.0, 0.1, 100.0, 1)
        if ok:
            op = ExtrudeCutOperation(self.scene.selected_entity, sketch, distance)
            result = op.execute()
            if result:
                # Replace the original entity
                self.scene.remove_entity(self.scene.selected_entity)
                self.add_entity(result)

    def create_pattern(self):
        if not self.scene.selected_entity:
            QMessageBox.warning(self, "Pattern", "Please select an entity first")
            return
        
        count, ok = QInputDialog.getInt(self, "Pattern Count", "Enter number of instances:", 3, 2, 20, 1)
        if not ok:
            return
        
        spacing, ok = QInputDialog.getDouble(self, "Pattern Spacing", "Enter spacing:", 2.0, 0.1, 100.0, 1)
        if ok:
            # Pattern along X axis by default
            op = PatternOperation(self.scene.selected_entity, [1, 0, 0], count, spacing)
            result = op.execute()
            if result:
                self.add_entity(result)

    def create_mirror(self):
        if not self.scene.selected_entity:
            QMessageBox.warning(self, "Mirror", "Please select an entity first")
            return
        
        # Mirror across YZ plane by default
        op = MirrorOperation(self.scene.selected_entity, [0, 0, 0], [1, 0, 0])
        result = op.execute()
        if result:
            self.add_entity(result)

    def on_tree_selection_changed(self):
        # Tree widget already calls scene.select_entity internally via itemClicked logic we put there? 
        # Wait, in tree_widget.py we did:
        # self.scene.select_entity(entity)
        # But we also need to update properties widget.
        
        # Let's make sure properties widget updates
        self.properties_widget.update_selection()
        self.viewport.update()

    def export_geo(self):
        filename, _ = QFileDialog.getSaveFileName(self, "Export .geo", "", "Gmsh Geometry (*.geo)")
        if filename:
            try:
                self.scene.export_geo(filename)
                QMessageBox.information(self, "Success", f"Exported to {filename}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to export: {str(e)}")

