"""Sculpte le personnage en champs de distance (SDF) -> maillage + poids + masques musculaires (npz)."""
import numpy as np
from skimage.measure import marching_cubes
from scipy.ndimage import map_coordinates
from scipy.sparse import coo_matrix
f=np.float32
def V(*a): return np.array(a,f)
# ---------- squelette repos (gauche = +Y, avant = +X, haut = Z)
S2=np.sqrt(.5)
SH=V(-.005,.185,1.425); AD=V(0,S2,-S2)
J=dict(pelvis=V(0,0,.95),waist=V(0,0,1.08),chest=V(-.005,0,1.24),neck=V(-.02,0,1.475),head=V(.0,0,1.565),top=V(.0,0,1.80),
 clav=V(-.01,.03,1.44),sh=SH,el=SH+AD*.285,wr=SH+AD*.535,kn=SH+AD*.625,ft=SH+AD*.715,
 hip=V(0,.095,.91),knee=V(.008,.125,.495),ank=V(-.02,.145,.085),ball=V(.115,.155,.03),toe=V(.185,.16,.028))
J['fm']=(J['el']+J['wr'])/2; J['um']=(J['sh']*.55+J['el']*.45)
BONES=['pelvis','spine','chest','neck','head']+[b+s for s in('_L','_R') for b in('clav','uarm','uarm2','farm','fwrist','hand','fing','thigh','shin','foot','toe')]
seg=dict(pelvis=('pelvis','waist'),spine=('waist','chest'),chest=('chest','neck'),neck=('neck','head'),head=('head','top'),clav=('clav','sh'),
 uarm=('sh','um'),uarm2=('um','el'),farm=('el','fm'),fwrist=('fm','wr'),hand=('wr','kn'),fing=('kn','ft'),thigh=('hip','knee'),shin=('knee','ank'),foot=('ank','ball'),toe=('ball','toe'))
# ---------- primitives
def cone(p,a,b,r1,r2):
    ab=b-a; t=np.clip(((p-a)@ab)/(ab@ab),0,1); q=p-a-t[...,None]*ab
    return np.sqrt((q*q).sum(-1))-(r1+(r2-r1)*t)
def ell(p,c,r,ax=None):
    q=p-c
    if ax is not None: q=q@ax            # ax: colonnes = axes locaux
    r=np.asarray(r,f); k0=np.sqrt(((q/r)**2).sum(-1)); k1=np.sqrt(((q/r**2)**2).sum(-1))+1e-6
    return k0*(k0-1)/k1
def smin(a,b,k):
    h=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k*.25
def axz(d,x=V(1,0,0)):                    # axes locaux avec Z le long de d
    z=d/np.linalg.norm(d); x=x-z*(x@z); x=x/np.linalg.norm(x); return np.stack([x,np.cross(z,x),z],1).astype(f)
AX=axz(AD); fx=V(1,0,0); SIDE=np.cross(AD,fx)
U=lambda t,o=0,s=0: J['sh']+AD*t+fx*o+SIDE*s
TH=J['knee']-J['hip']; THA=axz(TH); SHN=J['ank']-J['knee']; SHA=axz(SHN)
T=lambda t,o=0,s=0: J['hip']+TH*t+V(o,s,0)
C=lambda t,o=0,s=0: J['knee']+SHN*t+V(o,s,0)
def rotY(a):
    c,s=np.cos(a),np.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]],f)
def rotZ(a):
    c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]],f)
def rotX(a):
    c,s=np.cos(a),np.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]],f)
