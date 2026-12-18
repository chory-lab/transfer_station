"""Prototype replacement stage. Run with FreeCAD's bundled Python.
Dimensions in mm; edit CONFIG and regenerate. See README before fabrication.
"""
from pathlib import Path
import csv, json, math
import FreeCAD as A
import Part, Mesh, MeshPart

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'printed_parts'
OUT.mkdir(exist_ok=True)
CONFIG = dict(stroke=150., carriage_min=90., position=75., base_thickness=12.,
              motor_length=40., motor_shaft_length=24.,
              nut_barrel_diameter=10., nut_length=15., nut_flange_thickness=3.,
              nut_pcd=16., nut_hole_angle=45.)
T = CONFIG['base_thickness']
Z = T+22  # SK10 + 2 mm shim; gives NEMA17 1 mm clearance above plate.
TOP = Z+13
C = CONFIG['carriage_min']+CONFIG['position']
V = A.Vector
doc = A.newDocument('Generic_Transfer_Stage')
items, moving, printed, holes = [], [], [], []
steel=(0.65,0.68,0.72); blue=(0.12,0.43,0.68); gold=(0.75,0.55,0.18)

def box(x,y,z,l,w,h): return Part.makeBox(l,w,h,V(x,y,z))
def cyl(x,y,z,r,h,axis='z'):
    return Part.makeCylinder(r,h,V(x,y,z),dict(x=V(1,0,0),y=V(0,1,0),z=V(0,0,1))[axis])
def ring(x,y,z,ro,ri,h,axis='x'):
    return cyl(x,y,z,ro,h,axis).cut(cyl(x,y,z,ri,h,axis))
def hexhole(x,y,z,af,h,axis='z'):
    r=af/math.sqrt(3)
    pts=[V(r*math.cos(a*math.pi/3),r*math.sin(a*math.pi/3),0) for a in range(6)]
    sh=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,0,h))
    if axis=='x': sh.rotate(V(0,0,0),V(0,1,0),90)
    sh.translate(V(x,y,z))
    return sh
def add(name,shape,kind='buy',move=False,color=steel,print_name=None):
    shape=shape.removeSplitter()
    assert shape.isValid() and len(shape.Solids)==1 and shape.Volume>0, name
    obj=doc.addObject('PartDesign::Feature',name)
    obj.Label=name.replace('_',' ')
    obj.Shape=shape
    obj.addProperty('App::PropertyString','Procurement').Procurement=kind
    obj.addProperty('App::PropertyBool','MovesWithCarriage').MovesWithCarriage=move
    items.append((obj,color))
    if move: moving.append(obj)
    if kind=='print': printed.append((obj,print_name or name))
    return obj
def base_hole(x,y,d,group): holes.append(dict(x=x,y=y,diameter=d,purpose=group))

# Deck-supported printable base. Datum at screw axis Y=0;
# X=0 is a design datum, plate's motor end is X=-100.
for x in (27,313):
    for y in (-36,36):
        for dy in (-16,16): base_hole(x,y+dy,5.5,'SK10 support')
for x in (-25,-13):
    for y in (-22,22): base_hole(x,y,4.5,'motor bracket')
for y in (-21,21): base_hole(12,y,4.5,'thrust block')
for x in (44,286):
    for y in (-9,9): base_hole(x,y,4.5,'end stop')
for x in (115,215):
    for y in (-10,10): base_hole(x,y,3.5,'existing mount; 12 mm spacer')
for x in (33,48,282,297): base_hole(x,60,3.5,'adjustable switch bracket')
for joint in (50,200):
    for x in (joint-12,joint+12):
        for y in (-44,44): base_hole(x,y,4.5,'base splice')
base=box(-100,-63.5,0,450,127,T)
for h in holes:
    base=base.cut(cyl(h['x'],h['y'],-1,h['diameter']/2,T+2))
    if h['purpose']!='base splice':
        af,depth={5.5:(8.3,4.5),4.5:(7.3,3.7),3.5:(5.9,2.9)}[h['diameter']]
        base=base.cut(hexhole(h['x'],h['y'],-.1,af,depth))
for joint in (50,200):
    for y in (-44,44):
        base=base.cut(box(joint-20.2,y-9.2,-.1,40.4,18.4,6.3))
        splice=box(joint-20,y-9,.2,40,18,6)
        for x in (joint-12,joint+12):
            splice=splice.cut(cyl(x,y,0,2.25,7)).cut(hexhole(x,y,.1,7.3,3.7))
        add(f'Base_splice_{joint}_{y}',splice,'print',color=blue,print_name='base_splice')
for i,x in enumerate((-100,50,200),1):
    add(f'Base_tile_{i}',base.common(box(x,-64,0,150,128,T)),'print',color=(.35,.44,.5))
