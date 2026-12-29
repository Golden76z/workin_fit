STYLE='doux'
SURBRILLANCE=False   # True = muscles sollicites en violet
import bpy,sys,os,time,numpy as np
from mathutils import Matrix,Vector
import poses; from model import J,BONES,seg
from poses import REST
c=np.load('char.npz'); MU=list(c['muscles'])
EX=dict( # fonction, muscles principaux, secondaires, camera(pos,cible,focale), images
 legs_001=(poses.squat,['quads','glutes'],['hamstrings'],((3.3,3.0,1.40),(-.03,0,.90),40),26),
 push_008=(poses.pushup,['chest','triceps'],['shoulders'],((2.2,3.3,1.15),(-.06,0,.36),62),24),
 pull_015=(poses.row,['back','biceps'],['forearms'],((-2.5,3.75,1.7),(-.17,0,.93),41),26),
 core_001=(poses.plank,['abs','obliques'],['lowerBack'],((1.9,3.5,.95),(-.13,0,.24),62),24),
 cardio_001=(poses.jack,['shoulders','calves'],[],((4.7,1.35,1.35),(0,0,1.02),43),12))
FL=(1.95,3.4,1.15)
EX2=dict( # fonction, camera, N, type : pp aller-retour | alt gauche puis droite | cyc boucle
 legs_006=(poses.lunge,((2.6,3.6,1.30),(-.20,0,.92),39.5),17,'alt'),
 legs_012=(poses.bridge,(FL,(-.17,0,.28),60),20,'pp'),
 push_002=(poses.pushinc,((2.1,3.5,1.25),(-.17,0,.59),47),22,'pp'),
 core_007=(poses.deadbug,((1.75,3.4,1.35),(-.03,0,.34),55),16,'alt'),
 core_008=(poses.birddog,((1.95,3.4,1.10),(-.16,0,.36),52),16,'alt'),
 cardio_014=(poses.dance,((4.6,1.2,1.35),(0,0,.95),43),15,'pp'),
 push_001=(poses.pushfull,((2.0,3.5,1.10),(-.12,0,.30),56),22,'pp'),
 pull_001=(poses.invrow,((1.7,3.8,.98),(.03,0,.44),52),22,'pp'),
 legs_020=(poses.stepup,((1.75,3.95,1.40),(-.02,0,1.02),33.5),20,'alt'),
 core_004=(poses.bicycle,((1.75,3.4,1.35),(.04,0,.36),53),18,'pp'),
 legs_003=(poses.pistol,((2.7,3.6,1.30),(.08,0,.90),40),19,'alt'),
 legs_019=(poses.skatersq,((2.5,3.7,1.30),(-.03,0,.92),40),18,'alt'),
 legs_018=(poses.sldl,((2.2,3.9,1.30),(-.06,0,.92),39.5),18,'alt'),
 legs_023=(poses.cossack,((4.6,1.0,1.40),(-.05,0,.83),39),19,'pp'),
 push_010=(poses.hindu,((1.9,3.6,1.15),(-.08,0,.46),48),34,'cyc'),
 push_017=(poses.clap,((2.0,3.5,1.10),(-.12,0,.32),53),26,'cyc'),
 core_014=(poses.bear,((2.0,3.5,1.20),(-.06,0,.36),51),13,'half'),
 core_015=(poses.crab,((2.0,3.5,1.20),(-.03,0,.40),51),13,'half'),
 core_016=(poses.wipers,((3.31,1.76,2.00),(.02,0,.38),45),19,'pp'),
 pull_009=(poses.revplank,((1.8,3.6,1.10),(-.08,0,.36),50),16,'pp'),
 push_014=(poses.dipsd,((1.2,4.0,1.35),(-.03,0,.60),45),20,'pp'),
 push_012=(poses.tappush,((2.6,3.1,1.10),(-.12,0,.29),53),32,'idx'),
 core_010=(poses.vup,((1.75,3.5,1.25),(-.02,0,.42),44),20,'pp'),
 core_019=(poses.sidelift,((1.55,3.7,1.15),(-.16,0,.60),44),18,'pp'),
 cardio_004=(poses.burpee,((2.2,3.9,1.35),(-.21,0,.97),32.5),31,'idx'),
 cardio_006=(poses.star,((4.6,1.1,1.35),(0,0,1.05),36),15,'pp'),
 cardio_005=(poses.skater,((4.6,1.0,1.40),(-.05,0,.86),39),17,'half'),
 legs_025=(poses.wallpulse,((3.1,3.3,1.35),(-.02,0,.70),46),10,'pp'),
 pull_003=(poses.snowangel,((1.9,3.0,1.90),(-.10,0,.12),50),20,'pp'),
 pull_004=(poses.ytw_i,((2.2,2.8,2.00),(-.08,0,.12),50),17,'idx'),
 legs_010=(poses.calf,((3.4,3.0,1.15),(0,0,.97),39.5),18,'pp'),
 legs_011=(poses.calf1,((3.4,3.0,1.15),(0,0,.97),39.5),20,'alt'),
 legs_007=(poses.walklunge,((2.3,3.9,1.30),(-.02,0,.90),40),19,'half'),
 legs_008=(poses.jumplunge,((2.5,3.8,1.30),(0,0,.95),39),16,'half'),
 legs_004=(poses.bulgarian,((2.2,3.9,1.30),(-.10,0,.86),41),20,'pp'),
 core_005=(poses.russian,((3.1,2.9,1.30),(.02,0,.43),54),16,'pp'),
 core_006=(poses.flutter,((1.75,3.4,1.20),(.03,0,.24),52),9,'pp'),
 core_011=(poses.toetouch,((1.75,3.5,1.30),(-.12,0,.52),46),18,'pp'),
 push_013=(poses.dips,((2.3,3.5,1.25),(-.03,0,.60),45),20,'pp'),
 cardio_009=(poses.boxing,((3.5,2.7,1.45),(.10,0,.91),39),32,'cyc'),
 push_003=(poses.decline,((2.0,3.6,1.30),(-.22,0,.36),48),20,'pp'),
 push_005=(poses.widepush,((2.5,3.2,1.30),(-.12,0,.27),53),20,'pp'),
 push_009=(poses.archer,((2.9,2.8,1.45),(-.10,0,.25),52),15,'alt'),
 push_011=(poses.spider,((2.0,3.5,1.30),(-.12,0,.29),54),15,'alt'),
 legs_021=(poses.sumo,((4.1,2.2,1.40),(-.03,0,.91),41),20,'pp'),
 legs_002=(poses.jsquat,((3.3,3.0,1.40),(-.03,0,1.02),35.5),30,'cyc'),
 legs_009=(poses.sidelunge,((4.6,1.1,1.40),(-.05,0,.90),39),16,'alt'),
 legs_013=(poses.bridge1,((1.95,3.4,1.15),(-.12,0,.36),50),20,'alt'),
 core_013=(poses.pjack,((2.0,3.5,1.35),(-.12,0,.28),53),10,'pp'),
 cardio_002=(poses.hiknees,((3.7,2.7,1.35),(0,0,.96),41),13,'pp'),
 core_002=(poses.sideplank,((1.55,3.7,1.15),(-.13,0,.60),44),14,'pp'),
 core_003=(poses.climber,((2.0,3.5,1.10),(-.08,0,.32),56),13,'pp'),
 core_009=(poses.hollow,((1.6,3.5,1.10),(-.02,0,.27),48),14,'pp'),
 core_012=(poses.revcrunch,((1.75,3.4,1.25),(-.14,0,.45),47),20,'pp'),
 core_018=(poses.dog,((1.9,3.6,1.15),(-.10,0,.47),48),22,'pp'),
 core_020=(poses.updown,((2.0,3.5,1.10),(-.10,0,.30),54),36,'cyc'),
 push_006=(poses.pike,((1.9,3.6,1.15),(-.10,0,.49),48),20,'pp'),
 pull_013=(poses.onerow,((-2.5,3.75,1.7),(-.13,0,.93),41),24,'alt'),
 pull_011=(poses.isohold,((4.0,2.7,1.45),(-.06,0,1.10),34),18,'cyc'),
 pull_017=(poses.negative,((4.0,2.7,1.45),(-.06,0,1.06),33),46,'cyc'),
 pull_016=(poses.ausrow,((1.9,3.7,1.15),(.03,0,.44),50),22,'pp'),
 pull_019=(poses.widerow,((2.5,3.3,1.35),(.03,0,.44),49),22,'pp'),
 pull_020=(poses.closerow,((1.9,3.7,1.15),(.03,0,.44),50),22,'pp'),
 pull_018=(poses.revfly,((3.2,1.9,1.45),(-.10,0,.12),50),14,'pp'),
 pull_014=(poses.towelrow,((-2.5,3.75,1.7),(-.13,0,.93),41),22,'pp'),
 push_019=(poses.hspu,((-3.5,2.9,1.30),(.0,0,1.09),34),20,'pp'),
 push_020=(poses.divebomb,((1.9,3.6,1.15),(-.08,0,.46),48),26,'pp'),
 cardio_011=(poses.fastfeet,((3.9,2.4,1.35),(-.02,0,.86),41),6,'half'),
 core_017=(poses.lsit,((2.3,3.3,1.20),(.14,0,.48),47),18,'pp'),
 legs_024=(poses.jtuck,((3.3,3.0,1.40),(-.03,0,1.08),32.5),42,'cyc'),
 pull_005=(poses.wallangel,((4.1,1.9,1.55),(-.12,0,1.03),39),18,'pp'),
 pull_010=(poses.wallslide,((-1.35,4.15,1.65),(.08,0,1.05),39),18,'pp'),
 pull_006=(poses.yraise,((2.3,2.8,1.45),(-.05,0,.12),50),14,'pp'),
 pull_007=(poses.traise,((2.3,2.8,1.45),(-.12,0,.12),50),14,'pp'),
 pull_012=(poses.revwalk,((1.8,3.6,1.10),(-.08,0,.36),50),13,'half'),
 push_016=(poses.pseudo,((2.0,3.5,1.10),(-.12,0,.30),56),20,'pp'),
 cardio_010=(poses.rope,((4.4,1.9,1.35),(0,0,.99),43),15,'cyc'))
