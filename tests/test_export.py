import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from cad_app.core.scene import Scene
from cad_app.core.geometry import Box, Sphere, Cylinder

def test_export():
    scene = Scene()
    
    box = Box(10, 10, 10)
    box.set_position(0, 0, 0)
    scene.add_entity(box)
    
    sphere = Sphere(5)
    sphere.set_position(20, 0, 0)
    scene.add_entity(sphere)
    
    cyl = Cylinder(2, 10)
    cyl.set_position(0, 20, 0)
    scene.add_entity(cyl)
    
    output_file = "test_output.geo"
    scene.export_geo(output_file)
    
    print(f"Exported to {output_file}")
    
    with open(output_file, 'r') as f:
        content = f.read()
        print("Content:")
        print(content)
        
    # Basic assertions
    assert "SetFactory(\"OpenCASCADE\");" in content
    assert "Box" in content
    assert "Sphere" in content
    assert "Cylinder" in content
    
    print("Verification Successful!")

if __name__ == "__main__":
    test_export()
