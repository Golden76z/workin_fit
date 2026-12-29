"""personnage + squelette + une action par exercice -> models/workin_fit_character.blend et .glb (maillage allege)"""
import os,sys,numpy as np,bpy,render,assemble
os.makedirs('models',exist_ok=True); FPS=60
def actions(ao):
    for ex in assemble.C:
        act=bpy.data.actions.new(f'{ex} {assemble.C[ex][0]}'); act.use_fake_user=True
        ao.animation_data_create(); ao.animation_data.action=act
        runs,_=assemble.sequence(ex); t=0.; T=[]; ids=[]
        for i,ms in runs+[[runs[0][0],0]]:
            T.append(t); ids.append(i)
            if ms>runs[1][1]*1.5: T.append(t+(ms-runs[1][1])*FPS/1000); ids.append(i)      # pause tenue
            t+=ms*FPS/1000
        cache={}; prev={}; D={b.name:[] for b in ao.pose.bones}
        for i in ids:
            if i not in cache:
                render.setpose(ao,render.posefor(ex,i)); cache[i]={b.name:(np.array(b.location),np.array(b.rotation_quaternion)) for b in ao.pose.bones}
            for n,(l,q) in cache[i].items():
                if n in prev and prev[n]@q<0: q=-q
                prev[n]=q; D[n].append(np.r_[l,q])
        for n,v in D.items():
            v=np.array(v)
            for k in range(7):
                fc=act.fcurve_ensure_for_datablock(ao,f'pose.bones["{n}"].'+('location' if k<3 else 'rotation_quaternion'),index=k if k<3 else k-3)
                fc.keyframe_points.add(len(T)); fc.keyframe_points.foreach_set('co',np.c_[T,v[:,k]].ravel().astype('f'))
                for p in fc.keyframe_points: p.interpolation='LINEAR'
                fc.update()
    ao.animation_data.action=bpy.data.actions[0]; bpy.context.scene.frame_set(0)
render.STYLE='mix'; S,ao=render.build('cardio_001',(960,540),18); S.render.fps=FPS; actions(ao)
S.frame_end=int(bpy.data.actions[0].frame_range[1])
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('models/workin_fit_character.blend'),compress=True)
# --- glb : memes os et actions, maillage decime, couleurs simples
COL=dict(body='peau',shorts='short',tank='haut',band='accent',hair='cheveux',shoe='chaussure',sole='accent')
for o in [o for o in S.objects if o.type!='ARMATURE' and o.parent is not ao]: bpy.data.objects.remove(o)
for o in [o for o in S.objects if o.type=='MESH']:
    n=o.name; o.data.materials.clear(); o.data.materials.append(render.mat('glb_'+n,render.lin(render.PAL[COL[n]] if n in COL else dict(glint='FFFFFF').get(n,'2A2038')),.7)[0])
    for m in list(o.modifiers):
        if m.type!='ARMATURE': o.modifiers.remove(m)
    if len(o.data.polygons)>4000:
        m=o.modifiers.new('d','DECIMATE'); m.ratio=.10; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_move_to_index(modifier='d',index=0); bpy.ops.object.modifier_apply(modifier='d')
    if o.data.color_attributes: 
        for a in list(o.data.color_attributes): o.data.color_attributes.remove(a)
bpy.ops.export_scene.gltf(filepath=os.path.abspath('models/workin_fit_character.glb'),export_format='GLB',export_animation_mode='ACTIONS',export_force_sampling=False,export_all_influences=False)
print('actions',len(bpy.data.actions),'faces glb',sum(len(o.data.polygons) for o in S.objects if o.type=='MESH'))