# Adhesive silicone pads keep fasteners clear of the deck; support every tile.
for x in (-85,35,65,185,215,335):
    for y in (-54,54): add(f'Deck_pad_{x}_{y}',box(x-8,y-6,-6,16,12,6),color=(.2,.2,.2))

# Bought rods, SK10 supports and SCS10UU bearing envelopes, with real interfaces.
for y in (-36,36):
    add(f'Guide_10x300_{y}',cyl(20,y,Z,5,300,'x'))
    for x in (27,313):
        shim=box(x-7,y-21,T,14,42,2)
        sk=box(x-7,y-21,T+2,14,42,6).fuse(box(x-7,y-9,T+8,14,18,26.8))
        sk=sk.cut(cyl(x-8,y,Z,5,16,'x'))
        sk=sk.cut(box(x-8,y-.5,Z+5,16,1,14))
        for dy in (-16,16):
            shim=shim.cut(cyl(x,y+dy,T-1,2.75,4))
            sk=sk.cut(cyl(x,y+dy,T,2.75,9))
        add(f'SK10_{x}_{y}',sk)
        add(f'Support_shim_{x}_{y}',shim,'print',color=blue,print_name='support_shim')
    for dx in (-30,30):
        x=C+dx
        sc=box(x-17.5,y-20,Z-13,35,40,26).cut(cyl(x-18,y,Z,5,36,'x'))
        for hx in (-10.5,10.5):
            for hy in (-14,14): sc=sc.cut(cyl(x+hx,y+hy,TOP-10,2.1,11))
        add(f'SCS10UU_{dx}_{y}',sc,move=True)

# Unmachined screw: low-speed prototype, front fixed axial location, free far end.
add('TR8x2_300_lead_screw',cyl(-18,0,Z,4,300,'x'),color=steel)
add('Coupling_5_to_8_D18_L25',cyl(-33,0,Z,9,25,'x').cut(cyl(-33,0,Z,2.5,13,'x')).cut(cyl(-20,0,Z,4,12,'x')))
motor=box(-44-CONFIG['motor_length'],-21,Z-21,CONFIG['motor_length'],42,42)
motor=motor.fuse(cyl(-44,0,Z,11,2,'x')).fuse(cyl(-42,0,Z,2.5,CONFIG['motor_shaft_length']-2,'x'))
for y in (-15.5,15.5):
    for z in (Z-15.5,Z+15.5): motor=motor.cut(cyl(-49,y,z,1.25,6,'x'))
add('Existing_NEMA17_envelope',motor,'reuse',color=(.2,.22,.25))

# Motor bracket: 31 mm NEMA17 pattern, 22.6 mm pilot clearance, through bolts.
bracket=box(-44,-27,T,6,54,45).fuse(box(-44,-27,T,38,54,6))
bracket=bracket.cut(cyl(-45,0,Z,11.3,8,'x'))
for y in (-15.5,15.5):
    for z in (Z-15.5,Z+15.5): bracket=bracket.cut(cyl(-45,y,z,1.7,8,'x'))
for x in (-25,-13):
    for y in (-22,22): bracket=bracket.cut(cyl(x,y,T-1,2.25,8))
add('Motor_bracket',bracket,'print',color=blue)

# Two F8-16M thrust bearings carry bidirectional thrust independently of motor.
# Bulkhead holds stationary races; split collars bear on rotating races.
bulk=box(7,-14,T,10,28,38).fuse(box(5,-27,T,14,54,6))
bulk=bulk.cut(cyl(6,0,Z,5,12,'x'))
bulk=bulk.cut(cyl(6.9,0,Z,8.15,1.1,'x')).cut(cyl(16,0,Z,8.15,1.1,'x'))
for y in (-21,21): bulk=bulk.cut(cyl(12,y,T-1,2.25,8))
add('Thrust_bulkhead',bulk,'print',color=blue)
for x in (3,16): add(f'F8_16M_thrust_bearing_{x}',ring(x,0,Z,8,4,5))
for x in (-6,21): add(f'Split_collar_8mm_{x}',ring(x,0,Z,9,4,9))

# Single-piece carriage + nut boss; all bearing screws inserted from above.
car=box(C-50,-56,TOP,100,112,10).fuse(box(C-8,-14,Z-14,20,28,27))
# Side cam depresses a switch lever, then slides over it at constant height.
cam_points=[V(C-45,56,TOP+4),V(C-40,56,TOP-4),V(C+40,56,TOP-4),V(C+45,56,TOP+4)]
cam=Part.Face(Part.makePolygon(cam_points+[cam_points[0]])).extrude(V(0,9,0))
car=car.fuse(cam)
car=car.cut(cyl(C-9,0,Z,(CONFIG['nut_barrel_diameter']+.5)/2,22,'x'))
for a in range(4):
    angle=math.radians(CONFIG['nut_hole_angle']+a*90)
    y=CONFIG['nut_pcd']/2*math.cos(angle); z=Z+CONFIG['nut_pcd']/2*math.sin(angle)
    car=car.cut(cyl(C-9,y,z,1.8,22,'x')).cut(hexhole(C+9,y,z,5.9,3.1,'x'))