E_=lambda c,r,ax=None:(lambda p:ell(p,c,r,ax)); K_=lambda a,b,r1,r2:(lambda p:cone(p,a,b,r1,r2))
# (fonction, os, muscle|None, k)
HC=V(.012,0,1.735); HS=.99; HP0,HP1=V(0,0,1.60),V(-.004,0,1.565)
def hsp(p): return (p-HP1)/HS+HP0
def HD(fn): return lambda p: fn(hsp(p))*HS
P=[ # tronc : formes pleines, peu de détails
 (E_(V(-.010,0,1.285),(.112,.160,.185)),'chest',None,.05),
 (K_(V(-.02,0,1.415),V(-.012,.15,1.41),.066,.056),'chest',None,.06),
 (E_(V(.0,0,1.09),(.088,.116,.16)),'spine',None,.08),
 (E_(V(-.004,0,.95),(.100,.146,.105)),'pelvis',None,.08),
 (E_(V(.064,.074,1.335),(.054,.088,.068),rotZ(.30)@rotX(-.18)),'chest','chest',.045),
 (E_(V(-.055,.110,1.255),(.052,.056,.155),rotX(.16)),'chest','back',.05),
 (E_(V(-.085,.060,1.375),(.038,.064,.078)),'chest','back',.05),
 (K_(V(-.03,.02,1.50),V(-.02,.14,1.446),.036,.032),'chest','traps',.05),
 (E_(V(-.078,.036,1.10),(.028,.034,.15)),'spine','lowerBack',.05),
 (E_(V(.02,.100,1.09),(.058,.032,.095)),'spine','obliques',.05),
 (E_(V(.074,.034,1.11),(.028,.046,.135)),'spine','abs',.035),
 (E_(V(-.064,.075,.925),(.076,.078,.088)),'pelvis','glutes',.04),
 # tête : ronde, joues pleines, petit nez, oreilles
 (K_(V(-.022,0,1.45),V(-.004,0,1.60),.053,.047),'neck',None,.045),
 (E_(HC+V(-.004,0,.022),(.128,.112,.128)),'head',None,.03),
 (E_(HC+V(.024,0,-.066),(.100,.086,.090)),'head',None,.05),
 (E_(HC+V(.066,0,-.118),(.046,.044,.034)),'head',None,.05),
 (E_(HC+V(.052,.044,-.040),(.054,.046,.040)),'head',None,.05),
 (K_(HC+V(.122,0,.006),HC+V(.141,0,-.034),.009,.0145),'head',None,.022),
 (E_(HC+V(-.006,.113,-.022),(.024,.014,.034),rotY(.12)),'head',None,.014),
 # bras
 (E_(U(.030,.0,.008),(.065,.062,.086),AX),'uarm','shoulders',.045),
 (K_(U(.03),U(.15),.048,.046),'uarm',None,.03),
 (K_(U(.13),U(.285),.046,.040),'uarm2',None,.03),
 (E_(U(.175,.018),(.037,.040,.085),AX),'uarm2','biceps',.03),
 (E_(U(.165,-.021),(.038,.042,.095),AX),'uarm2','triceps',.03),
 (K_(U(.285),U(.41),.041,.038),'farm',None,.03),
 (E_(U(.355,.004,.005),(.042,.040,.080),AX),'farm','forearms',.03),
 (K_(U(.41),U(.540),.038,.030),'fwrist',None,.03),
 # jambes
 (K_(T(0),T(1),.086,.056),'thigh',None,.035),
 (E_(T(.45,.028,.010),(.054,.064,.185),THA),'thigh','quads',.045),
 (E_(T(.48,-.036,.0),(.048,.058,.160),THA),'thigh','hamstrings',.045),
 (E_(V(.040,.127,.497),(.028,.036,.042)),'shin',None,.045),
 (K_(C(0),C(1),.054,.041),'shin',None,.03),
 (E_(C(.27,-.026,.002),(.049,.053,.100),SHA),'shin','calves',.035),
]
PN=V(0,-S2,-S2); H=lambda t,o=0,n=0: J['wr']+AD*t+fx*o+PN*n
P+=[(E_(H(.056,.000),(.047,.024,.060),axz(AD)),'hand',None,.02),
 (K_(H(.022,.022,.006),H(.055,.056,.012),.0195,.0175),'hand',None,.014),(K_(H(.055,.056,.012),H(.090,.066,.014),.0175,.0145),'hand',None,.008)]
for o,L_ in((.030,.066),(.004,.076),(-.022,.064)):
    P.append((K_(H(.085,o),H(.09+L_,o*1.15),.0165,.0135),'fing',None,.006))