for k,(f,cam,N,ty) in EX2.items(): EX[k]=(f,[],[],cam,2*N-1 if ty=='alt' else 2*N if ty=='half' else N)
_S=None
def _low(p,part):
    '''point le plus bas de la surface (semelle gauche, semelle droite) ou (cheveux)'''
    global _S
    if _S is None:
        _S={}
        for o in('sole','hair'):
            v,w=c[o+'_v'][::5],c[o+'_w'][::5]; _S[o]=(np.c_[v,np.ones(len(v))],w,v[:,1]>=0)
    M=poses.solve(p)[0]; T=np.stack([M[b] for b in BONES]); v,w,l=_S[part]; z=np.einsum('vb,bj,vj->v',w,T[:,2],v); return (z[l].min(),z[~l].min()) if part=='sole' else z.min()
def posefor(ex,i,log=None):
    '''pose brute puis correction : ni semelle ni tete sous le sol'''
    p=_posefor(ex,i); ch=False
    if ex not in EX2 and ex!='cardio_001': return p
    for _ in range(6):
        z=_low(p,'sole'); d=[max(0,-.012-x) for x in z]
        if max(d)<.002: break
        ch=True; q=dict(p)
        for k,s in enumerate(('_L','_R')):
            if d[k]>0: b=dict(q.get(s,{})); b['ank']=np.asarray(b.get('ank',p.get('ank')),float)+np.array([0,0,d[k]]); q[s]=b
        p=q
    for _ in range(40):
        if _low(p,'hair')>-.006: break
        ch=True; p=dict(p)
        if 'RH' in p: break
        p['ph']-=1.0
    if log is not None and ch: log.append(i)
    return p
