# FSK30 reference layout — assumed 150 mm stroke

This is a simplified, independently constructed assembly for visual layout of
the existing transfer station. It is **not a manufacturer model or a verified
replica of the installed hardware**. Actual stroke is not recorded in the repo.
The user selected 150 mm for this reference (5.91 inches; one foot is 304.8 mm).

- `FSK30_150mm_layout.FCStd`: editable FreeCAD model. Change the Parameters
  spreadsheet's Stroke and Position cells; keep Position between 0 and Stroke.
- `FSK30_150mm_layout.step`: nine separate solids for CAD assembly placement.
- `FSK30_150mm_layout.stl`: visual mesh of the assembly, not a printable design.
- `build_model.py`: regenerates the default files using FreeCAD's bundled Python.
- `validation.json`: geometry and STEP round-trip results.

X is the travel axis, Y is transverse, and Z is up. The origin is the motor-side
end of the rail base, centered across its width, on its underside. The motor
extends into negative X. The carriage is at half travel (75 mm).

The default overall envelope is 278 x 40 x 35.5 mm, with a 224 mm rail body.
These are derived from estimates, not measured FSK30 dimensions. A 150 mm stroke
does not mean a 150 mm overall assembly.

## Sources and assumptions

[FUYU's TraceParts listing](https://www.traceparts.com/en/product/fuyu-technology-micro-linear-actuator-fsk30e300bcb35?Product=90-29072022-036935)
specifies a 30 mm nominal width and a 35 x 34 mm motor for its B35 variant.
[FUYU's catalog](https://www.fuyumall.com/shop/goods/a98rk4w0vd) lists 150 mm stroke
options. Neither establishes the installed system's exact configuration.

The project's main README specifies four M4 screws between the tray platform
and carriage. This model uses four unthreaded 3.3 mm holes as a symbolic M4
tap-drill representation; their 24 x 24 mm spacing is **estimated**.
Do not manufacture a mating part from that pattern without measurement.

All remaining dimensions, extrusion profile, end supports, screw diameter,
coupler, and carriage shape are estimated. Threads, internal bearings, motor
fasteners, base mounting holes, wiring, and limit switches are omitted.
The installed motor variant is unknown.

## Validation

The generator checks that each exported part is a valid solid, that the carriage
does not overlap the other modeled solids at both travel limits and mid-travel,
and that reimporting STEP preserves all nine valid solids. These checks establish
model integrity only, not agreement with the physical rail.

In FreeCAD, spreadsheet changes update the native model. STEP and STL exports
are snapshots; export them again after changing parameters.