for dx in (-30,30):
    for y in (-36,36):
        for hx in (-10.5,10.5):
            for hy in (-14,14):
                car=car.cut(cyl(C+dx+hx,y+hy,TOP-1,2.75,12))
                car=car.cut(cyl(C+dx+hx,y+hy,TOP+3.5,5.25,7))
for x in (C-24,C+24):
    for y in (-8,8):
        car=car.cut(cyl(x,y,TOP-1,2.25,12)).cut(hexhole(x,y,TOP-.1,7.3,3.7))
for dx in (-7.5,7.5):
    for y in (-10.25,10.25): car=car.cut(cyl(C+dx,y,TOP-1,2.5,12))
add('Carriage',car,'print',True,blue)
flange_x=C-8-CONFIG['nut_flange_thickness']
nut=ring(flange_x,0,Z,11,4,CONFIG['nut_flange_thickness'])
nut=nut.fuse(ring(C-8,0,Z,CONFIG['nut_barrel_diameter']/2,4,CONFIG['nut_length']-CONFIG['nut_flange_thickness']))
for a in range(4):
    angle=math.radians(CONFIG['nut_hole_angle']+a*90)
    nut=nut.cut(cyl(flange_x-.1,8*math.cos(angle),Z+8*math.sin(angle),1.75,3.2,'x'))
add('TR8x2_flange_nut',nut,move=True,color=gold)

# Existing tray platform bolts to 15 x 20.5 pattern; four underside M4 nut traps.
adapter=box(C-30,-30,TOP+10,60,60,8)
for dx in (-7.5,7.5):
    for y in (-10.25,10.25):
        adapter=adapter.cut(cyl(C+dx,y,TOP+9,2.25,10)).cut(hexhole(C+dx,y,TOP+9.9,7.3,3.7))
for dx in (-24,24):
    for y in (-8,8):
        adapter=adapter.cut(cyl(C+dx,y,TOP+9,2.25,10))
        adapter=adapter.cut(cyl(C+dx,y,TOP+13,4,6))
add('Tray_adapter_15x20_5',adapter,'print',True,blue)

# Hard stops leave 2 mm beyond nominal stroke. They do not replace end switches.
for x,foot in [(35,35),(292,281)]:
    stop=box(foot,-14,T,14,28,6).fuse(box(x,-14,T,3,28,TOP+10-T))
    stop=stop.cut(cyl(x-1,0,Z,5.5,5,'x'))
    bx=44 if x==35 else 286
    for y in (-9,9): stop=stop.cut(cyl(bx,y,T-1,2.25,8))
    add(f'Hard_stop_{x}',stop,'print',color=(.85,.35,.12))

# General-purpose adjustable microswitch brackets. Slots accept M2 hardware;
# position and lever contact must be set against actual switches during assembly.
for start in (25,274):
    sh=box(start,57,T,32,14,4).fuse(box(start,67,T,32,4,40))
    for x in (start+8,start+23):
        slot=cyl(x-2,60,T-1,1.75,6).fuse(cyl(x+2,60,T-1,1.75,6)).fuse(box(x-2,58.25,T-1,4,3.5,6))
        sh=sh.cut(slot)
    for x in (start+10,start+19.5):
        slot=cyl(x,66,T+18,1.2,6,'y').fuse(cyl(x,66,T+32,1.2,6,'y')).fuse(box(x-1.2,66,T+18,2.4,6,14))
        sh=sh.cut(slot)
    add(f'Limit_switch_bracket_{start}',sh,'print',color=blue,print_name='limit_switch_bracket')

# Native reference meshes positioned by measured mounting holes; not in STEP.
for filename,offset,rotation in [
    ('Tray Platform.stl',V(C,0,TOP+18),None),
    ('Mount.stl',V(55,-35,-76),A.Rotation(V(0,0,1),90))]:
    mesh=Mesh.Mesh(str(ROOT.parent/filename))
    ref=doc.addObject('Mesh::Feature',filename.split('.')[0].replace(' ','_')+'_REFERENCE')
    ref.Mesh=mesh
    ref.Placement=A.Placement(offset,rotation or A.Rotation())
    ref.Visibility=False
doc.recompute()