def _posefor(ex,i):
    if ex not in EX2: return EX[ex][0](i/(EX[ex][4]-1))
    f,_,N,ty=EX2[ex]
    if ty=='idx': return f(i)
    if ty=='cyc': return f(i/N)
    if ty=='half': return f(i/N) if i<N else dict(poses.swap(f((i-N)/N)),miroir=True)
    return f(i/(N-1)) if i<N else poses.swap(f((i-N+1)/(N-1)))
def lin(h):
    r=[int(h[i:i+2],16)/255 for i in(0,2,4)]; return tuple(x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in r)+(1,)
BG=lin('12101F')
def halo(nt,sock):
    tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Location'].default_value=(-.5*1.78,-.55,0); mp.inputs['Scale'].default_value=(1.78,1,0); nt.links.new(tc.outputs['Window'],mp.inputs[0])
    ln=nt.nodes.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; nt.links.new(mp.outputs[0],ln.inputs[0]); mr=nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; mr.inputs[1].default_value=.0; mr.inputs[2].default_value=.80; nt.links.new(ln.outputs['Value'],mr.inputs[0])
    mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; cs=[x for x in mx.inputs if x.type=='RGBA']; cs[0].default_value=lin('352C5C'); cs[1].default_value=BG; nt.links.new(mr.outputs[0],mx.inputs[0]); nt.links.new([x for x in mx.outputs if x.type=='RGBA'][0],sock)
