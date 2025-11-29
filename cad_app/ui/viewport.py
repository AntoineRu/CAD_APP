from PyQt6.QtOpenGLWidgets import QOpenGLWidget
from PyQt6.QtCore import Qt, QPoint
from OpenGL.GL import *
from OpenGL.GLU import *
import math
import numpy as np
from cad_app.core.sketch import SketchLine, SketchPolygon

class ViewportWidget(QOpenGLWidget):
    def __init__(self, scene, parent=None):
        super().__init__(parent)
        self.scene = scene
        
        # Camera parameters
        self.camera_distance = 10.0
        self.camera_rotation = [30.0, 45.0] # Pitch, Yaw
        self.camera_target = [0.0, 0.0, 0.0]
        
        self.last_mouse_pos = QPoint()
        
        # Sketching state
        self.sketch_mode = False
        self.active_sketch = None
        self.temp_points = [] # List of 2D points on sketch plane
        self.current_mouse_plane_pos = None # Current mouse position on sketch plane (2D)

    def start_sketch_mode(self, sketch):
        self.sketch_mode = True
        self.active_sketch = sketch
        self.temp_points = []
        self.current_mouse_plane_pos = None
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.update()

    def end_sketch_mode(self):
        self.sketch_mode = False
        self.active_sketch = None
        self.temp_points = []
        self.current_mouse_plane_pos = None
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.update()

    def initializeGL(self):
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glEnable(GL_NORMALIZE)
        
        glClearColor(0.2, 0.2, 0.2, 1.0)
        
        # Setup light
        glLightfv(GL_LIGHT0, GL_POSITION, [10.0, 10.0, 10.0, 1.0])
        glLightfv(GL_LIGHT0, GL_AMBIENT, [0.2, 0.2, 0.2, 1.0])
        glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.8, 0.8, 0.8, 1.0])

    def resizeGL(self, w, h):
        glViewport(0, 0, w, h)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45.0, w / h if h > 0 else 1, 0.1, 100.0)
        glMatrixMode(GL_MODELVIEW)

    def paintGL(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        
        # Camera transform
        glTranslatef(0, 0, -self.camera_distance)
        glRotatef(self.camera_rotation[0], 1, 0, 0)
        glRotatef(self.camera_rotation[1], 0, 1, 0)
        glTranslatef(-self.camera_target[0], -self.camera_target[1], -self.camera_target[2])
        
        self._draw_grid()
        self._draw_axes()
        
        if self.scene:
            self.scene.render()
            
        # Draw temp sketch lines
        if self.sketch_mode and self.active_sketch:
            self._draw_temp_sketch()

    def _draw_temp_sketch(self):
        glDisable(GL_LIGHTING)
        glDisable(GL_DEPTH_TEST) # Draw on top
        glColor3f(1.0, 0.0, 1.0) # Magenta for drawing
        glLineWidth(2.0)
        
        glBegin(GL_LINE_STRIP)
        for p2d in self.temp_points:
            p3d = self.active_sketch.plane.to_world(p2d)
            glVertex3f(*p3d)
        
        if self.current_mouse_plane_pos is not None and len(self.temp_points) > 0:
            p3d = self.active_sketch.plane.to_world(self.current_mouse_plane_pos)
            glVertex3f(*p3d)
        glEnd()
        
        # Draw points
        glPointSize(5.0)
        glBegin(GL_POINTS)
        for p2d in self.temp_points:
            p3d = self.active_sketch.plane.to_world(p2d)
            glVertex3f(*p3d)
        glEnd()
        glPointSize(1.0)
        
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)

    def _draw_grid(self):
        glDisable(GL_LIGHTING)
        glColor3f(0.4, 0.4, 0.4)
        glBegin(GL_LINES)
        size = 10
        step = 1
        for i in range(-size, size + 1):
            glVertex3f(i * step, 0, -size * step)
            glVertex3f(i * step, 0, size * step)
            glVertex3f(-size * step, 0, i * step)
            glVertex3f(size * step, 0, i * step)
        glEnd()
        glEnable(GL_LIGHTING)

    def _draw_axes(self):
        glDisable(GL_LIGHTING)
        glBegin(GL_LINES)
        # X axis - Red
        glColor3f(1.0, 0.0, 0.0)
        glVertex3f(0, 0, 0)
        glVertex3f(1, 0, 0)
        # Y axis - Green
        glColor3f(0.0, 1.0, 0.0)
        glVertex3f(0, 0, 0)
        glVertex3f(0, 1, 0)
        # Z axis - Blue
        glColor3f(0.0, 0.0, 1.0)
        glVertex3f(0, 0, 0)
        glVertex3f(0, 0, 1)
        glEnd()
        glEnable(GL_LIGHTING)

    def get_ray_from_mouse(self, x, y):
        modelview = glGetDoublev(GL_MODELVIEW_MATRIX)
        projection = glGetDoublev(GL_PROJECTION_MATRIX)
        viewport = glGetIntegerv(GL_VIEWPORT)
        
        winX = float(x)
        winY = float(viewport[3] - y)
        
        try:
            start = gluUnProject(winX, winY, 0.0, modelview, projection, viewport)
            end = gluUnProject(winX, winY, 1.0, modelview, projection, viewport)
            
            direction = np.array(end) - np.array(start)
            direction = direction / np.linalg.norm(direction)
            
            return np.array(start), direction
        except:
            return None, None

    def intersect_plane(self, ray_origin, ray_dir, plane_origin, plane_normal):
        denom = np.dot(plane_normal, ray_dir)
        if abs(denom) < 1e-6:
            return None
        
        t = np.dot(plane_origin - ray_origin, plane_normal) / denom
        if t < 0:
            return None
            
        return ray_origin + ray_dir * t

    def mousePressEvent(self, event):
        if self.sketch_mode and self.active_sketch and event.button() == Qt.MouseButton.LeftButton:
            ray_origin, ray_dir = self.get_ray_from_mouse(event.pos().x(), event.pos().y())
            if ray_origin is not None:
                p3d = self.intersect_plane(ray_origin, ray_dir, 
                                         self.active_sketch.plane.origin, 
                                         self.active_sketch.plane.normal)
                if p3d is not None:
                    p2d = self.active_sketch.plane.to_local(p3d)
                    
                    # Check closure (click near start point)
                    if len(self.temp_points) > 2:
                        start_p2d = self.temp_points[0]
                        dist = np.linalg.norm(p2d - start_p2d)
                        if dist < 0.5: # Snap distance
                            # Close loop
                            poly = SketchPolygon(self.temp_points)
                            self.active_sketch.add_element(poly)
                            self.active_sketch.closed = True
                            self.end_sketch_mode()
                            return

                    self.temp_points.append(p2d)
                    self.update()
                    return

        self.last_mouse_pos = event.pos()

    def mouseMoveEvent(self, event):
        if self.sketch_mode and self.active_sketch:
            ray_origin, ray_dir = self.get_ray_from_mouse(event.pos().x(), event.pos().y())
            if ray_origin is not None:
                p3d = self.intersect_plane(ray_origin, ray_dir, 
                                         self.active_sketch.plane.origin, 
                                         self.active_sketch.plane.normal)
                if p3d is not None:
                    self.current_mouse_plane_pos = self.active_sketch.plane.to_local(p3d)
                    self.update()

        dx = event.pos().x() - self.last_mouse_pos.x()
        dy = event.pos().y() - self.last_mouse_pos.y()

        if event.buttons() & Qt.MouseButton.LeftButton and not self.sketch_mode:
            # Rotate
            self.camera_rotation[1] += dx * 0.5
            self.camera_rotation[0] += dy * 0.5
        elif event.buttons() & Qt.MouseButton.MiddleButton:
            # Pan
            scale = 0.01 * self.camera_distance
            self.camera_target[0] -= dx * scale
            self.camera_target[1] += dy * scale

        self.last_mouse_pos = event.pos()
        self.update()

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        self.camera_distance -= delta * 0.01
        if self.camera_distance < 1.0:
            self.camera_distance = 1.0
        self.update()
