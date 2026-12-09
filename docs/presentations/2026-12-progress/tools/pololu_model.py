"""Write a simple 3D model of the Pololu D36V50Fx module for the deck renders.

Size from docs/datasheets/regulator_pololu_d36v50f5.md: 25.4 x 25.4 mm PCB,
1.57 mm thick, parts 6.1 mm above the PCB. Origin = module center, PCB bottom.
Visual only: not a fit or clearance model. Run in the CAD image (rccar-cad:local).
"""

import sys

from build123d import Box, Color, Compound, Cylinder, Location, export_step

out = sys.argv[1]
pcb = Box(25.4, 25.4, 1.57).moved(Location((0, 0, 0.785)))
pcb.color = Color(0.05, 0.35, 0.15)
coil = Box(12.5, 12.5, 6.1).moved(Location((3.0, 3.0, 1.57 + 3.05)))
coil.color = Color(0.15, 0.15, 0.15)
caps = [Cylinder(2.5, 5.0).moved(Location((-7.5, y, 1.57 + 2.5))) for y in (-6.0, 6.0)]
for c in caps:
    c.color = Color(0.75, 0.75, 0.78)
pins = []
for row in (1.27, 3.81):
    for i in range(6):
        x = -6.35 + i * 2.54
        p = Box(0.64, 0.64, 9.0).moved(Location((x, -12.7 + row, -2.0)))
        p.color = Color(0.85, 0.7, 0.2)
        pins.append(p)
export_step(Compound(children=[pcb, coil, *caps, *pins]), out)
print("wrote", out)
