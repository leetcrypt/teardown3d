"""Runs inside FreeCAD (offscreen GUI). Opens the STEP, records what FreeCAD sees, saves FCStd + a picture."""
import json, os, traceback
import FreeCAD as App
out = os.environ["T3D_OUT"]; step = os.environ["T3D_STEP"]; res = {"errors": []}
try:
    import FreeCADGui as Gui
    import Import, ImportGui
    doc = App.newDocument("model")
    ImportGui.insert(step, "model")
    doc.recompute()
    labels, solids, invalid, vol = [], 0, [], 0.0
    for o in doc.Objects:
        labels.append(o.Label)
        s = getattr(o, "Shape", None)
        if o.TypeId != "Part::Feature" or s is None or s.isNull(): continue
        for k in s.Solids:
            solids += 1; vol += k.Volume
            if not k.isValid(): invalid.append(o.Label)
    res.update(labels=labels, solids=solids, invalid=invalid, volume=vol, freecad=".".join(App.Version()[:3]))
    doc.saveAs(os.path.join(out, "model.FCStd"))
    json.dump(res, open(os.path.join(out, "freecad.json"), "w"), indent=1)   # before drawing: GL can kill the process
    try:
        v = Gui.getDocument("model").activeView(); v.setAnimationEnabled(False); v.viewIsometric(); Gui.updateGui(); v.fitAll(); v.saveImage(os.path.join(out, "freecad.png"), 1200, 800, "White")
    except Exception as e: res["errors"].append("image: %r" % e)
except Exception: res["errors"].append(traceback.format_exc())
json.dump(res, open(os.path.join(out, "freecad.json"), "w"), indent=1)
os._exit(0)
