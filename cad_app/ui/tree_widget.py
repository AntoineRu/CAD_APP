from PyQt6.QtWidgets import QTreeWidget, QTreeWidgetItem, QHeaderView

class SceneTreeWidget(QTreeWidget):
    def __init__(self, scene, parent=None):
        super().__init__(parent)
        self.scene = scene
        self.setHeaderLabels(["Scene Objects"])
        self.header().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.itemClicked.connect(self.on_item_clicked)

    def refresh(self):
        self.clear()
        
        # Add entities
        for entity in self.scene.entities:
            item = QTreeWidgetItem([entity.name])
            item.setData(0, 32, ('entity', entity)) # Store type and reference
            self.addTopLevelItem(item)
            if entity.selected:
                item.setSelected(True)
        
        # Add sketches
        for sketch in self.scene.sketches:
            item = QTreeWidgetItem([sketch.name])
            item.setData(0, 32, ('sketch', sketch))
            self.addTopLevelItem(item)
            if sketch.selected:
                item.setSelected(True)

    def on_item_clicked(self, item, column):
        data = item.data(0, 32)
        if data:
            obj_type, obj = data
            if obj_type == 'entity':
                self.scene.select_entity(obj)
            elif obj_type == 'sketch':
                self.scene.select_sketch(obj)

