from cad_app.core.geometry import Entity

class Scene:
    def __init__(self):
        self.entities = []
        self.sketches = []
        self.selected_entity = None
        self.selected_sketch = None
        self.operations_history = []

    def add_entity(self, entity: Entity):
        self.entities.append(entity)
        return entity
    
    def add_sketch(self, sketch):
        self.sketches.append(sketch)
        return sketch

    def remove_entity(self, entity: Entity):
        if entity in self.entities:
            self.entities.remove(entity)
            if self.selected_entity == entity:
                self.selected_entity = None
    
    def remove_sketch(self, sketch):
        if sketch in self.sketches:
            self.sketches.remove(sketch)
            if self.selected_sketch == sketch:
                self.selected_sketch = None

    def select_entity(self, entity: Entity):
        if self.selected_entity:
            self.selected_entity.selected = False
        
        self.selected_entity = entity
        if entity:
            entity.selected = True
        
        # Deselect sketch
        if self.selected_sketch:
            self.selected_sketch.selected = False
            self.selected_sketch = None
    
    def select_sketch(self, sketch):
        if self.selected_sketch:
            self.selected_sketch.selected = False
        
        self.selected_sketch = sketch
        if sketch:
            sketch.selected = True
        
        # Deselect entity
        if self.selected_entity:
            self.selected_entity.selected = False
            self.selected_entity = None

    def render(self):
        for entity in self.entities:
            entity.render()
        
        for sketch in self.sketches:
            sketch.render_3d()

    def export_geo(self, filename):
        with open(filename, 'w') as f:
            f.write("SetFactory(\"OpenCASCADE\");\n")
            for entity in self.entities:
                f.write(entity.to_geo())
            
            # Union all objects to make a single solid if needed, or just leave them as separate volumes.
            # For now, let's just list them.
            # If we wanted to boolean them, we'd need more logic.
            
            f.write("Coherence;\n")

    def export_geo(self, filename):
        with open(filename, 'w') as f:
            f.write("SetFactory(\"OpenCASCADE\");\n")
            for entity in self.entities:
                f.write(entity.to_geo())
            
            # Union all objects to make a single solid if needed, or just leave them as separate volumes.
            # For now, let's just list them.
            # If we wanted to boolean them, we'd need more logic.
            
            f.write("Coherence;\n")