# Check full moving assembly against fixed parts throughout travel.
fixed=[o for o,_ in items if o not in moving]
collisions=[]
for position in (0,25,50,75,100,125,150):
    for m in moving:
        sh=m.Shape.copy(); sh.translate(V(position-CONFIG['position'],0,0))
        for f in fixed:
            if sh.BoundBox.intersect(f.Shape.BoundBox):
                vol=sh.common(f.Shape).Volume
                if vol>1e-5: collisions.append((position,m.Name,f.Name,round(vol,4)))
assert not collisions, collisions
# Check all static/moving pairs at the assembled position, excluding reference meshes.
for i,(a,_) in enumerate(items):
    for b,_ in items[i+1:]:
        if a.Shape.BoundBox.intersect(b.Shape.BoundBox):
            vol=a.Shape.common(b.Shape).Volume
            assert vol<1e-5, (a.Name,b.Name,vol)

doc.saveAs(str(ROOT/'replacement_stage.FCStd'))
Part.export([o for o,_ in items],str(ROOT/'replacement_stage.step'))
seen=set()
for obj,name in printed:
    if name in seen: continue
    seen.add(name)
    sh=obj.Shape.copy()
    bb=sh.BoundBox; sh.translate(V(-bb.XMin,-bb.YMin,-bb.ZMin))
    Part.export([obj],str(OUT/(name+'.step')))
    mesh=MeshPart.meshFromShape(Shape=sh,LinearDeflection=.08,AngularDeflection=.2,Relative=False)
    assert mesh.isSolid(), name
    mesh.write(str(OUT/(name+'.stl')))
check=Part.Shape(); check.read(str(ROOT/'replacement_stage.step'))
assert check.isValid() and len(check.Solids)==len(items)
with (ROOT/'base_drilling.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=['x','y','diameter','purpose']); writer.writeheader(); writer.writerows(holes)
report=dict(config=CONFIG,solids=len(items),unique_prints=len(seen),
            valid_step_roundtrip=True,collision_free_travel_samples=[0,25,50,75,100,125,150],
            assembly_pairwise_overlap_mm3=0,base_holes=len(holes),
            tray_interface_height=TOP+18,shaft_center_height=Z,
            caveat='Nominal prototype geometry, excludes screws, switch bodies and reference meshes from collision checks')
(ROOT/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
(ROOT/'parameters.json').write_text(json.dumps(CONFIG,indent=2)+'\n')

# Standalone drawing and rendered preview, generated from actual solids.
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
fig=plt.figure(figsize=(14,6)); ax=fig.add_subplot(111,projection='3d')
all_polygons=[]; all_colors=[]
for obj,color in items:
    vertices,faces=obj.Shape.tessellate(.6)
    polygons=[[(vertices[i].x,vertices[i].y,vertices[i].z) for i in face] for face in faces]
    for poly in polygons:
        p=np.array(poly); normal=np.cross(p[1]-p[0],p[2]-p[0]); norm=np.linalg.norm(normal)
        shade=.55+.45*abs(np.dot(normal/max(norm,1e-12),np.array([.3,-.4,.866])))
        all_polygons.append(poly); all_colors.append(tuple(shade*v for v in color))
ax.add_collection3d(Poly3DCollection(all_polygons,facecolors=all_colors,edgecolors='none'))
ax.set(xlim=(-105,355),ylim=(-80,80),zlim=(0,90))
ax.set_box_aspect((460,160,90)); ax.view_init(elev=27,azim=-63)
ax.set_axis_off(); ax.set_title('150 mm travel replacement stage | NEMA 17 + TR8x2 + twin 10 mm shafts\nDeck-supported PLA base | Blue parts printed | Prototype design',fontsize=13)
fig.tight_layout(); fig.savefig(ROOT/'assembly_preview.png',dpi=160); plt.close(fig)
fig,ax=plt.subplots(figsize=(16,6))
ax.add_patch(plt.Rectangle((-100,-63.5),450,127,fill=False))
for h in holes:
    ax.add_patch(plt.Circle((h['x'],h['y']),h['diameter']/2,fill=False))
    ax.annotate(str(holes.index(h)+1),(h['x'],h['y']),xytext=(3,5),textcoords='offset points',fontsize=6)
ax.set_aspect('equal'); ax.set(xlim=(-110,360),ylim=(-80,80),xlabel='X (mm), plate left edge = -100',ylabel='Y (mm), centerline = 0')
ax.grid(alpha=.25); ax.set_title('450 x 127 x 12 mm modular PLA base | hole coordinates in base_drilling.csv | all through')
fig.tight_layout(); fig.savefig(ROOT/'base_drilling.pdf'); plt.close(fig)
print(json.dumps(report,indent=2))
