SetFactory("OpenCASCADE");
Box(1) = {-5.0, -5.0, -5.0, 10, 10, 10};
Sphere(2) = {20, 0, 0, 5};
Cylinder(3) = {0, 20, -5.0, 0, 0, 10, 2};
Coherence;
