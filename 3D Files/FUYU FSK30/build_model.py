"""Build an editable FSK30 layout approximation using FreeCAD's Python.

Run with: & 'C:\Program Files\FreeCAD 1.1\bin\python.exe' build_model.py
All dimensions are mm. See README.md before using mounting interfaces.
"""
from pathlib import Path
import json
import FreeCAD as App
import Part
import Mesh

HERE = Path(__file__).resolve().parent
doc = App.newDocument('FSK30_Layout')
params = doc.addObject('Spreadsheet::Sheet', 'Parameters')
values = [
    ('Stroke', 150, 'User-selected; actual hardware stroke unknown'),
    ('Position', 75, 'Carriage travel from minimum, 0 to Stroke'),
    ('Width', 30, 'Published FSK30 nominal width'),
    ('CarriageLength', 40, 'Estimated'),
    ('CarriageWidth', 40, 'Estimated'),
    ('CarriageHeight', 12, 'Estimated'),
    ('EndLength', 12, 'Estimated, each end'),
    ('EndClearance', 5, 'Estimated, each end'),
    ('BaseThickness', 5, 'Estimated'),
    ('GuideHeight', 12, 'Estimated'),
    ('GuideThickness', 4, 'Estimated'),
    ('ScrewDiameter', 8, 'Estimated; threads omitted'),
    ('MotorWidth', 35, 'Published B35 variant; installed motor unknown'),
    ('MotorLength', 34, 'Published B35 variant; installed motor unknown'),
    ('CouplerLength', 20, 'Estimated'),
    ('HolePitchX', 24, 'Estimated carriage hole pitch'),
    ('HolePitchY', 24, 'Estimated carriage hole pitch'),
    ('HoleDiameter', 3.3, 'M4 tap-drill representation; thread omitted'),
]
for row, (name, value, note) in enumerate(values, 1):
    params.set(f'A{row}', name)
    params.set(f'B{row}', str(value))
    params.setAlias(f'B{row}', name)
    params.set(f'C{row}', note)
params.set('A19', 'BodyLength')
params.set('B19', '=Stroke + CarriageLength + 2 * EndLength + 2 * EndClearance')
params.setAlias('B19', 'BodyLength')
params.set('C19', 'Derived envelope; not a manufacturer dimension')

parts = []
def expr(obj, prop, value):
    obj.setExpression(prop, value)

def box(name, length, width, height, x, y, z):
    obj = doc.addObject('Part::Box', name)
    for prop, val in [('Length', length), ('Width', width), ('Height', height),
                      ('Placement.Base.x', x), ('Placement.Base.y', y),
                      ('Placement.Base.z', z)]:
        expr(obj, prop, val)
    parts.append(obj)
    return obj

P = 'Parameters.'
box('Base', P+'BodyLength', P+'Width', P+'BaseThickness', '0', '-Parameters.Width/2', '0')
for name, y in [('GuideLeft', '-Parameters.Width/2'),
                ('GuideRight', 'Parameters.Width/2-Parameters.GuideThickness')]:
    box(name, 'Parameters.BodyLength-2*Parameters.EndLength', P+'GuideThickness',
        P+'GuideHeight', P+'EndLength', y, P+'BaseThickness')
for name, x in [('MotorEndSupport', '0'), ('FarEndSupport', 'Parameters.BodyLength-Parameters.EndLength')]:
    box(name, P+'EndLength', P+'Width', 'Parameters.BaseThickness+Parameters.GuideHeight',
        x, '-Parameters.Width/2', '0')

def cylinder(name, radius, length, x, y, z, along_x=False):
    obj = doc.addObject('Part::Cylinder', name)
    for prop, val in [('Radius', radius), ('Height', length),
                      ('Placement.Base.x', x), ('Placement.Base.y', y), ('Placement.Base.z', z)]:
        expr(obj, prop, val)
    if along_x:
        obj.Placement.Rotation = App.Rotation(App.Vector(0,0,1), App.Vector(1,0,0))
    parts.append(obj)
    return obj

axis_z = 'Parameters.BaseThickness+Parameters.GuideHeight/2'
cylinder('LeadScrew', 'Parameters.ScrewDiameter/2', 'Parameters.BodyLength-2*Parameters.EndLength',
         P+'EndLength', '0', axis_z, True)
cylinder('Coupler', '6', P+'CouplerLength', '-Parameters.CouplerLength', '0', axis_z, True)
box('Motor_B35_Assumed', P+'MotorLength', P+'MotorWidth', P+'MotorWidth',
    '-Parameters.CouplerLength-Parameters.MotorLength', '-Parameters.MotorWidth/2',
    axis_z+'-Parameters.MotorWidth/2')
carriage_x = 'Parameters.EndLength+Parameters.EndClearance+Parameters.Position'
carriage_z = 'Parameters.BaseThickness+Parameters.GuideHeight'
carriage = box('CarriageBlank', P+'CarriageLength', P+'CarriageWidth', P+'CarriageHeight',
               carriage_x, '-Parameters.CarriageWidth/2', carriage_z)
for i, (sx, sy) in enumerate([(-1,-1), (-1,1), (1,-1), (1,1)]):
    hole = cylinder('EstimatedM4Hole'+str(i+1), 'Parameters.HoleDiameter/2', P+'CarriageHeight',
                    carriage_x+f'+Parameters.CarriageLength/2+({sx})*Parameters.HolePitchX/2',
                    f'({sy})*Parameters.HolePitchY/2', carriage_z)
    cut = doc.addObject('Part::Cut', 'CarriageCut'+str(i+1))
    cut.Base, cut.Tool = carriage, hole
    parts.remove(carriage)
    parts.remove(hole)
    parts.append(cut)
    carriage.Visibility = False
    hole.Visibility = False
    carriage = cut
carriage.Label = 'Carriage (estimated M4 hole pattern)'
doc.recompute()

# Validate export geometry and travel endpoints, not just file creation.
for position in (0, 150, 75):
    params.set('B2', str(position))
    doc.recompute()
    for obj in parts:
        assert not obj.Shape.isNull() and obj.Shape.isValid(), obj.Name
        assert len(obj.Shape.Solids) == 1 and obj.Shape.Volume > 0, obj.Name
    for obj in parts:
        if obj != carriage:
            assert carriage.Shape.common(obj.Shape).Volume < 1e-6, obj.Name
for obj in parts:
    obj.Visibility = True
doc.recompute()
doc.saveAs(str(HERE / 'FSK30_150mm_layout.FCStd'))
Part.export(parts, str(HERE / 'FSK30_150mm_layout.step'))
Mesh.export(parts, str(HERE / 'FSK30_150mm_layout.stl'))
loaded = Part.Shape()
loaded.read(str(HERE / 'FSK30_150mm_layout.step'))
assert loaded.isValid() and len(loaded.Solids) == len(parts)
report = {'units': 'mm', 'stroke': 150, 'carriage_position': 75,
          'solids': len(parts), 'step_roundtrip_valid': loaded.isValid(),
          'envelope_xyz': [loaded.BoundBox.XLength, loaded.BoundBox.YLength, loaded.BoundBox.ZLength],
          'travel_positions_checked': [0, 150, 75],
          'status': 'Simplified layout approximation; not verified against installed rail'}
(HERE / 'validation.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
