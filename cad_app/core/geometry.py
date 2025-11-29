import numpy as np
from OpenGL.GL import *
from OpenGL.GLU import *

class Entity:
    _id_counter = 1

    def __init__(self, name="Entity"):
        self.id = Entity._id_counter
        Entity._id_counter += 1
        self.name = f"{name}_{self.id}"
        self.position = [0.0, 0.0, 0.0]
        self.rotation = [0.0, 0.0, 0.0] # Euler angles in degrees
        self.color = [0.5, 0.5, 0.5]
        self.selected = False

    def set_position(self, x, y, z):
        self.position = [x, y, z]

    def render(self):
        glPushMatrix()
        glTranslatef(*self.position)
        glRotatef(self.rotation[0], 1, 0, 0)
        glRotatef(self.rotation[1], 0, 1, 0)
        glRotatef(self.rotation[2], 0, 0, 1)
        
        if self.selected:
            # Draw selection highlight (wireframe bounding box or just bright color)
            glColor3f(1.0, 0.6, 0.0) # Orange/Gold for selection
            
            # We could draw a wireframe overlay here if we knew the bounds
            # For now, just the color change is what we have, but let's make it emission too
            glPushAttrib(GL_LIGHTING_BIT)
            glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, [0.3, 0.1, 0.0, 1.0])
            self._draw_geometry()
            glPopAttrib()
        else:
            glColor3f(*self.color)
            self._draw_geometry()
        
        glPopMatrix()

    def _draw_geometry(self):
        pass

    def to_geo(self):
        return ""

class Box(Entity):
    def __init__(self, width=1.0, height=1.0, depth=1.0):
        super().__init__("Box")
        self.width = width
        self.height = height
        self.depth = depth

    def _draw_geometry(self):
        w, h, d = self.width / 2, self.height / 2, self.depth / 2
        
        glBegin(GL_QUADS)
        # Front face
        glNormal3f(0.0, 0.0, 1.0)
        glVertex3f(-w, -h,  d)
        glVertex3f( w, -h,  d)
        glVertex3f( w,  h,  d)
        glVertex3f(-w,  h,  d)
        # Back face
        glNormal3f(0.0, 0.0, -1.0)
        glVertex3f(-w, -h, -d)
        glVertex3f(-w,  h, -d)
        glVertex3f( w,  h, -d)
        glVertex3f( w, -h, -d)
        # Top face
        glNormal3f(0.0, 1.0, 0.0)
        glVertex3f(-w,  h, -d)
        glVertex3f(-w,  h,  d)
        glVertex3f( w,  h,  d)
        glVertex3f( w,  h, -d)
        # Bottom face
        glNormal3f(0.0, -1.0, 0.0)
        glVertex3f(-w, -h, -d)
        glVertex3f( w, -h, -d)
        glVertex3f( w, -h,  d)
        glVertex3f(-w, -h,  d)
        # Right face
        glNormal3f(1.0, 0.0, 0.0)
        glVertex3f( w, -h, -d)
        glVertex3f( w,  h, -d)
        glVertex3f( w,  h,  d)
        glVertex3f( w, -h,  d)
        # Left face
        glNormal3f(-1.0, 0.0, 0.0)
        glVertex3f(-w, -h, -d)
        glVertex3f(-w, -h,  d)
        glVertex3f(-w,  h,  d)
        glVertex3f(-w,  h, -d)
        glEnd()

    def to_geo(self):
        # Gmsh OpenCASCADE Box
        # Box(1) = {x, y, z, dx, dy, dz};
        # Note: Gmsh Box is defined by corner, so we need to offset by half dimensions if we want center at position
        x = self.position[0] - self.width / 2
        y = self.position[1] - self.height / 2
        z = self.position[2] - self.depth / 2
        return f"Box({self.id}) = {{{x}, {y}, {z}, {self.width}, {self.height}, {self.depth}}};\n"

class Sphere(Entity):
    def __init__(self, radius=1.0):
        super().__init__("Sphere")
        self.radius = radius
        self.quadric = gluNewQuadric()

    def _draw_geometry(self):
        gluSphere(self.quadric, self.radius, 32, 32)

    def to_geo(self):
        # Sphere(1) = {x, y, z, r, -pi/2, pi/2, 2*pi};
        # Simplified: Sphere(1) = {x, y, z, r};
        return f"Sphere({self.id}) = {{{self.position[0]}, {self.position[1]}, {self.position[2]}, {self.radius}}};\n"

