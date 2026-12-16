"""blender -b -P blender_scene.py -- <run>"""
import json, math, sys
from pathlib import Path
import bmesh, bpy, mathutils
run = Path(sys.argv[sys.argv.index("--") + 1]); out = run / "08-render"
asm = json.loads((run / "06-assemble/assembly.json").read_text()); I = asm["instances"]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(run / "06-assemble/assembly.glb"))
ob = {o.name: o for o in bpy.data.objects if o.name in I}
moving = [i["explode"]["order"] for i in I.values() if i["explode"]["distance"] > 0]; stages = max(moving, default=0) + 1; F = 24
def disp(k, T):
    e = I[k]["explode"]; f = min(1, max(0, T - e["order"])) * e["distance"]; b = disp(e["follow"], T) if e.get("follow") else [0, 0, 0]
    return [x + f * v for x, v in zip(b, e["vector"])]
for me in {o.data for o in ob.values()}:
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
base = {k: o.location.copy() for k, o in ob.items()}; sc = bpy.context.scene
bpy.context.view_layer.update(); w0 = {k: o.matrix_world.translation.copy() for k, o in ob.items()}
# parents carry the mm->m scale; express the mm displacement in each object's parent space
def local(o, d):
    m = (o.parent.matrix_world if o.parent else mathutils.Matrix()).to_3x3().inverted(); return m @ (mathutils.Vector(d) * .001)
for s in range(stages + 1):
    for k, o in ob.items():
        o.location = base[k] + local(o, disp(k, s)); o.keyframe_insert("location", frame=1 + s * F)
sc.frame_start, sc.frame_end = 1, 1 + stages * F
sc.frame_set(sc.frame_end); bpy.context.view_layer.update()
delta = {k: [round(x * 1000, 3) for x in (o.matrix_world.translation - w0[k])] for k, o in ob.items()}
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.82, .85, .84, 1); bg.inputs[1].default_value = .7
L = bpy.data.lights.new("key", "SUN"); L.energy = 3; L.angle = .2; lo = bpy.data.objects.new("key", L); lo.rotation_euler = (.7, -.35, .3); sc.collection.objects.link(lo)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.lens = 60; sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1280, 900; sc.view_settings.view_transform = "Standard"
dev = "CPU"
if __import__("os").environ.get("T3D_DEVICE", "").upper() == "CPU":
    sc.cycles.device = "CPU"; sc.cycles.samples = 24          # CPU fallback (GPU queue busy): never probe the GPU
else:
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        for t in ("OPTIX", "CUDA"):
            pr.compute_device_type = t; pr.get_devices()
            if any(d.type == t for d in pr.devices):
                for d in pr.devices: d.use = d.type == t
                sc.cycles.device = "GPU"; dev = t; break
    except Exception as e: print("gpu:", e)
for name, fr in (("assembled", 1), ("exploded", sc.frame_end)):
    sc.frame_set(fr); bpy.context.view_layer.update()
    pts = [o.matrix_world @ mathutils.Vector(c) for o in ob.values() for c in o.bound_box]
    ctr = sum(pts, mathutils.Vector()) / len(pts); lo_ = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]; ctr = mathutils.Vector([(a + c) / 2 for a, c in zip(lo_, hi)])
    r = max((p - ctr).length for p in pts); d = mathutils.Vector((-.75, -1, .55)).normalized(); cam.location = ctr + d * r * 5.2
    cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.clip_start, cam.data.clip_end = r / 50, r * 50
    sc.render.filepath = str(out / f"{name}.png"); bpy.ops.render.render(write_still=True)
sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=str(out / "model.blend"))
(out / "blender.json").write_text(json.dumps({"objects": list(ob), "delta_mm": delta, "device": dev, "blender": bpy.app.version_string}, indent=1))
