# YourWeather_Felt.blend -> web set. Usage: blender python convert_felt.py -- <hq|desk|mobile>
# The felt puppets' look is procedural (cloth tone, painted eyes, noise nap, hair particles), which glTF can't carry,
# so bake.py first bakes each puppet's color and normal (with the felt nap) into textures; this swaps them in.
import bpy,re,time,sys,os
from mathutils import kdtree
Q=sys.argv[-1];t0=time.time()
P={'hq':dict(g=.6,j=.5,col=4096,oth=2048,q=90,out='yourweather_set_hq.glb',draco=False,prot=1e-5,vf=10),
   'desk':dict(g=.3,j=.3,col=2048,oth=1024,q=82,out='yourweather_set.glb',draco=False,prot=1e-5,vf=10),
   'mobile':dict(g=.09,j=.045,col=1024,oth=512,q=75,out='yourweather_set_mobile.glb',draco=True,prot=2e-3,vf=3)}[Q]
bpy.ops.wm.open_mainfile(filepath='/mnt/user-data/uploads/YourWeather_Felt.blend')
sc=bpy.context.scene;sc.frame_set(1)
def log(*a):print(f"[{time.time()-t0:5.0f}s]",*a,flush=True)
BAKE='/home/claude/felt/'
def felt(obj,tag):
    o=bpy.data.objects[obj]
    for m in list(o.modifiers):
        if m.type=='PARTICLE_SYSTEM':o.modifiers.remove(m)
    for slot in o.material_slots:
        m=slot.material
        if 'Meshy' not in m.name:continue
        nt=m.node_tree;nt.nodes.clear()
        out=nt.nodes.new('ShaderNodeOutputMaterial');bs=nt.nodes.new('ShaderNodeBsdfPrincipled')
        c=nt.nodes.new('ShaderNodeTexImage');c.image=bpy.data.images.load(BAKE+tag+'_color.png');c.image.name=tag+'_felt_color'
        n=nt.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(BAKE+tag+'_normal_fix.png');n.image.colorspace_settings.name='Non-Color';n.image.name=tag+'_felt_normal'
        nm=nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(c.outputs['Color'],bs.inputs['Base Color']);nt.links.new(n.outputs['Color'],nm.inputs['Color']);nt.links.new(nm.outputs['Normal'],bs.inputs['Normal'])
        bs.inputs['Roughness'].default_value=.85;bs.inputs['Metallic'].default_value=0;nt.links.new(bs.outputs['BSDF'],out.inputs['Surface'])
    log('felt material',obj)
felt('MOUTH RIG | Gus visemes','gus');felt('MOUTH RIG | June visemes','june')
for nm in('Gus4.jpg','Gus5.png','Gus6.png','June4.jpg','June5.png','June6.png'):
    if nm in bpy.data.images:bpy.data.images.remove(bpy.data.images[nm])

def slim(name,ratio):
    src=bpy.data.objects[name];me=src.data;keys=me.shape_keys
    if keys.animation_data:keys.animation_data.action=None
    kb=keys.key_blocks;basis=kb['Basis']
    for k in kb[1:]:k.value=0
    n=len(me.vertices);bco=[basis.data[i].co.copy() for i in range(n)]
    deltas={k.name:[k.data[i].co-bco[i] for i in range(n)] for k in kb[1:]}
    moving=[i for i in range(n) if any(d[i].length>P['prot'] for d in deltas.values())]
    d=src.copy();d.data=me.copy();bpy.context.collection.objects.link(d);d.shape_key_clear()
    vg=d.vertex_groups.new(name='keep_face');vg.add(moving,1.0,'REPLACE')
    md=d.modifiers.new('dec','DECIMATE');md.ratio=ratio;md.vertex_group='keep_face';md.invert_vertex_group=True;md.vertex_group_factor=P['vf']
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
    log(nm,"verts",n,"->",len(d.data.vertices),"faces",len(d.data.polygons),'protected',len(moving))
slim('MOUTH RIG | Gus visemes',P['g'])
slim('MOUTH RIG | June visemes',P['j'])
for o in list(bpy.data.objects):
    if o.name.startswith('Isobar'):bpy.data.objects.remove(o)
for a in bpy.data.objects:
    if a.type=='ARMATURE' and a.animation_data:a.animation_data.action=None
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='SUBSURF':m.levels=min(m.levels,1);m.render_levels=min(m.render_levels,1)
def join(prefix):
    obs=[o for o in bpy.data.objects if o.type=='MESH' and re.sub(r'\.\d+$','',o.name)==prefix and not o.parent]
    if len(obs)<2:return
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();log("joined",prefix,len(obs))
for p in['Window','Broadleaf','Stalk','Tower','Cove','Mullion','Walnut leg']:join(p)
for img in bpy.data.images:
    if not img.size[0]:continue
    lim=P['col'] if re.search(r'felt_color|exec-1058',img.name) else P['oth']
    w,h=img.size
    if max(w,h)>lim:s=lim/max(w,h);img.scale(int(w*s),int(h*s));log("scaled",img.name,(w,h),"->",tuple(img.size))
out='/home/claude/felt/'+P['out']
kw=dict(export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=7,export_draco_position_quantization=14,export_draco_normal_quantization=10,export_draco_texcoord_quantization=12,export_draco_generic_quantization=10) if P['draco'] else {}
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_apply=True,export_cameras=True,export_lights=False,
  export_animations=False,export_morph=True,export_morph_normal=False,export_skins=True,export_rest_position_armature=False,
  export_image_format='JPEG',export_image_quality=P['q'],export_yup=True,export_texcoords=True,export_normals=True,export_materials='EXPORT',**kw)
log("exported",P['out'],round(os.path.getsize(out)/1e6,1),"MB")