HEADP=[(fn,k) for fn,b,m,k in P if b=='head']
P=[((HD(fn) if b=='head' else fn),b,m,k*(HS if b=='head' else 1)) for fn,b,m,k in P]
def headbody(q):
    d=None
    for fn,k in HEADP: e=fn(q); d=e if d is None else smin(d,e,k)
    return d
def half(p):
    q=p.copy(); q[...,1]=np.abs(q[...,1]); return q
def body(p,skip=()):
    q=half(p); d=None
    for fn,b,m,k in P:
        if b in skip: continue
        e=fn(q); d=e if d is None else smin(d,e,k)
    return d
# vetements
def ss(x,a,b):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def torso_leg(p): return body(p,('uarm','uarm2','farm','fwrist','hand','fing','head','neck'))
def smax(a,b,k): return -smin(-a,-b,k)
def shorts(p):
    z=p[...,2]; d=torso_leg(p)-(.010+.022*ss(z,.95,.72))
    d=smax(d,(.013*ss(z,.86,.80)-.02*ss(z,.80,.88))-np.abs(p[...,1]),.022)
    return smax(smax(d,z-1.010,.016),(.690+.02*ss(np.abs(p[...,1]),.05,.2))-z,.016)
def band(p):
    z=p[...,2]; return smax(torso_leg(p)-.0150,np.abs(z-.998)-.020,.012)
def tank(p):
    q=half(p); z=p[...,2]; d=torso_leg(p)-(.010+.006*ss(z,1.2,1.0))
    d=smax(d,.985-z,.01); d=smax(d,-ell(q,V(.045,0,1.515),(.125,.088,.120)),.012)
    return smax(d,-ell(q,V(-.004,.222,1.41),(.150,.090,.135)),.012)
HO=HC-V(.0,0,1.735)
LOCKS=[ # mèches épaisses balayées vers l'avant et le côté
 ((.030,-.050,1.850),(.128,-.020,1.862),.058,.026),((.040,.010,1.862),(.140,.040,1.868),.056,.024),((.030,.060,1.846),(.118,.098,1.838),.048,.022),
 ((-.03,-.02,1.875),(.060,.030,1.912),.056,.026),((-.05,.05,1.865),(.020,.090,1.890),.050,.022),((-.03,-.07,1.855),(.040,-.098,1.876),.048,.022),
 ((-.09,.00,1.850),(-.050,.020,1.902),.052,.024),((.055,-.078,1.838),(.106,-.104,1.822),.034,.016)]
def hair(p):
    q=half(p); d=smin(ell(q,HC+V(-.012,0,.028),(.139,.123,.138)),ell(q,HC+V(-.052,0,-.035),(.097,.101,.100)),.04)
    front=(q[...,0]-.060)*.85-(q[...,2]-1.800)*.53+.25*np.maximum(q[...,1]-.05,0)
    side=1.700-q[...,2]+np.maximum(q[...,0]+.02,0)*.75
    side=np.where(q[...,0]<-.032,1.640-q[...,2]+np.maximum(q[...,1]-.05,0)*.75,side)
    d=smax(smax(d,front,.02),side,.022)
    for a,b,r1,r2 in LOCKS: d=smin(d,cone(p,V(*a),V(*b),r1,r2),.018)
    return d
EY=HC+V(.112,.042,.004)
def headd(p): return np.minimum.reduce([ell(p,HC+V(-.004,0,.022),(.130,.126,.130))])
def eye(p): return ell(half(p),EY,(.0110,.0130,.0158),rotZ(.36))
def glint(p): return ell(p-V(0,np.where(1,0,0),0) if 0 else np.stack([p[...,0],np.abs(p[...,1])-.0,p[...,2]],-1),EY+V(.0098,.0010,.0065),(.0016,.0018,.0020),rotZ(.36))
def brow(p):
    q=half(p); return smin(cone(q,HC+V(.121,.022,.043),HC+V(.110,.050,.050),.0058,.0066),cone(q,HC+V(.110,.050,.050),HC+V(.092,.070,.041),.0066,.0042),.004)
