# NX journal: redraw stage (draw 2, 3, ...) - 2D axisymmetric section for Ansys.
# Journal arguments: stage=<folder> and any tool parameter, e.g.
#   stage=draw3 Rd=6.0 Rp=3.4 rp=2.0
# Defaults below are the 2nd draw (stage=draw2).
# Plane XY, Y = symmetry axis, X >= 0, units mm.
# BLANK = deformed cup of the 1st draw (fea/draw2/cup_profile.csv, written by
#         analysis/export_cup_profile.py). The cup is annealed between draws, so it
#         starts stress-free with the annealed brass curve.
# DIE / PUNCH = 2nd-draw tools. Bodies keep the names BLANK / DIE / PUNCH and the
# part is saved as fea/draw2/cupping_2d.prt so a duplicated Workbench system keeps
# its materials, contacts, loads and mesh settings after "Replace Geometry".
# Run in NX: Tools > Journal > Play (any part or none open).
# Then export by hand: File > Export > STEP, Data to Export: Sheets ON
#   -> fea/draw2/cupping_2d.stp
import math
import os
import sys
import NXOpen
import NXOpen.Features

# --- 2nd-draw tools (data/process_geometry.md) -----------------------------
Rd  = 7.25   # die bore radius (D14.5): diameter reduction 17.5 -> 14.5
rd  = 3.0    # die entry radius
Hd  = 10.0   # die height
Rdo = 14.0   # die outer radius
Rp  = 4.25   # punch radius (D8.5): wall clearance 3.0 mm (light ironing from ~3.3)
#             first try D9.5 (clearance 2.5, ~25 % ironing) failed at 12 mm stroke:
#             elements at the punch nose inverted -> excessive stretching (tear risk)
rp  = 3.0    # punch nose radius (R3, chosen in the 1st-draw study)
Hp  = 25.0   # punch length

STAGE = "draw2"
for _arg in " ".join(sys.argv[1:]).split():   # NX may pass all arguments as one string
    if "=" in _arg:
        _k, _v = _arg.split("=", 1)
        if _k == "stage":
            STAGE = _v
        elif _k in ("Rd", "rd", "Hd", "Rdo", "Rp", "rp", "Hp"):
            globals()[_k] = float(_v.replace(",", "."))
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), STAGE)
PROFILE = os.path.join(HERE, "cup_profile.csv")


def die_y(r):
    """Height of the die top surface (y = 0 plane, entry radius) at radius r."""
    if r >= Rd + rd:
        return 0.0
    if r <= Rd:
        return -1e9                      # bore: no support
    return -rd + math.sqrt(max(rd * rd - (Rd + rd - r) ** 2, 0.0))