class Cylinder(Entity):
    def __init__(self, radius=1.0, height=2.0):
        super().__init__("Cylinder")
        self.radius = radius
        self.height = height
        self.quadric = gluNewQuadric()

    def _draw_geometry(self):
        # Cylinder in GLU is drawn along Z axis from z=0 to z=height
        # We want to center it
        glPushMatrix()
        glTranslatef(0, 0, -self.height / 2)
        gluCylinder(self.quadric, self.radius, self.radius, self.height, 32, 1)
        
        # Draw caps
        gluDisk(self.quadric, 0, self.radius, 32, 1)
        glTranslatef(0, 0, self.height)
        gluDisk(self.quadric, 0, self.radius, 32, 1)
        glPopMatrix()

    def to_geo(self):
        # Cylinder(1) = {x, y, z, dx, dy, dz, r, 2*pi};
        # Axis is along Z for now in our simple model, but we should respect rotation eventually.
        # For MVP, let's assume vertical cylinder.
        # Gmsh cylinder axis vector (dx, dy, dz)
        
        # We need to account for the centering.
        # Base point is at z - height/2
        base_z = self.position[2] - self.height / 2
        
        return f"Cylinder({self.id}) = {{{self.position[0]}, {self.position[1]}, {base_z}, 0, 0, {self.height}, {self.radius}}};\n"

# New complex shape classes

class ExtrudedShape(Entity):
    def __init__(self, sketch, distance):
        super().__init__("ExtrudedShape")
        self.sketch = sketch
        self.distance = distance
        self.vertices = []
        self.faces = []
        self._generate_mesh()
    
    def _generate_mesh(self):
        """Generate mesh by extruding the 2D profile"""
        polygon = self.sketch.get_profile_polygon()
        if polygon is None or polygon.is_empty:
            return
        
        # Get exterior coordinates
        coords_2d = list(polygon.exterior.coords[:-1])  # Remove duplicate last point
        
        # Create bottom and top vertices
        bottom_verts = []
        top_verts = []
        
        for coord in coords_2d:
            # Convert 2D sketch coords to 3D
            p3d_bottom = self.sketch.plane.to_world([coord[0], coord[1]])
            bottom_verts.append(p3d_bottom)
            
            # Top vertex is offset along normal by distance
            p3d_top = p3d_bottom + self.sketch.plane.normal * self.distance
            top_verts.append(p3d_top)
        
        self.vertices = bottom_verts + top_verts
        n = len(bottom_verts)
        
        # Create faces (bottom, top, sides)
        # Bottom face (reversed for correct normal)
        self.faces.append(list(range(n-1, -1, -1)))
        
        # Top face
        self.faces.append(list(range(n, 2*n)))
        
        # Side faces
        for i in range(n):
            next_i = (i + 1) % n
            face = [i, next_i, next_i + n, i + n]
            self.faces.append(face)
    
    def _draw_geometry(self):
        if not self.vertices:
            return
        
        for face in self.faces:
            if len(face) < 3:
                continue
                
            # Compute face normal
            v0 = np.array(self.vertices[face[0]])
            v1 = np.array(self.vertices[face[1]])
            v2 = np.array(self.vertices[face[2]])
            normal = np.cross(v1 - v0, v2 - v0)
            norm_len = np.linalg.norm(normal)
            if norm_len > 0:
                normal = normal / norm_len
            
            glBegin(GL_POLYGON)
            glNormal3f(*normal)
            for idx in face:
                glVertex3f(*self.vertices[idx])
            glEnd()
    
    def to_geo(self):
        # Complex shape - export as mesh points and surfaces
        return f"// ExtrudedShape {self.id} - complex geometry\n"