def mouth(p):
    q=half(p); y=q[...,1]; z=q[...,2]-(HC[2]-.082)
    return smax(smax(np.abs(z-5.0*y*y)-.0030*(1-.5*ss(y,.010,.032)),y-.031,.002),np.abs(headbody(q))-.0022,.0015)
NOTHEAD=('chest','spine','pelvis','uarm','uarm2','farm','fwrist','hand','fing','thigh','shin')
def tongue(p):
    return smax(smax(mouth(p),ell(p,HC+V(.12,0,-.094),(.06,.022,.014)),.002)-.0008,-p[...,0],.001)
def fat(p):
    c=V(.05,.150,0); return (p-c)/V(1.14,1.22,1.16)+c
def shoe(p):
    q=fat(half(p)); a=J['ank'];b=J['ball'];t=J['toe']; dr=axz(V(0,0,1),t-a)
    up=smin(ell(q,a+V(-.012,0,-.030),(.052,.041,.052),dr),cone(q,a+V(.02,0,-.018),b+V(.0,.002,.016),.042,.036),.04)
    up=smin(up,ell(q,b+V(.028,.004,.012),(.064,.045,.036),dr),.03)
    up=smin(up,cone(q,a+V(0,0,-.02),a+V(.002,0,.03),.040,.041),.03)
    return smax(smax(up,q[...,2]-(.112),.008),.012-q[...,2],.004)
def sole(p):
    q=fat(half(p)); a=J['ank'];b=J['ball'];t=J['toe']
    c=q.copy(); c[...,2]=0; o=lambda v:V(v[0],v[1],0)
    d2=smin(cone(c,o(a)+V(-.018,0,0),o(b),.042,.047),cone(c,o(b),o(t)+V(-.012,0,0),.047,.036),.02)
    return smax(d2,np.abs(q[...,2]-.012)-.013,.01)
PART_BONES=dict(hair=['head'],shoe=['foot','toe'],sole=['foot','toe'],shorts=['pelvis','thigh','spine'],band=['pelvis','spine'])
def mesh(fn,lo,hi,h,sym=True):
    """demi-volume y>=-2h, puis miroir exact"""
    ax=[np.arange(lo[i],hi[i]+h,h,dtype=f) for i in range(3)]
    ny=int(np.ceil(hi[1]/h)); ax[1]=(np.arange(0,ny)+.5).astype(f)*h
    vol=np.empty((len(ax[0]),ny,len(ax[2])),f)
    for i in range(0,len(ax[0]),12):
        g=np.stack(np.meshgrid(ax[0][i:i+12],ax[1],ax[2],indexing='ij'),-1); vol[i:i+12]=fn(g)
    if sym: full=np.concatenate([vol[:,::-1],vol],1)
    else:
        g=np.stack(np.meshgrid(ax[0],np.concatenate([-ax[1][::-1],ax[1]]),ax[2],indexing='ij'),-1); full=fn(g)
    v,t,_,_=marching_cubes(full,0,spacing=(h,h,h)); v+=np.array([ax[0][0],-ax[1][-1],ax[2][0]]); return v.astype(f),t[:,::-1]
def adj(v,t):
    n=len(v); e=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); e=np.concatenate([e,e[:,::-1]])
    A=coo_matrix((np.ones(len(e),f),(e[:,0],e[:,1])),shape=(n,n)).tocsr(); A.data[:]=1
    from scipy.sparse import diags
    return diags(1/np.maximum(A.sum(1).A1,1))@A
