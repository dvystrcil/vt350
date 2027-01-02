# Renders the assembled bench kit (coat_hook_bench_fc.py).   blender -b -P cad/studies/coat_hook_bench_render.py -- <kit>/assembled <out dir, under $HOME: a snap Blender sees nothing else>
import bpy,json,math,os,sys
from mathutils import Vector
src,out=sys.argv[sys.argv.index("--")+1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
col=dict(frame=(.55,.40,.25),printed=(.10,.22,.32),accent=(.85,.42,.08),hardware=(.03,.03,.03))
for p in json.load(open(src+"/parts.json")):
    bpy.ops.wm.stl_import(filepath=src+"/"+p["file"]); o=bpy.context.object; o.name=p["label"]
    m=bpy.data.materials.new(p["label"]); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]; c=col[p["role"]]
    if p["label"]=="tube": c=(.9,.9,.88)
    b.inputs["Base Color"].default_value=(*c,1); b.inputs["Roughness"].default_value=.55; o.data.materials.append(m)
    if p["label"]=="cheek": b.inputs["Alpha"].default_value=.35
    o.select_set(True); bpy.ops.object.shade_auto_smooth(angle=.5) if hasattr(bpy.ops.object,"shade_auto_smooth") else None
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(.9,.93,.95,1); w.node_tree.nodes["Background"].inputs[1].default_value=.7
bpy.ops.object.light_add(type="SUN",rotation=(math.radians(-25),math.radians(25),0)); bpy.context.object.data.energy=2.2; bpy.context.object.data.angle=.15
sc.render.engine="CYCLES"; sc.cycles.samples=32; sc.cycles.use_denoising=True; sc.view_settings.view_transform="Standard"
try:
    pr=bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type="OPTIX"; pr.get_devices(); [setattr(d,"use",True) for d in pr.devices]; sc.cycles.device="GPU"
except Exception as e: print("cpu",e)
def view(n,loc,tgt,scale,size):
    c=bpy.data.cameras.new(n); c.type="ORTHO"; c.ortho_scale=scale; c.clip_end=5000; o=bpy.data.objects.new(n,c); sc.collection.objects.link(o)
    o.location=loc; z=(Vector(loc)-Vector(tgt)).normalized(); x=Vector((0,1,0)).cross(z).normalized(); y=z.cross(x)
    from mathutils import Matrix
    o.rotation_euler=Matrix((x,y,z)).transposed().to_euler(); sc.camera=o; sc.render.resolution_x,sc.render.resolution_y=size; sc.render.filepath=f"{out}/{n}.png"; bpy.ops.render.render(write_still=True)
view("whole",(315,590,1500),(315,590,0),770,(1540,640)); view("close",(-250,820,700),(95,625,10),330,(1300,1000))