def mat(name,col,rough=.5,**k):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=col; b.inputs['Roughness'].default_value=rough
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=v
    return m,b
PAL=dict(peau='C2968F',short='2F2A47',haut='D9D2EC',accent='7C6CC0',cheveux='43365F',chaussure='E6E1F3')
def cel(m):
    """aplats 3 tons : ombrage Lambert -> rampe dure (Cycles: normale . direction de lumière)"""
    nt=m.node_tree; b=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); out=next(x for x in nt.nodes if x.type=='OUTPUT_MATERIAL')
    g=nt.nodes.new('ShaderNodeNewGeometry'); dt=nt.nodes.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; dt.inputs[1].default_value=CELDIR; nt.links.new(g.outputs['Normal'],dt.inputs[0])
    cr=nt.nodes.new('ShaderNodeValToRGB'); e=cr.color_ramp.elements; cr.color_ramp.interpolation='LINEAR'; e[0].position=.0; e[0].color=(.40,.33,.62,1); e[1].position=.05; e[1].color=(.96,.95,.97,1)
    nt.links.new(dt.outputs['Value'],cr.inputs[0])
    mu=nt.nodes.new('ShaderNodeVectorMath'); mu.operation='MULTIPLY'; bc=b.inputs['Base Color']
    if bc.links: nt.links.new(bc.links[0].from_socket,mu.inputs[0])
    else: mu.inputs[0].default_value=tuple(bc.default_value)[:3]
    nt.links.new(cr.outputs[0],mu.inputs[1]); em=nt.nodes.new('ShaderNodeEmission'); nt.links.new(mu.outputs[0],em.inputs[0]); 
    if STYLE=='cel': nt.links.new(em.outputs[0],out.inputs[0]); return
    e[1].position=.16; e[0].position=-.0; e[0].color=(.50,.40,.66,1)      # terminateur adouci
    mx=nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value=.52; nt.links.new(b.outputs[0],mx.inputs[1]); nt.links.new(em.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],out.inputs[0])