class RevolvedShape(Entity):
    def __init__(self, sketch, axis_origin, axis_direction, angle=360):
        super().__init__("RevolvedShape")
        self.sketch = sketch
        self.axis_origin = np.array(axis_origin, dtype=float)
        self.axis_direction = np.array(axis_direction, dtype=float)
        self.axis_direction = self.axis_direction / np.linalg.norm(self.axis_direction)
        self.angle = angle
        self.vertices = []
        self.faces = []
        self._generate_mesh()
    
    def _generate_mesh(self, segments=32):
        """Generate mesh by revolving the 2D profile"""
        polygon = self.sketch.get_profile_polygon()
        if polygon is None or polygon.is_empty:
            return
        
        coords_2d = list(polygon.exterior.coords[:-1])
        profile_3d = [self.sketch.plane.to_world([c[0], c[1]]) for c in coords_2d]
        
        # Generate vertices by rotating profile around axis
        angle_step = np.radians(self.angle) / segments
        
        for i in range(segments + 1):
            angle = i * angle_step
            for p3d in profile_3d:
                rotated = self._rotate_point_around_axis(p3d, angle)
                self.vertices.append(rotated)
        
        # Create faces
        n_profile = len(profile_3d)
        for i in range(segments):
            for j in range(n_profile):
                next_j = (j + 1) % n_profile
                
                idx0 = i * n_profile + j
                idx1 = i * n_profile + next_j
                idx2 = (i + 1) * n_profile + next_j
                idx3 = (i + 1) * n_profile + j
                
                self.faces.append([idx0, idx1, idx2, idx3])
    
    def _rotate_point_around_axis(self, point, angle):
        """Rotate a point around the axis"""
        # Rodrigues' rotation formula
        p = np.array(point) - self.axis_origin
        k = self.axis_direction
        
        rotated = p * np.cos(angle) + np.cross(k, p) * np.sin(angle) + k * np.dot(k, p) * (1 - np.cos(angle))
        return rotated + self.axis_origin
    
    def _draw_geometry(self):
        if not self.vertices:
            return
        
        for face in self.faces:
            if len(face) < 3:
                continue
            
            v0 = np.array(self.vertices[face[0]])
            v1 = np.array(self.vertices[face[1]])
            v2 = np.array(self.vertices[face[2]])
            normal = np.cross(v1 - v0, v2 - v0)
            norm_len = np.linalg.norm(normal)
            if norm_len > 0:
                normal = normal / norm_len
            
            glBegin(GL_POLYGON)
            glNormal3f(*normal)
            for idx in face:
                glVertex3f(*self.vertices[idx])
            glEnd()
    
    def to_geo(self):
        return f"// RevolvedShape {self.id} - complex geometry\n"

class BooleanShape(Entity):
    def __init__(self, entity1, entity2, op_type):
        super().__init__(f"Boolean_{op_type}")
        self.entity1 = entity1
        self.entity2 = entity2
        self.op_type = op_type
        # Note: Real boolean operations require mesh CSG library
        # For MVP, we just render both entities
    
    def _draw_geometry(self):
        # Simplified - just draw entity1 (target)
        # In production, would compute actual CSG
        if hasattr(self.entity1, '_draw_geometry'):
            self.entity1._draw_geometry()
    
    def to_geo(self):
        return f"// Boolean operation {self.op_type}\n"

class PatternShape(Entity):
    def __init__(self, entity, direction, count, spacing):
        super().__init__("Pattern")
        self.entity = entity
        self.direction = np.array(direction, dtype=float)
        self.direction = self.direction / np.linalg.norm(self.direction)
        self.count = count
        self.spacing = spacing
    
    def _draw_geometry(self):
        for i in range(self.count):
            offset = self.direction * self.spacing * i
            glPushMatrix()
            glTranslatef(*offset)
            if hasattr(self.entity, '_draw_geometry'):
                self.entity._draw_geometry()
            glPopMatrix()
    
    def to_geo(self):
        return f"// Pattern of {self.count} instances\n"

class MirroredShape(Entity):
    def __init__(self, entity, plane_origin, plane_normal):
        super().__init__("Mirror")
        self.entity = entity
        self.plane_origin = np.array(plane_origin, dtype=float)
        self.plane_normal = np.array(plane_normal, dtype=float)
        self.plane_normal = self.plane_normal / np.linalg.norm(self.plane_normal)
    
    def _draw_geometry(self):
        # Draw original
        if hasattr(self.entity, '_draw_geometry'):
            self.entity._draw_geometry()
        
        # Draw mirrored
        # Compute reflection matrix
        glPushMatrix()
        # This is simplified - proper reflection requires matrix computation
        if hasattr(self.entity, '_draw_geometry'):
            self.entity._draw_geometry()
        glPopMatrix()
    
    def to_geo(self):
        return f"// Mirrored shape\n"
