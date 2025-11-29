import numpy as np
from shapely.geometry import Polygon as ShapelyPolygon, Point as ShapelyPoint, LineString
from shapely.ops import triangulate
from OpenGL.GL import *

class SketchPlane:
    def __init__(self, origin=[0, 0, 0], normal=[0, 0, 1]):
        """Define a sketch plane by origin point and normal vector"""
        self.origin = np.array(origin, dtype=float)
        self.normal = np.array(normal, dtype=float)
        self.normal = self.normal / np.linalg.norm(self.normal)
        
        # Compute basis vectors for the plane
        if abs(self.normal[2]) < 0.9:
            self.u = np.cross(self.normal, [0, 0, 1])
        else:
            self.u = np.cross(self.normal, [1, 0, 0])
        self.u = self.u / np.linalg.norm(self.u)
        self.v = np.cross(self.normal, self.u)
        
    def to_world(self, point_2d):
        """Convert 2D sketch coordinates to 3D world coordinates"""
        return self.origin + point_2d[0] * self.u + point_2d[1] * self.v
    
    def to_local(self, point_3d):
        """Convert 3D world coordinates to 2D sketch coordinates"""
        rel = np.array(point_3d) - self.origin
        return np.array([np.dot(rel, self.u), np.dot(rel, self.v)])

class SketchElement:
    def __init__(self):
        self.selected = False
        
    def get_points_2d(self):
        """Return list of 2D points defining this element"""
        return []
    
    def render_2d(self):
        """Render in 2D sketch view"""
        pass

class SketchLine(SketchElement):
    def __init__(self, start, end):
        super().__init__()
        self.start = np.array(start, dtype=float)
        self.end = np.array(end, dtype=float)
    
    def get_points_2d(self):
        return [self.start, self.end]
    
    def render_2d(self):
        glBegin(GL_LINES)
        glVertex2f(*self.start)
        glVertex2f(*self.end)
        glEnd()

class SketchCircle(SketchElement):
    def __init__(self, center, radius):
        super().__init__()
        self.center = np.array(center, dtype=float)
        self.radius = radius
    
    def get_points_2d(self, segments=32):
        points = []
        for i in range(segments):
            angle = 2 * np.pi * i / segments
            x = self.center[0] + self.radius * np.cos(angle)
            y = self.center[1] + self.radius * np.sin(angle)
            points.append([x, y])
        return points
    
    def render_2d(self, segments=32):
        glBegin(GL_LINE_LOOP)
        for i in range(segments):
            angle = 2 * np.pi * i / segments
            x = self.center[0] + self.radius * np.cos(angle)
            y = self.center[1] + self.radius * np.sin(angle)
            glVertex2f(x, y)
        glEnd()

class SketchArc(SketchElement):
    def __init__(self, center, radius, start_angle, end_angle):
        super().__init__()
        self.center = np.array(center, dtype=float)
        self.radius = radius
        self.start_angle = start_angle  # in radians
        self.end_angle = end_angle
    
    def get_points_2d(self, segments=16):
        points = []
        angle_range = self.end_angle - self.start_angle
        for i in range(segments + 1):
            angle = self.start_angle + angle_range * i / segments
            x = self.center[0] + self.radius * np.cos(angle)
            y = self.center[1] + self.radius * np.sin(angle)
            points.append([x, y])
        return points
    
    def render_2d(self, segments=16):
        glBegin(GL_LINE_STRIP)
        angle_range = self.end_angle - self.start_angle
        for i in range(segments + 1):
            angle = self.start_angle + angle_range * i / segments
            x = self.center[0] + self.radius * np.cos(angle)
            y = self.center[1] + self.radius * np.sin(angle)
            glVertex2f(x, y)
        glEnd()

class SketchRectangle(SketchElement):
    def __init__(self, corner, width, height):
        super().__init__()
        self.corner = np.array(corner, dtype=float)
        self.width = width
        self.height = height
    
    def get_points_2d(self):
        x, y = self.corner
        return [
            [x, y],
            [x + self.width, y],
            [x + self.width, y + self.height],
            [x, y + self.height]
        ]
    
    def render_2d(self):
        glBegin(GL_LINE_LOOP)
        for point in self.get_points_2d():
            glVertex2f(*point)
        glEnd()

class SketchPolygon(SketchElement):
    def __init__(self, points):
        super().__init__()
        self.points = [np.array(p, dtype=float) for p in points]
    
    def get_points_2d(self):
        return self.points
    
    def render_2d(self):
        glBegin(GL_LINE_LOOP)
        for point in self.points:
            glVertex2f(*point)
        glEnd()

class Sketch:
    _id_counter = 1
    
    def __init__(self, plane: SketchPlane):
        self.id = Sketch._id_counter
        Sketch._id_counter += 1
        self.name = f"Sketch_{self.id}"
        self.plane = plane
        self.elements = []
        self.selected = False
        self._closed = False
        
    @property
    def closed(self):
        return self._closed
    
    @closed.setter
    def closed(self, value):
        self._closed = value

    def add_element(self, element: SketchElement):
        self.elements.append(element)
    
    def get_profile_polygon(self):
        """Convert sketch elements to a closed 2D polygon using Shapely"""
        all_points = []
        for elem in self.elements:
            all_points.extend(elem.get_points_2d())
        
        if len(all_points) < 3:
            return None
        
        # Create a polygon from the points
        try:
            polygon = ShapelyPolygon(all_points)
            if not polygon.is_valid:
                # Try to fix it
                polygon = polygon.buffer(0)
            return polygon
        except:
            return None
    
    def render_3d(self):
        """Render sketch in 3D viewport"""
        glDisable(GL_LIGHTING)
        
        if self.selected:
            glColor3f(1.0, 0.8, 0.0) # Gold for selection
            glLineWidth(3.0)
        else:
            glColor3f(0.0, 1.0, 1.0)  # Cyan for sketches
            glLineWidth(2.0)
        
        for elem in self.elements:
            points_2d = elem.get_points_2d()
            glBegin(GL_LINE_STRIP if isinstance(elem, SketchArc) else GL_LINE_LOOP if not isinstance(elem, SketchLine) and self.closed else GL_LINE_STRIP)
            for p2d in points_2d:
                p3d = self.plane.to_world(p2d)
                glVertex3f(*p3d)
            glEnd()
        
        glLineWidth(1.0)
        glEnable(GL_LIGHTING)
