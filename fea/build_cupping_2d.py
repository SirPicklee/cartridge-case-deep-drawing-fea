# NX journal: cupping stage (1st draw) - 2D axisymmetric cross-section for Ansys.
# Plane XY, Y = symmetry axis, all geometry at X >= 0, units mm.
# Creates three sheet bodies (BLANK, DIE, PUNCH) and saves the part in fea/.
# Run in NX: Tools > Journal > Play, with cupping_2d.prt open (sketch finished).
# Re-running replaces the previous geometry.
# Journal arguments (optional) override parameters, e.g. "rp=3" or "rp=5 rd=4".
# A non-default run is saved in a subfolder, e.g. fea/rp3/cupping_2d.prt. The part keeps
# the name cupping_2d so the Ansys body names (cupping_2d|BLANK ...) stay the same and
# Workbench "Replace Geometry" keeps all materials, contacts, loads and mesh settings.
import math
import os
import sys
import NXOpen
import NXOpen.Features

# --- process geometry (data/process_geometry.md) ---------------------------
t      = 3.3    # blank thickness
Rb     = 12.0   # blank radius (D24)
Rd     = 8.75   # die bore radius (D17.5)
rd     = 3.0    # die entry radius
Hd     = 10.0   # die height
Rd_out = 14.0   # die outer radius
Rp     = 5.1    # punch radius (D10.2)
rp     = 1.5    # punch nose radius
Hp     = 15.0   # punch length

DEFAULTS = dict(t=t, Rb=Rb, Rd=Rd, rd=rd, Hd=Hd, Rd_out=Rd_out, Rp=Rp, rp=rp, Hp=Hp)
overrides = {}
for arg in " ".join(sys.argv[1:]).split():   # NX may pass all arguments as one string
    if "=" in arg:
        k, v = arg.split("=", 1)
        if k in DEFAULTS:
            overrides[k] = float(v.replace(",", "."))
globals().update(overrides)
TAG = "".join("%s%g" % (k, v) for k, v in sorted(overrides.items()))  # e.g. "rp3" 


def main():
    s = NXOpen.Session.GetSession()
    wp = s.Parts.Work
    if wp is None:  # nothing open: start from the baseline part next to this script
        base_prt = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cupping_2d.prt")
        s.Parts.OpenBaseDisplay(base_prt)
        wp = s.Parts.Work
    lw = s.ListingWindow
    lw.Open()
    mark = s.SetUndoMark(NXOpen.Session.MarkVisibility.Visible, "Build cupping 2D")

    # remove previous run
    old = [f for f in wp.Features if isinstance(f, NXOpen.Features.BoundedPlane)]
    old += list(wp.Lines) + list(wp.Arcs)
    if old:
        s.UpdateManager.AddObjectsToDeleteList(old)
        s.UpdateManager.DoUpdate(mark)

    def L(a, b):
        return wp.Curves.CreateLine(NXOpen.Point3d(float(a[0]), float(a[1]), 0.0),
                                    NXOpen.Point3d(float(b[0]), float(b[1]), 0.0))

    def A(c, r, a0, a1):  # angles in degrees, counter-clockwise from +X
        return wp.Curves.CreateArc(NXOpen.Point3d(float(c[0]), float(c[1]), 0.0),
                                   NXOpen.Vector3d(1.0, 0.0, 0.0),
                                   NXOpen.Vector3d(0.0, 1.0, 0.0),
                                   float(r), math.radians(a0), math.radians(a1))

    blank = [L((0, 0), (Rb, 0)), L((Rb, 0), (Rb, t)),
             L((Rb, t), (0, t)), L((0, t), (0, 0))]

    die = [L((Rd, -Hd), (Rd_out, -Hd)), L((Rd_out, -Hd), (Rd_out, 0)),
           L((Rd_out, 0), (Rd + rd, 0)),
           A((Rd + rd, -rd), rd, 90, 180),
           L((Rd, -rd), (Rd, -Hd))]

    punch = [L((0, t), (Rp - rp, t)),
             A((Rp - rp, t + rp), rp, -90, 0),
             L((Rp, t + rp), (Rp, t + Hp)), L((Rp, t + Hp), (0, t + Hp)),
             L((0, t + Hp), (0, t))]

    for name, curves in (("BLANK", blank), ("DIE", die), ("PUNCH", punch)):
        try:
            feat = bounded_plane(wp, curves)
            for b in feat.GetBodies():
                b.SetName(name)
            lw.WriteLine("%s: OK" % name)
        except Exception as e:
            lw.WriteLine("%s: FAILED -> %s" % (name, e))
            return

    # save part in fea/
    here = os.path.dirname(os.path.abspath(__file__))
    if TAG:
        here = os.path.join(here, TAG)
        if not os.path.isdir(here):
            os.makedirs(here)
    prt = os.path.join(here, "cupping_2d.prt")
    if os.path.normcase(wp.FullPath) != os.path.normcase(prt):
        wp.SaveAs(prt)
        lw.WriteLine("Part saved as: %s" % prt)
    else:
        wp.Save(NXOpen.BasePart.SaveComponents.TrueValue, NXOpen.BasePart.CloseAfterSave.FalseValue)
    # Export by hand (journal export of sheet bodies was unreliable in NX 2606):
    #   File > Export > STEP, AP214, "Data to Export" tab: Sheets ON
    #   -> fea/cupping_2d.stp   (Parasolid export fails with "Could Not Open File")
    lw.WriteLine("Parameters: " + ", ".join("%s=%g" % (k, globals()[k]) for k in DEFAULTS))
    lw.WriteLine("Now export: File > Export > STEP (Data to Export: Sheets ON) -> %s" % os.path.join(here, "cupping_2d.stp"))


def bounded_plane(wp, curves):
    bb = wp.Features.CreateBoundedPlaneBuilder(NXOpen.Features.BoundedPlane.Null)
    sec = None
    for name in ("BoundingCurves", "BoundingCurve", "Section", "BoundaryCurves"):
        if hasattr(bb, name):
            sec = getattr(bb, name)
            break
    if sec is None:  # fall back: any Section-typed property of the builder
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
    if sec is None:
        raise RuntimeError("no Section on builder; attributes: %s"
                           % ", ".join(n for n in dir(bb) if not n.startswith("_")))
    sec.SetAllowedEntityTypes(NXOpen.Section.AllowTypes.OnlyCurves)
    rule = wp.ScRuleFactory.CreateRuleCurveDumb(curves)
    sec.AddToSection([rule], curves[0], NXOpen.NXObject.Null, NXOpen.NXObject.Null,
                     NXOpen.Point3d(0.0, 0.0, 0.0), NXOpen.Section.Mode.Create, False)
    feat = bb.CommitFeature()
    bb.Destroy()
    return feat


if __name__ == "__main__":
    main()
