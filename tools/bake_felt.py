import bpy,sys,time
t0=time.time();f,obj,tag,res=sys.argv[-4],sys.argv[-3],sys.argv[-2],int(sys.argv[-1])
bpy.ops.wm.open_mainfile(filepath=f)
S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=1;S.render.bake.margin=12
o=bpy.data.objects[obj]
for m in list(o.modifiers):
    if m.type=='PARTICLE_SYSTEM':o.modifiers.remove(m)
for k in o.data.shape_keys.key_blocks:k.value=0
bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def target(name,size):
    im=bpy.data.images.new(name,size,size,alpha=False,float_buffer=False)
    for slot in o.material_slots:
        nt=slot.material.node_tree;n=nt.nodes.new('ShaderNodeTexImage')
        n.image=im if 'Meshy' in slot.material.name else bpy.data.images.new(name+'_x_'+slot.material.name,64,64);nt.nodes.active=n
    return im
for kind in ('COLOR','NORMAL'):
    im=target(f'{tag}_{kind.lower()}',res)
    if kind=='NORMAL':im.colorspace_settings.name='Non-Color';bpy.ops.object.bake(type='NORMAL',normal_space='TANGENT')
    else:bpy.ops.object.bake(type='DIFFUSE',pass_filter={'COLOR'})
    im.filepath_raw=f'/home/claude/felt/{tag}_{kind.lower()}.png';im.file_format='PNG';im.save()
    print('baked',kind,round(time.time()-t0),'s',flush=True)
