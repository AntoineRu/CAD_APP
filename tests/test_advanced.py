#!/usr/bin/env python3
"""
Test script for advanced CAD features
"""
import sys
sys.path.insert(0, '/home/aruna/Antigravity/CAD_APP/CAD_APP')

from cad_app.core.scene import Scene
from cad_app.core.sketch import Sketch, SketchPlane, SketchRectangle, SketchCircle
from cad_app.core.operations import ExtrudeOperation, RevolveOperation
from cad_app.core.geometry import Box

def test_extrusion():
    print("Testing Extrusion...")
    scene = Scene()
    
    # Create a rectangle sketch
    plane = SketchPlane(origin=[0, 0, 0], normal=[0, 0, 1])
    sketch = Sketch(plane)
    sketch.add_element(SketchRectangle([-1, -1], 2, 2))
    
    # Ext rude it
    op = ExtrudeOperation(sketch, 3.0)
    result = op.execute()
    
    if result and hasattr(result, 'vertices'):
        print(f"  ✓ Created extruded shape with {len(result.vertices)} vertices")
        return True
    else:
        print("  ✗ Failed to create extruded shape")
        return False

def test_revolve():
    print("Testing Revolve...")
    scene = Scene()
    
    # Create a circle sketch
    plane = SketchPlane(origin=[2, 0, 0], normal=[0, 0, 1])
    sketch = Sketch(plane)
    sketch.add_element(SketchCircle([0, 0], 0.5))
    
    # Revolve it
    op = RevolveOperation(sketch, [0, 0, 0], [0, 1, 0], 360)
    result = op.execute()
    
    if result and hasattr(result, 'vertices'):
        print(f"  ✓ Created revolved shape with {len(result.vertices)} vertices")
        return True
    else:
        print("  ✗ Failed to create revolved shape")
        return False

def test_scene_management():
    print("Testing Scene Management...")
    scene = Scene()
    
    # Add entities
    box = Box()
    scene.add_entity(box)
    
    # Add sketch
    plane = SketchPlane(origin=[0, 0, 0], normal=[0, 0, 1])
    sketch = Sketch(plane)
    scene.add_sketch(sketch)
    
    if len(scene.entities) == 1 and len(scene.sketches) == 1:
        print("  ✓ Scene management working")
        
        # Test selection
        scene.select_entity(box)
        if scene.selected_entity == box:
            print("  ✓ Entity selection working")
        
        scene.select_sketch(sketch)
        if scene.selected_sketch == sketch and scene.selected_entity is None:
            print("  ✓ Sketch selection working")
        
        # Test delete
        scene.remove_sketch(sketch)
        if len(scene.sketches) == 0:
            print("  ✓ Delete working")
            return True
    
    print("  ✗ Scene management failed")
    return False

def main():
    print("=== CAD Advanced Features Test ===\n")
    
    results = []
    results.append(test_extrusion())
    results.append(test_revolve())
    results.append(test_scene_management())
    
    print(f"\n=== Test Results: {sum(results)}/{len(results)} passed ===")
    
    if all(results):
        print("✓ All tests passed!")
        return 0
    else:
        print("✗ Some tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())
