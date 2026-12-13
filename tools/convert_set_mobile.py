import bpy,re,time
from mathutils import Vector,kdtree
t0=time.time()
bpy.ops.wm.open_mainfile(filepath='YourWeather_Curved.blend')
sc=bpy.context.scene;sc.frame_set(1)
def log(*a):print(f"[{time.time()-t0:5.0f}s]",*a,flush=True)

# ---------- puppets: decimate (protecting the face), keep bone weights, carry shape keys over ----------
def slim(name,ratio):
    src=bpy.data.objects[name];me=src.data;keys=me.shape_keys
    if keys.animation_data:keys.animation_data.action=None
    kb=keys.key_blocks;basis=kb['Basis']
    for k in kb[1:]:k.value=0
    n=len(me.vertices);bco=[basis.data[i].co.copy() for i in range(n)]
    deltas={k.name:[k.data[i].co-bco[i] for i in range(n)] for k in kb[1:]}
    moving=[i for i in range(n) if any(d[i].length>2e-3 for d in deltas.values())]
    d=src.copy();d.data=me.copy();bpy.context.collection.objects.link(d);d.shape_key_clear()
    vg=d.vertex_groups.new(name='keep_face');vg.add(moving,1.0,'REPLACE')
    md=d.modifiers.new('dec','DECIMATE');md.ratio=ratio;md.vertex_group='keep_face';md.invert_vertex_group=True;md.vertex_group_factor=3
    bpy.context.view_layer.objects.active=d
    while d.modifiers.find('dec')>0:bpy.ops.object.modifier_move_up(modifier='dec')
    bpy.ops.object.modifier_apply(modifier='dec');d.vertex_groups.remove(d.vertex_groups['keep_face'])
    kd=kdtree.KDTree(n)
    for i,c in enumerate(bco):kd.insert(c,i)
    kd.balance()
    near=[kd.find(v.co)[1] for v in d.data.vertices]
    d.shape_key_add(name='Basis',from_mix=False)
    for kn,dl in deltas.items():
        sk=d.shape_key_add(name=kn,from_mix=False)
        for j,v in enumerate(d.data.vertices):sk.data[j].co=v.co+dl[near[j]]
    for p in d.data.polygons:p.use_smooth=True
    nm=src.name;bpy.data.objects.remove(src);d.name=nm
    log(nm,"verts",n,"->",len(d.data.vertices),"faces",len(d.data.polygons))
slim('MOUTH RIG | Gus visemes',.12)
slim('MOUTH RIG | June visemes',.06)
# puppet bodies (no mouth shapes): plain decimate, before the armature so bone weights carry over
for o in list(bpy.data.objects):
    if o.type=='MESH' and 'textured surface' in o.name and not o.data.shape_keys:
        n=len(o.data.vertices);md=o.modifiers.new('dec','DECIMATE');md.ratio=0.15
        bpy.context.view_layer.objects.active=o
        while o.modifiers.find('dec')>0:bpy.ops.object.modifier_move_up(modifier='dec')
        bpy.ops.object.modifier_apply(modifier='dec')
        for p in o.data.polygons:p.use_smooth=True
        log(o.name,"body verts",n,"->",len(o.data.vertices))
# the studio hides the 3D pressure lines (they're drawn on the screen now), so don't ship them
for o in list(bpy.data.objects):
    if o.name.startswith('Isobar'):bpy.data.objects.remove(o)
for a in bpy.data.objects:
    if a.type=='ARMATURE' and a.animation_data:a.animation_data.action=None  # keep the static seated pose, no baked clip

# ---------- set: lighter subdivision, merged static pieces ----------
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='SUBSURF':m.levels=min(m.levels,1);m.render_levels=min(m.render_levels,1)
for o in bpy.data.objects:
    if o.type=='CURVE' and o.name.startswith('Isobar'):o.data.resolution_u=min(o.data.resolution_u,6);o.data.bevel_resolution=min(o.data.bevel_resolution,1)
def join(prefix):
    obs=[o for o in bpy.data.objects if o.type=='MESH' and re.sub(r'\.\d+$','',o.name)==prefix and not o.parent]
    if len(obs)<2:return
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();log("joined",prefix,len(obs))
for p in['Window','Broadleaf','Stalk','Tower','Cove','Mullion','Walnut leg']:join(p)

# ---------- textures: web sizes ----------
for img in bpy.data.images:
    if not img.size[0]:continue
    lim=1024 if re.search(r'4\.jpg$|exec-1058',img.name) else 512
    w,h=img.size
    if max(w,h)>lim:s=lim/max(w,h);img.scale(int(w*s),int(h*s));log("scaled",img.name,(w,h),"->",tuple(img.size))

out='assets/set/yourweather_set_mobile.glb'
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_apply=True,export_cameras=True,export_lights=False,
  export_animations=False,export_morph=True,export_morph_normal=False,export_skins=True,export_rest_position_armature=False,
  export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=7,export_draco_position_quantization=14,export_draco_normal_quantization=10,export_draco_texcoord_quantization=12,export_draco_generic_quantization=10,export_image_format='JPEG',export_image_quality=75,export_yup=True,export_texcoords=True,export_normals=True,export_materials='EXPORT')
import os;log("exported",round(os.path.getsize(out)/1e6,1),"MB")