CELDIR=(.70,-.35,.62)
def build(ex,res,spp):
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; fn,pri,sec,cam,_=EX[ex]
    arm=bpy.data.armatures.new('Rig'); ao=bpy.data.objects.new('Rig',arm); S.collection.objects.link(ao); bpy.context.view_layer.objects.active=ao
    bpy.ops.object.mode_set(mode='EDIT'); par=dict(spine='pelvis',chest='spine',neck='chest',head='neck')
    chain=dict(uarm='clav',uarm2='uarm',farm='uarm2',fwrist='farm',hand='fwrist',fing='hand',shin='thigh',foot='shin',toe='foot')
    for b in BONES:
        e=arm.edit_bones.new(b); e.head=REST[b][0]; e.tail=REST[b][1]; e.align_roll(Vector(REST[b][2][:,0]))
        k=b[:-2]
        p=par.get(b) if b[-2:] not in('_L','_R') else(chain[k]+b[-2:] if k in chain else dict(clav='chest',thigh='pelvis')[k])
        if p: e.parent=arm.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    def muscle(name,base,rough,c2,c1,glow,**k):
        skin,b=mat(name,lin(base),rough,**k); nt=skin.node_tree; at=nt.nodes.new('ShaderNodeVertexColor'); at.layer_name='Muscles'; sp=nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(at.outputs[0],sp.inputs[0]); prev=None
        for i,cl in((1,c2),(0,c1)):
            mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; cs=[x for x in mx.inputs if x.type=='RGBA']; co=[x for x in mx.outputs if x.type=='RGBA'][0]
            nt.links.new(sp.outputs[i],mx.inputs[0]); cs[1].default_value=lin(cl); cs[0].default_value=lin(base)
            if prev: nt.links.new(prev,cs[0])
            prev=co
        nt.links.new(prev,b.inputs['Base Color']); b.inputs['Emission Color'].default_value=lin('5A22FF')
        em=nt.nodes.new('ShaderNodeMath'); em.operation='MULTIPLY'; em.inputs[1].default_value=glow; nt.links.new(sp.outputs[0],em.inputs[0]); nt.links.new(em.outputs[0],b.inputs['Emission Strength']); return skin
    skin=muscle('Corps',PAL['peau'],.55,'9A7BF5','5A22FF',.55,Subsurface_Weight=.18,Subsurface_Scale=.04)
    mats=dict(body=skin,shorts=muscle('Short',PAL['short'],.85,'4A3F80','5A22FF',.4),tank=muscle('Debardeur',PAL['haut'],.85,'B7A4FF','5A22FF',.45),band=mat('Ceinture',lin(PAL['accent']),.6)[0],hair=mat('Cheveux',lin(PAL['cheveux']),.75)[0],brow=mat('Sourcils',lin(PAL['cheveux']),.6)[0],
        eye=mat('Yeux',lin('1C1426'),.12)[0],glint=mat('Reflet',lin('FFFFFF'),.3,Emission_Color=lin('FFFFFF'),Emission_Strength=.8)[0],mouth=mat('Bouche',lin('5A4266'),.6)[0],
        shoe=mat('Chaussure',lin(PAL['chaussure']),.5)[0],sole=mat('Semelle',lin(PAL['accent']),.6)[0])
    if STYLE in('cel','mix'):
        for m in set(mats.values()): cel(m)
    for o in mats:
        v,t,w=c[o+'_v'],c[o+'_f'],c[o+'_w']; me=bpy.data.meshes.new(o); me.from_pydata(v.tolist(),[],t.tolist()); me.shade_smooth(); me.materials.append(mats[o])
        ob=bpy.data.objects.new(o,me); S.collection.objects.link(ob); ob.parent=ao
        if o in('body','shorts','tank'):
            ca=me.color_attributes.new('Muscles','FLOAT_COLOR','POINT'); m=c[o+'_m']; col=np.zeros((len(v),4),np.float32); col[:,3]=1
            if SURBRILLANCE and pri: col[:,0]=m[:,[MU.index(x) for x in pri]].max(1)
            if SURBRILLANCE and sec: col[:,1]=m[:,[MU.index(x) for x in sec]].max(1)
            ca.data.foreach_set('color',col.ravel())
        for i,bn in enumerate(BONES):
            nz=np.nonzero(w[:,i]>.004)[0]
            if not len(nz): continue
            g=ob.vertex_groups.new(name=bn); q=np.round(w[nz,i]*200).astype(int)
            for lv in np.unique(q):
                if lv: g.add(nz[q==lv].tolist(),lv/200,'REPLACE')
        md=ob.modifiers.new('Rig','ARMATURE'); md.object=ao; md.use_deform_preserve_volume=True
        if STYLE in('cel','mix') and not((ex=='core_001' or ex in EX2) and o in('shoe','sole')) and o not in('eye','glint','brow','mouth'):
            hm=bpy.data.materials.get('Trait')
            if not hm:
                hm=bpy.data.materials.new('Trait'); hm.use_nodes=True; nt=hm.node_tree; ot=next(x for x in nt.nodes if x.type=='OUTPUT_MATERIAL'); g=nt.nodes.new('ShaderNodeNewGeometry'); e=nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=lin('1A1230'); tr=nt.nodes.new('ShaderNodeBsdfTransparent'); mx=nt.nodes.new('ShaderNodeMixShader')
                nt.links.new(g.outputs['Backfacing'],mx.inputs[0]); nt.links.new(e.outputs[0],mx.inputs[1]); nt.links.new(tr.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],ot.inputs[0])
            me.materials.append(hm); sd=ob.modifiers.new('Trait','SOLIDIFY'); sd.thickness=.0075 if STYLE=='cel' else .0042; sd.offset=1; sd.use_flip_normals=True; sd.use_rim=False; sd.material_offset=1
        if (ex=='core_001' or ex in EX2 and ex!='core_016') and o=='shoe':
            sm=ob.modifiers.new('Lisse','SMOOTH'); sm.factor=.5; sm.iterations=25
        if o=='body':
            cs=ob.modifiers.new('Lissage','CORRECTIVE_SMOOTH'); cs.iterations=6; cs.factor=.5; cs.use_only_smooth=True
    # decor
    def fade(m,b,r0,r1):
        nt=m.node_tree; g=nt.nodes.new('ShaderNodeNewGeometry'); ln=nt.nodes.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; nt.links.new(g.outputs['Position'],ln.inputs[0])
        mr=nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHERSTEP'; mr.inputs[1].default_value=r0; mr.inputs[2].default_value=r1; nt.links.new(ln.outputs['Value'],mr.inputs[0])
        e=nt.nodes.new('ShaderNodeEmission'); halo(nt,e.inputs[0]); mx=nt.nodes.new('ShaderNodeMixShader'); out=next(x for x in nt.nodes if x.type=='OUTPUT_MATERIAL')
        nt.links.new(mr.outputs[0],mx.inputs[0]); nt.links.new(b.outputs[0],mx.inputs[1]); nt.links.new(e.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],out.inputs[0])
    fm,b=mat('Sol',lin('332B55'),.6); fade(fm,b,.5,1.9)
    bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,-.0015)); bpy.context.object.data.materials.append(fm)
    def box(cn,sz,m,bev=.008):
        bpy.ops.mesh.primitive_cube_add(size=1,location=cn); o=bpy.context.object; o.scale=sz; bpy.ops.object.transform_apply(location=False,scale=True)
        bv=o.modifiers.new('b','BEVEL'); bv.width=bev; bv.segments=4; o.data.materials.append(m); o.data.shade_smooth(); return o
    if ex in('pull_018','push_020','pull_016','pull_019','pull_020','push_016','pull_006','pull_007','core_017','push_008','core_001','legs_012','core_007','core_008','push_001','core_004','pull_001','core_002','core_003','core_009','core_012','core_018','core_020','push_006','push_005','push_009','push_011','legs_013','core_013','core_005','core_006','core_011','push_012','core_010','core_019','pull_003','pull_004','push_010','push_017','core_016','pull_009'): box((-.13,0,-.0065),((1.95 if ex not in EX2 else 2.15),(1.12 if ex in('push_005','push_009') else .78),.012),mat('Tapis',lin('4A3C8C'),.85)[0],.005)
    if ex in('push_002','legs_020'):
        h,x0,dx=(.42,.40,.42) if ex=='push_002' else(poses.BOX,.215,.46); bm=mat('Caisse',lin('6F679A'),.6)[0]
        box((x0,0,h-.03),(dx,.80,.06),mat('Assise',lin('8F88B8'),.6)[0],.016); box((x0,0,(h-.06)/2),(dx-.05,.74,h-.06),bm,.012)
    if ex in('pull_011','pull_017','pull_016','pull_019','pull_020'):
        z,x,y=(poses.BAR,0,.70) if ex in('pull_011','pull_017') else (poses.RBAR[2],poses.RBAR[0],.66); bm=mat('Barre',lin('B9B2DA'),.35)[0]; pm=mat('Montant',lin('6F679A'),.6)[0]
        bpy.ops.mesh.primitive_cylinder_add(radius=.016,depth=2*y,vertices=32,location=(x,0,z),rotation=(np.pi/2,0,0)); o=bpy.context.object; o.data.materials.append(bm); o.data.shade_smooth()
        for sg in(-1,1): box((x,sg*y,(z+.03)/2),(.05,.05,z+.03),pm); box((x,sg*y,.015),(.46,.07,.03),pm)
    if ex=='pull_017': box((.125,0,poses.BOXN-.03),(.40,.56,.06),mat('Assise',lin('8F88B8'),.6)[0],.016); box((.125,0,(poses.BOXN-.06)/2),(.35,.50,poses.BOXN-.06),mat('Caisse',lin('6F679A'),.6)[0],.012)
    if ex=='push_019':
        for y in(-.285,.285): box((.030,y,poses.HSH/2),(.25,.15,poses.HSH),mat('Appui',lin('8F88B8'),.6)[0],.014)
        box((poses.WH+.025,0,1.15),(.05,1.5,2.3),mat('Mur',lin('4B4275'),.8)[0],.012)
    if ex=='pull_001':
        wd=mat('Table',lin('8F88B8'),.55)[0]; box((.03,0,.79),(.86,1.10,.036),wd,.010)
        for x in(-.30,.40):
            for y in(-.49,.49): box((x,y,.386),(.05,.05,.772),wd)
    if ex in('legs_004','push_013','push_014'):
        h,x0,dx=(.40,-.70,.44) if ex=='legs_004' else(poses.DIPH,-.505,.42)
        box((x0,0,h-.03),(dx,.80,.06),mat('Assise',lin('8F88B8'),.6)[0],.016); box((x0,0,(h-.06)/2),(dx-.05,.74,h-.06),mat('Caisse',lin('6F679A'),.6)[0],.012)
    if ex=='pull_005': box((poses.WX-.025,0,1.15),(.05,1.9,2.3),mat('Mur',lin('4B4275'),.8)[0],.012)
    if ex=='pull_010': box((poses.WF+.032,0,1.15),(.05,1.05,2.3),mat('Mur',lin('4B4275'),.8)[0],.012)
    if ex=='core_017':
        for y in(-.280,.280): box((.045,y,poses.LSH/2),(.24,.10,poses.LSH),mat('Appui',lin('8F88B8'),.6)[0],.014)
    if ex=='legs_025': box((-.425,0,1.0),(.05,1.5,2.0),mat('Mur',lin('4B4275'),.8)[0],.012)
    if ex in('legs_007','core_014','core_015','pull_012'):
        gap=poses.STR/2 if ex=='legs_007' else poses.PW*4 if ex=='pull_012' else poses.PAS*2
        lm,b=mat('Repere',lin('6A55B5'),.8); fade(lm,b,.5,1.7)
        for k in range(-7,9):
            o=box((k*gap,0,.0),(.022,1.5,.003),lm,.001); o.name='Repere%d'%k; o['x0']=k*gap
    if ex=='push_003':
        h=poses.STEP; box((-1.02,0,h-.03),(.42,.80,.06),mat('Assise',lin('8F88B8'),.6)[0],.016); box((-1.02,0,(h-.06)/2),(.37,.74,h-.06),mat('Caisse',lin('6F679A'),.6)[0],.012)
    if ex in('pull_013','pull_014'):
        box((.475,0,1.03),(.045,.86,2.06),mat('Porte',lin('6F679A'),.6)[0],.012); mt=mat('Poignee',lin('B9B2DA'),.35)[0]
        box((.425,0,1.07),(.06,.03,.03),mt,.008); box((.400,0,1.07),(.022,.15,.024),mt,.010)
        for nm in(('Serviette',) if ex=='pull_013' else ('Serviette_L','Serviette_R')): o=box((0,0,0),(.034,.046,1),mat('Serviette',lin('D9D2EC'),.9)[0],.007); o.name=nm
    if ex=='pull_015':
        wd=mat('Porte',lin('8F88B8'),.55)[0]
        for y in(-.262,.262): box((.075,y,1.06),(.09,.055,2.12),wd)
        box((.075,0,2.145),(.09,.63,.06),wd)
    deco=[o for o in S.objects if o.type=='MESH' and o.parent is None]
    pc=bpy.data.collections.new('Perso')
    for o in S.objects:
        if o.type=='MESH' and o not in deco: pc.objects.link(o)
    def area(loc,tgt,size,pw,col,only=False):
        l=bpy.data.lights.new('L','AREA'); l.size=size; l.energy=pw; l.color=lin(col)[:3]; o=bpy.data.objects.new('L',l); S.collection.objects.link(o); o.location=loc
        if only: o.light_linking.receiver_collection=pc
        o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    cp,ct=Vector(cam[0]),Vector(cam[1]); fwd=(ct-cp); fwd.z=0; fwd.normalize(); rt=fwd.cross(Vector((0,0,1)))
    area(ct-fwd*2.2-rt*1.9+Vector((0,0,2.7)),ct,1.4,150,'FFF4EA'); area(ct-fwd*2.2+rt*2.6+Vector((0,0,.9)),ct,2.2,30,'D8D0FF')
    area(ct+fwd*1.9+rt*1.7+Vector((0,0,1.9)),ct,.9,120,'E9E4FF',True); area(ct+fwd*1.7-rt*2.0+Vector((0,0,1.5)),ct,.9,52,'BFD4FF',True)
    w=bpy.data.worlds.new('W'); S.world=w; w.use_nodes=True; nt=w.node_tree; bg=next(x for x in nt.nodes if x.type=='BACKGROUND'); bg.inputs[0].default_value=lin('8A80C0'); bg.inputs[1].default_value=.22
    b2=nt.nodes.new('ShaderNodeBackground'); halo(nt,b2.inputs[0]); lp=nt.nodes.new('ShaderNodeLightPath'); mx=nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); nt.links.new(bg.outputs[0],mx.inputs[1]); nt.links.new(b2.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],next(x for x in nt.nodes if x.type=='OUTPUT_WORLD').inputs[0])
    cd=bpy.data.cameras.new('C'); cd.lens=cam[2]; co=bpy.data.objects.new('C',cd); S.collection.objects.link(co); co.location=cp; co.rotation_euler=(ct-cp).to_track_quat('-Z','Y').to_euler(); S.camera=co
    S.render.engine='CYCLES'; S.cycles.samples=spp; S.cycles.use_denoising=True; S.cycles.denoiser='OPENIMAGEDENOISE'; S.cycles.max_bounces=4; S.cycles.use_adaptive_sampling=False
    S.render.resolution_x,S.render.resolution_y=res; S.render.use_persistent_data=True; S.view_settings.view_transform='Standard'; S.view_settings.look='None'; S.render.image_settings.file_format='PNG'; S.render.image_settings.compression=15
    return S,ao
