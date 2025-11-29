import numpy as np
from stl import mesh
from shapely.geometry import Polygon as ShapelyPolygon
from shapely.ops import unary_union, triangulate
from scipy.spatial import Delaunay

class Operation:
    """Base class for all CAD operations"""
    _id_counter = 1
    
    def __init__(self, name):
        self.id = Operation._id_counter
        Operation._id_counter += 1
        self.name = f"{name}_{self.id}"
        
    def execute(self):
        """Execute the operation and return the result entity"""
        pass

class ExtrudeOperation(Operation):
    def __init__(self, sketch, distance):
        super().__init__("Extrude")
        self.sketch = sketch
        self.distance = distance
    
    def execute(self):
        """Extrude a 2D sketch to create a 3D solid"""
        from cad_app.core.geometry import ExtrudedShape
        
        polygon = self.sketch.get_profile_polygon()
        if polygon is None or polygon.is_empty:
            return None
        
        # Create extruded shape
        shape = ExtrudedShape(self.sketch, self.distance)
        return shape

class RevolveOperation(Operation):
    def __init__(self, sketch, axis_origin, axis_direction, angle=360):
        super().__init__("Revolve")
        self.sketch = sketch
        self.axis_origin = np.array(axis_origin, dtype=float)
        self.axis_direction = np.array(axis_direction, dtype=float)
        self.axis_direction = self.axis_direction / np.linalg.norm(self.axis_direction)
        self.angle = angle  # degrees
    
    def execute(self):
        """Revolve a 2D sketch around an axis"""
        from cad_app.core.geometry import RevolvedShape
        
        polygon = self.sketch.get_profile_polygon()
        if polygon is None or polygon.is_empty:
            return None
        
        shape = RevolvedShape(self.sketch, self.axis_origin, self.axis_direction, self.angle)
        return shape

class BooleanOperation(Operation):
    def __init__(self, name, entity1, entity2, op_type):
        super().__init__(name)
        self.entity1 = entity1
        self.entity2 = entity2
        self.op_type = op_type  # 'union', 'difference', 'intersection'
    
    def execute(self):
        """Perform boolean operation on two meshes"""
        from cad_app.core.geometry import BooleanShape
        
        # This is a simplified boolean operation
        # In a production system, we'd use a proper mesh boolean library
        shape = BooleanShape(self.entity1, self.entity2, self.op_type)
        return shape

class ExtrudeCutOperation(BooleanOperation):
    def __init__(self, target_entity, sketch, distance):
        from cad_app.core.geometry import ExtrudedShape
        
        # Create the cutting tool by extruding the sketch
        cutting_tool = ExtrudedShape(sketch, distance)
        
        super().__init__("ExtrudeCut", target_entity, cutting_tool, 'difference')
        self.sketch = sketch
        self.distance = distance

class FilletOperation(Operation):
    def __init__(self, entity, edges, radius):
        super().__init__("Fillet")
        self.entity = entity
        self.edges = edges
        self.radius = radius
    
    def execute(self):
        # Simplified fillet - in real implementation would smooth edges
        # For now, just return the original entity
        return self.entity

class PatternOperation(Operation):
    def __init__(self, entity, direction, count, spacing):
        super().__init__("Pattern")
        self.entity = entity
        self.direction = np.array(direction, dtype=float)
        self.count = count
        self.spacing = spacing
    
    def execute(self):
        """Create a linear pattern of entities"""
        from cad_app.core.geometry import PatternShape
        
        shape = PatternShape(self.entity, self.direction, self.count, self.spacing)
        return shape

class MirrorOperation(Operation):
    def __init__(self, entity, plane_origin, plane_normal):
        super().__init__("Mirror")
        self.entity = entity
        self.plane_origin = np.array(plane_origin, dtype=float)
        self.plane_normal = np.array(plane_normal, dtype=float)
        self.plane_normal = self.plane_normal / np.linalg.norm(self.plane_normal)
    
    def execute(self):
        """Mirror entity across a plane"""
        from cad_app.core.geometry import MirroredShape
        
        shape = MirroredShape(self.entity, self.plane_origin, self.plane_normal)
        return shape