def main():
    s = NXOpen.Session.GetSession()
    wp = s.Parts.Work
    lw = s.ListingWindow
    lw.Open()
    if wp is None:
        s.Parts.OpenBaseDisplay(os.path.join(os.path.dirname(HERE), "cupping_2d.prt"))
        wp = s.Parts.Work
    mark = s.SetUndoMark(NXOpen.Session.MarkVisibility.Visible, "Build redraw 2D")

    old = [f for f in wp.Features if isinstance(f, NXOpen.Features.BoundedPlane)]
    old += list(wp.Lines) + list(wp.Arcs)
    if old:
        s.UpdateManager.AddObjectsToDeleteList(old)
        s.UpdateManager.DoUpdate(mark)

    # --- cup profile -------------------------------------------------------
    pts = []
    with open(PROFILE) as f:
        next(f)
        for line in f:
            a, b = line.strip().split(",")
            pts.append((float(a), float(b)))

    # seat the cup on the die: lower it until it is GAP0 above the entry radius
    # (a small initial gap instead of exact touching: the faceted cup outline would
    #  otherwise penetrate the die arc slightly and distort elements in substep 1)
    GAP0 = 0.02
    gap = min(yp - die_y(xp) for xp, yp in pts) - GAP0
    pts = [(xp, yp - gap) for xp, yp in pts]
    # punch start: GAP0 above the highest cup point under the punch footprint
    # (the inner base is not perfectly flat after the 1st draw)
    axis_y = sorted(yp for xp, yp in pts if abs(xp) < 1e-6)
    base_in = [yp for xp, yp in pts if xp < Rp - rp + 1e-6 and yp < axis_y[-1] + 1.0]
    y_punch = max(base_in) + GAP0
    lw.WriteLine("Cup lowered by %.3f mm (%.2f mm above the die radius); punch nose at y = %.3f"
                 % (gap, GAP0, y_punch))

    def L(a, b):
        return wp.Curves.CreateLine(NXOpen.Point3d(float(a[0]), float(a[1]), 0.0),
                                    NXOpen.Point3d(float(b[0]), float(b[1]), 0.0))

    def A(c, r, a0, a1):
        return wp.Curves.CreateArc(NXOpen.Point3d(float(c[0]), float(c[1]), 0.0),
                                   NXOpen.Vector3d(1.0, 0.0, 0.0),
                                   NXOpen.Vector3d(0.0, 1.0, 0.0),
                                   float(r), math.radians(a0), math.radians(a1))

    blank = [L(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]

    die = [L((Rd, -Hd), (Rdo, -Hd)), L((Rdo, -Hd), (Rdo, 0.0)),
           L((Rdo, 0.0), (Rd + rd, 0.0)),
           A((Rd + rd, -rd), rd, 90, 180),
           L((Rd, -rd), (Rd, -Hd))]

    t = y_punch
    punch = [L((0.0, t), (Rp - rp, t)),
             A((Rp - rp, t + rp), rp, -90, 0),
             L((Rp, t + rp), (Rp, t + Hp)), L((Rp, t + Hp), (0.0, t + Hp)),
             L((0.0, t + Hp), (0.0, t))]

    for name, curves in (("BLANK", blank), ("DIE", die), ("PUNCH", punch)):
        try:
            feat = bounded_plane(wp, curves)
            for b in feat.GetBodies():
                b.SetName(name)
            lw.WriteLine("%s: OK" % name)
        except Exception as e:
            lw.WriteLine("%s: FAILED -> %s" % (name, e))
            return

    prt = os.path.join(HERE, "cupping_2d.prt")
    try:
        if os.path.normcase(wp.FullPath) != os.path.normcase(prt):
            wp.SaveAs(prt)
        else:
            wp.Save(NXOpen.BasePart.SaveComponents.TrueValue, NXOpen.BasePart.CloseAfterSave.FalseValue)
        lw.WriteLine("Part saved as: %s" % prt)
    except Exception as e:
        # NX refuses SaveAs onto an existing file; the STEP export below uses the
        # displayed geometry, so the stage can go on (the journal rebuilds the part).
        lw.WriteLine("Part NOT saved (%s) - geometry is still correct on screen" % e)
    lw.WriteLine("%s: die bore D%.2f (entry R%g), punch D%.2f (nose R%g), clearance %.2f mm"
                 % (STAGE, 2 * Rd, rd, 2 * Rp, rp, Rd - Rp))
    lw.WriteLine("Now export: File > Export > STEP (Data to Export: Sheets ON) -> %s"
                 % os.path.join(HERE, "cupping_2d.stp"))


def bounded_plane(wp, curves):
    bb = wp.Features.CreateBoundedPlaneBuilder(NXOpen.Features.BoundedPlane.Null)
    sec = None
    for name in ("BoundingCurves", "BoundingCurve", "Section", "BoundaryCurves"):
        if hasattr(bb, name):
            sec = getattr(bb, name)
            break
    if sec is None:
        for name in dir(bb):
            if name.startswith("_"):
                continue
            try:
                v = getattr(bb, name)
            except Exception:
                continue
            if isinstance(v, NXOpen.Section):
                sec = v
                break
    sec.SetAllowedEntityTypes(NXOpen.Section.AllowTypes.OnlyCurves)
    rule = wp.ScRuleFactory.CreateRuleCurveDumb(curves)
    sec.AddToSection([rule], curves[0], NXOpen.NXObject.Null, NXOpen.NXObject.Null,
                     NXOpen.Point3d(0.0, 0.0, 0.0), NXOpen.Section.Mode.Create, False)
    feat = bb.CommitFeature()
    bb.Destroy()
    return feat


if __name__ == "__main__":
    main()