bprims={}
for fn,b,m,k in P: bprims.setdefault(b,[]).append(fn)
def weights(v,A,only=None,k=.016,it=14):
    q=half(v); L=v[:,1]>=0; W=np.zeros((len(v),len(BONES)),f); mids=['pelvis','spine','chest','neck','head']
    ds={}
    for b,fs in bprims.items():
        if only and b not in only: continue
        ds[b]=np.min([fn(q) for fn in fs],0)
    a=J
    if only is None or 'foot' in only:
        ds['foot']=cone(q,a['ank'],a['ball'],.035,.03); ds['toe']=cone(q,a['ball']+V(.012,0,0),a['toe'],.03,.03)
        if only and 'foot' in only: ds={'foot':ds['foot'],'toe':ds['toe']}
    if only is None: # clavicule : dessus d'epaule
        ds['clav']=cone(q,V(-.01,.09,1.43),V(-.005,.165,1.425),.05,.045)
    m=np.min(list(ds.values()),0)
    for b,d in ds.items():
        w=np.exp(-np.clip((d-m)/k,0,40)).astype(f)
        if b in mids: W[:,BONES.index(b)]+=w
        else:
            W[L,BONES.index(b+'_L')]+=w[L]; W[~L,BONES.index(b+'_R')]+=w[~L]
    W/=W.sum(1,keepdims=True)
    for _ in range(it): W=.35*W+.65*(A@W)
    return W/W.sum(1,keepdims=True)
if __name__=='__main__':
    import time; t0=time.time(); out={}
    def add(n,v,t,W,M=None):
        out[n+'_v']=v; out[n+'_f']=t; out[n+'_w']=W
        if M is not None: out[n+'_m']=M
        print(n,len(v),round(time.time()-t0,1),flush=True)
    v,t=mesh(body,(-.2,0,.0),(.22,.80,2.0),.0044)
    A=adj(v,t); W=weights(v,A)
    d=body(v); q=half(v); names=sorted({m for _,_,m,_ in P if m}); M=np.zeros((len(v),len(names)),f)
    for fn,b,m,k in P:
        if m: M[:,names.index(m)]=np.maximum(M[:,names.index(m)],ss(fn(q)-d,.015,.006))
    for _ in range(3): M=.4*M+.6*(A@M)
    add('body',v,t,W,M); out['muscles']=np.array(names)
    from scipy.spatial import cKDTree
    kd=cKDTree(v)
    for n,fn,lo,hi,h in(('shorts',shorts,(-.2,0,.64),(.2,.32,1.05),.0045),('band',band,(-.2,0,.95),(.2,.25,1.05),.004),('tank',tank,(-.2,0,.95),(.2,.28,1.50),.0042),('hair',HD(hair),(-.2,0,1.52),(.22,.20,2.02),.0042),
      ('eye',HD(eye),(.08,.0,1.64),(.19,.11,1.81),.0018),('glint',HD(glint),(.10,.0,1.66),(.19,.11,1.81),.0010),('brow',HD(brow),(.05,0,1.74),(.20,.13,1.86),.0018),('mouth',HD(mouth),(.08,0,1.56),(.20,.07,1.72),.0012),
      ('shoe',shoe,(-.16,0,-.01),(.28,.30,.16),.0036),('sole',sole,(-.16,0,-.02),(.28,.30,.05),.003)):
        v,t=mesh(fn,lo,hi,h,n!='hair'); A=adj(v,t); M=None
        for _ in range(dict(tank=10,shorts=6,hair=2).get(n,0)): v=(.4*v+.6*(A@v)).astype(f)
        if n in('hair','eye','glint','brow','mouth','tongue'): W=np.zeros((len(v),len(BONES)),f); W[:,4]=1
        elif n in('shoe','sole'): W=weights(v,A,PART_BONES[n],k=.022,it=45)
        else:
            i=kd.query(v,k=8)[1]; W=out['body_w'][i].mean(1); M=out['body_m'][i].mean(1)
            for _ in range(20): W=.3*W+.7*(A@W)
            for _ in range(8): M=A@M
        add(n,v,t,W,M)
    v,t=out['body_v'],out['body_f']                       # retire la peau cachee sous les vetements
    hid=(shorts(v)<-.006)|(shoe(v)<-.005)|((tank(v)<-.007)&(v[:,2]<1.33)&(np.abs(v[:,1])<.13)); out['body_f']=t[~hid[t].all(1)]
    np.savez_compressed('char.npz',**{k:(np.asarray(x).astype(np.float16) if k.endswith(('_w','_m')) else x) for k,x in out.items()})