def setpose(ao,p,frame=None):
    M,info=poses.solve(p); L={b.name:np.array(b.matrix_local) for b in ao.data.bones}
    PM={b:M[b]@L[b] for b in BONES}
    for b in ao.data.bones:
        pb=ao.pose.bones[b.name]; n=b.name
        basis=np.linalg.inv(L[n])@PM[n] if not b.parent else np.linalg.inv(np.linalg.inv(L[b.parent.name])@L[n])@np.linalg.inv(PM[b.parent.name])@PM[n]
        pb.rotation_mode='QUATERNION'; pb.matrix_basis=Matrix(basis)
        if frame is not None:
            pb.keyframe_insert('location',frame=frame); pb.keyframe_insert('rotation_quaternion',frame=frame)
    if 'sol' in p:
        for o in bpy.data.objects:
            if o.name.startswith('Repere'): o.location.x=o['x0']-p['sol']-(p.get('pas',0) if p.get('miroir') else 0)
    for tw in [o for o in bpy.data.objects if o.name.startswith('Serviette')]:      # tendue entre la poignee et la main qui tire
        sd=tw.name[-2:] if tw.name[-2:] in('_L','_R') else '_L' if 'curl' in p.get('_L',{}) and p['_L']['curl']==88 else '_R'; g=J['wr']+(J['kn']-J['wr'])*1.0+np.array([0,-.7071,-.7071])*.028
        if sd=='_R': g=g*np.array([1,-1,1])
        h=(M['hand'+sd]@np.append(g,1))[:3]; h0=np.array(poses.HANDLE); v=Vector(h-h0); q=v.to_track_quat('Z','Y')
        tw.rotation_mode='QUATERNION'; tw.rotation_quaternion=q; tw.location=Vector((h+h0)/2); tw.scale=(1,1,v.length+.03)
    return info
if __name__=='__main__':
    ex,STYLE,mode=sys.argv[1:4]; fn,N=EX[ex][0],EX[ex][4]; d=f'out/{ex}_{STYLE}'; os.makedirs(d,exist_ok=True)
    RES=(480,270) if os.environ.get('MINI') else (960,540)
    S,ao=build(ex,RES,int(os.environ.get('SPP',18)))
    rep=mode[0]=='='      # '=3,4' : ne refaire que ces images
    for i in (range(N) if mode=='full' else [int(x) for x in mode.lstrip('=').split(',')]):
        t=time.time(); setpose(ao,posefor(ex,i)); S.render.filepath=os.path.abspath(f"{d}/{'f' if mode=='full' or rep else 't'}{i:03d}.png"); bpy.ops.render.render(write_still=True); print(ex,STYLE,i,round(time.time()-t,1),flush=True)
