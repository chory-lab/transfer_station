# Deck-supported transfer stage — prototype revision A

Replacement for the FUYU actuator using the existing NEMA 17, Raspberry Pi,
and A4988 or DM542. The design uses purchased linear-motion parts and printed
PLA structure. No custom-machined metal parts are required. It is an independent
design inspired by the simple screw-driven carriage architecture of
[Poseidon](https://github.com/pachterlab/poseidon), not a reproduction of its CAD.

**Status: dimensioned prototype design, not physically built or qualified.**
The 150 mm stroke is the user's assumption, not a measurement of the old system.
Use the fit checks below before committing to prints or installing on the robot.

![Assembly](assembly_preview.png)

## Files

- `replacement_stage.FCStd`: separate named solids and hidden reference meshes
  of the existing tray platform and mount. Show the reference meshes in FreeCAD
  to inspect their placement. Purchased parts are simplified envelopes with
  mounting interfaces; threads, fasteners, bearing internals and switch bodies
  are omitted.
- `replacement_stage.step`: neutral CAD assembly, millimeters.
- `printed_parts/`: individual STL files and corresponding STEP solids.
  STL coordinates have been translated onto Z=0; orient as described below.
- `build_stage.py`: reproducible CAD source using FreeCAD 1.1's Python.
  The `CONFIG` dictionary controls the listed fit assumptions. Other dimensions
  are explicit in the source. This is not a fully constrained sketch model;
  editing a number in FreeCAD does not automatically redesign the assembly.
- `parameters.json`: snapshot of the generator settings, not an input file.
- `BOM.csv`: shopping list, quantities, matching dimensions and source links.
- `base_drilling.csv` and `base_drilling.pdf`: coordinate reference for printed
  holes, also useful if converting to a continuous stock base later. The PDF
  is a dimension reference, not a 1:1 drilling template.
- `validation.json`: results of solid, mesh, interference and STEP checks.

Regenerate from this repository in PowerShell:

```powershell
& 'C:\Program Files\FreeCAD 1.1\bin\python.exe' '3D Files\Generic Transfer Stage\build_stage.py'
```

## Layout and interfaces

| Item | Dimension / behavior |
|---|---|
| Travel | 150 mm, carriage center X=90 to 240 |
| Screw | TR8x2, single start, 2 mm lead, 300 mm long, unmachined ends |
| Guidance | Two 10 x 300 mm hardened shafts, 72 mm apart, four SCS10UU blocks |
| Base | Three 150 x 127 x 12 mm tiles; combined 450 x 127 mm |
| Overall nominal footprint | 450 x 134.5 mm including switch brackets |
| Guide axis | 34 mm above base underside |
| Tray mounting plane | 65 mm above base underside, nominally 71 mm above deck with 6 mm pads |
| Existing tray interface | Four M4 holes on 15 x 20.5 mm pattern |
| Optional old mount interface | Four holes on 100 x 20 mm pattern |
| Hard-stop contact | Approximately 2 mm past either nominal travel endpoint |

X runs along travel, Y across the shafts and Z upward. The base spans X=-100
to 350 and Y=-63.5 to 63.5. Datum dimensions in the CSV are absolute assembly
coordinates, not distances from the plate edge (add 100 to X for that).

The tray and mount patterns were extracted from horizontal sections of this
repository's original STL files. Tray holes are centered at (+/-7.5, +/-10.25).
Mount holes are at original coordinates X=25/45, Y=-160/-60. Physical prints may
differ. The optional mount reference is placed 12 mm below the base, representing
spacers that are **not installed in the default deck-supported assembly**.

The old tray platform adds 50.5 mm to the mounting-plane height. Its uppermost
features would therefore be about 121.5 mm above the deck. Check the required
plate handoff height and the robot's swept volume; this is not yet a confirmed
drop-in height replacement. The rail can be printed and bench-tested before
designing a different-height tray platform if the handoff needs one.

## Why this construction

The deck carries the base and payload weight. Twelve small silicone pads support
the three base tiles independently. Four recessed splice plates align the tiles
and hold the joints together; they do not form a cantilever beam. Keep all pads
in contact with the deck. Anchor the assembled base to approved deck fixtures
or clamps: rubber feet alone are not repeatable robot registration. The robot
deck's mounting pattern is unknown, so no deck-specific bolt pattern is claimed.

PLA is suitable for trying this room-temperature, supported layout. Use metal
nuts in the provided pockets and avoid overtightening; check for clamp relaxation
after cycling. Keep the motor's heat from softening its bracket. A warmer site
or appreciable long-term deformation calls for a different printed material or
a stock base/motor bracket. Neither PLA stiffness nor life has been measured.

The shafts remain steel even with a plastic base. With a 286 mm support span,
10 mm shaft diameter, steel E=200 GPa and a centered 0.5 kg total moving load,
a simple two-beam estimate gives about 0.012 mm shaft deflection. This excludes
printed-part compliance and bearing clearance. At a 60 mm transverse load offset,
the same simplified model gives about 0.033 mm on the more heavily loaded shaft.
These estimates motivate the geometry; they are not a tested load rating.
Start qualification at no more than 0.5 kg total moving mass, including carriage,
tray platform, tray and filled plate.

The screw drives the carriage but does not support the tray. Opposed F8-16M
thrust bearings and two clamp collars locate the screw axially, so the motor
coupler is not the thrust restraint. The screw's far end is free. This avoids
requiring a precision bearing journal on an unmachined threaded screw and is
intended for slow travel (initially 60 rpm / 2 mm/s). The thread crests are not
a precision shaft seat: verify collar grip, end play and runout on the actual
screw. Do not assume a smooth-shaft collar's published holding force applies.
This is the principal untested mechanical detail of the low-machining design.

## Purchased-part interfaces to check

Supplier examples and matching specifications are in `BOM.csv`; equivalents
from McMaster, Misumi or other suppliers are fine **when these interfaces match**.
The numbers are not invented McMaster part numbers.

- Motor: 42 mm face, 31 mm mounting square, 22 mm pilot, 5 mm shaft. The modeled
  body is 40 mm long and shaft protrusion is 24 mm. NEMA 17 alone does not specify
  body length or shaft length. The coupler needs sufficient grip at both ends
  with a gap between shaft tips. Change the motor/bracket X placement if needed.
- SCS10UU: 35 mm along travel, 40 mm wide, 26 mm tall, axis 13 mm below its top,
  four M5 mounting holes on 21 mm along-travel x 28 mm transverse pattern.
  Do not substitute a rotary pillow block sold merely as a "10 mm bearing".
- SK10: 14 mm along travel, 42 mm base width, shaft axis 20 mm above mounting
  surface, two mounting holes 32 mm apart. The 2 mm printed shims are intentional:
  they keep the motor body clear of the base.
- Nut: supplier specifies 22 mm flange OD and 16 mm mounting-hole distance.
  CAD assumes that is a 16 mm pitch circle with four holes at 45-degree offsets.
  **Confirm the drawing or delivered nut**, including assumed 10 mm barrel OD,
  15 mm overall length and 3 mm flange thickness. The boss has 10.5 mm clearance
  and M3 bolt holes / captive-nut pockets. It is not for a spring anti-backlash nut.
- Thrust bearings: F8-16M, 8 mm shaft-washer bore, 8.2 mm housing-washer bore,
  16 mm OD, 5 mm total thickness. Orient the larger-bore washers against the
  bulkhead and the smaller-bore washers against the rotating collars.
- Collar: 8 mm bore, 18 mm OD, 9 mm width (e.g. Ruland MCL-8-SS).
  The model shows its clearance envelope, not its clamp screw.

Sources for dimensions: [SK10 manufacturer table](https://www.mysamick.com/English/product/goods_list.asp?lcode=E1&mcode=03&sg=6),
[Samick SC catalog](https://www.bearing.co.il/wp-content/uploads/2025/02/SAMICK-Linear-Bushing-Linear-Motion-System.pdf),
[lead screw and nut](https://www.zyltech.com/8mm-t8x2-trapezoidal-acme-lead-screw-w-brass-nut-pre-cut-lengths-150mm-2000mm/),
[F8-16M manufacturer dimensions](https://www.ezo-brg.co.jp/english/product/spec.php?eid=02422&unit=mm),
[coupler](https://www.omc-stepperonline.com/5mm-8mm-flexible-coupling-18x25mm-cnc-stepper-motor-shaft-coupler-st-fc04),
[collar](https://www.ruland.com/mcl-8-ss.html).

## Printing and assembly

Start with 0.2 mm layers, 5-6 walls, 6 top/bottom layers and 40-50% infill;
use dense local infill around fasteners and bearing seats. These are starting
settings, not tested strength specifications. Print one small nut-pocket part
first to check the printer's clearance. Clear holes by hand if needed.

| File stem | Qty | Orientation / notes |
|---|---:|---|
| Base_tile_1, Base_tile_2, Base_tile_3 | 1 each | Flat, underside down; bridge the underside nut pockets and splice recesses or use removable support |
| base_splice | 4 | Flat; nut pockets toward bed, removable support if needed |
| support_shim | 4 | Flat; keep all four thicknesses equal |
| Motor_bracket | 1 | Broad vertical motor face on bed; supports for the foot as needed |
| Thrust_bulkhead | 1 | Large side face on bed; support recesses as needed |
| Carriage | 1 | Top plate face on bed, nut boss upward; support horizontal boss bore and side cam |
| Tray_adapter_15x20_5 | 1 | Flat; check captive-nut pocket fit |
| Hard_stop_35, Hard_stop_292 | 1 each | Foot on bed |
| limit_switch_bracket | 2 | Foot on bed |

1. Insert base nuts from below. Bolt the four splice plates into their recessed
   pockets, joining the tiles on a flat surface. Fit the twelve 6 mm pads so the
   base is evenly supported. Keep all fastener ends above the pads' contact plane.
2. Fit SK10 supports loosely with their shims. Slide two bearing blocks onto
   each shaft, then fit the shafts. Lay a straightedge across both shaft tops.
3. Insert the carriage's four adapter nuts and four nut-boss M3 nuts. Attach all
   four bearing blocks to the carriage. M5 screw heads sit in counterbores;
   the inner four must remain below the tray adapter. Tighten progressively while
   sliding the carriage by hand, then clamp the shafts. It must move freely
   through the entire stroke without the screw connected.
4. Fit the brass nut to the boss with four M3 bolts. Feed the screw through it.
   Fit motor, coupling, thrust bulkhead, opposed bearings and collars. Set axial
   play by bringing collars gently against the bearing stack, without a large
   preload. Align the screw to the traveling nut with the mount screws loose,
   then tighten. Turn it by hand at both stroke limits to find binding.
5. Install the tray adapter's four captive M4 nuts, then bolt the adapter to the
   carriage. Bolt the original tray platform onto its 15 x 20.5 mm pattern.
   Check screw tips do not bottom out. Original STL holes are nominally 4 mm and
   may need clearing for M4 screws.
6. Install hard stops and adjustable switch brackets. An integrated side cam on
   the carriage is intended to sweep over the levers of two low-current
   SS-01GL-style microswitches. Brackets have a 9.5 mm screw spacing, M2 clearance,
   vertical slots and small horizontal adjustment. Mirror the switches so their
   levers face inward. Set actual trip positions by hand before powering the motor.
   Check the cam contacts the lever, clears the case and does not exceed the
   switch's allowed overtravel. Switch bodies/lever kinematics are not modeled or
   validated; bracket or cam adjustment may be needed for the delivered switches.
7. Clamp/register the base to the deck, and verify handoff height and robot
   clearance with the actual tray. The old 100 x 20 mm mounting interface remains
   available if a mounting adapter is useful, but it is not needed for deck support.

## Controller settings and commissioning

For a 1.8-degree motor and 2 mm/revolution screw:

| Driver setting | Pulses/mm | Pulses for 150 mm |
|---|---:|---:|
| 200 pulses/rev | 100 | 15,000 |
| 400 pulses/rev (half-step) | 200 | 30,000 |
| 1,600 pulses/rev | 800 | 120,000 |

Verify the motor's step angle; a 0.9-degree motor changes these numbers for a
given microstep setting. Formula: pulses/mm = actual input pulses/revolution
divided by screw lead. Screw pitch is not a substitute for lead on a multi-start screw.

The existing application selects half stepping and defaults to 26,000 pulses.
With this screw and a 200-step motor that would move **130 mm**, not 150 mm.
Its pulse period includes two sleeps, so `step_delay=0.00125` gives an ideal
400 pulses/s, approximately **2 mm/s**, and about 75 seconds for 150 mm.
Python/GPIO and logging overhead can make the actual move slower.

Keep the motor's current limit matched to its rating. DM542 microstepping is set
on the driver, not by the application's mode-pin selection. Existing motor code
does not implement an acceleration ramp. Start with short moves at the existing
slow rate; do not assume a faster requested speed will start reliably.

**No controller behavior was changed by this mechanical design.** In particular,
`A4988.py` currently has its physical limit-switch checks commented out. Adding
switch brackets does not make the system homed or travel-limited. Wire and
implement directional limit handling and a homing procedure before unattended
robot use; retain the ability to move away from a tripped end switch.

For bench qualification: test 10 mm moves (2,000 half-step pulses), measure
actual distance, then measure reversal backlash. Test the full stroke empty,
then with the intended filled plate. Record return error over at least 50 cycles,
check collar migration and fastener relaxation, and confirm both switches stop
motion before the hard stops. Use a consistent approach direction when assessing
handoff repeatability. Set acceptance tolerances from the robot/incubator handoff,
which is not specified in this repository; no repeatability rating is claimed.

## Validation limits

The generator checks each modeled solid, checks all modeled-part intersections
at the displayed position, checks moving-vs-fixed intersections at seven travel
positions, checks exported STLs are closed, and reimports the STEP assembly.
It does not simulate threads, screws/washers/nuts, switch lever motion, payload
deflection, motor torque curves, creep or the robot's clearance envelope. The
reference meshes are excluded from the automatic solid collision checks.
The work establishes a coherent prototype to review and build, not a certified
replacement or a demonstrated match to the original FUYU's accuracy.
