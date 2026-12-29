"""Poses : cinematique (tronc en FK, membres en IK 2 os) -> matrices monde par os."""
import numpy as np
from model import J,BONES,seg,V
D=np.float64; J={k:v.astype(D) for k,v in J.items()}
def A(*a): return np.array(a,D)
def n(v): return v/np.linalg.norm(v)
def mir(v): return v*A(1,-1,1)
def Ry(d):
    a=np.radians(d);c,s=np.cos(a),np.sin(a); return A([c,0,s],[0,1,0],[-s,0,c])
def basis(d,ref):
    z=n(d); x=n(ref-z*(ref@z)); return np.stack([x,np.cross(z,x),z],1)
def ease(s): return s*s*s*(s*(6*s-15)+10)
def lerp(a,b,s): return a+(b-a)*s
# repos : tete/queue/ref de chaque os
S2=np.sqrt(.5); PALM=A(0,-S2,-S2)
REF=dict(clav=A(1,0,0),uarm=A(1,0,0),uarm2=A(1,0,0),farm=A(1,0,0),fwrist=A(1,0,0),hand=PALM,fing=PALM,thigh=A(1,0,0),shin=A(1,0,0),foot=A(0,0,1),toe=A(0,0,1))
REST={}
for b in BONES:
    k=b[:-2] if b[-2:] in('_L','_R') else b; h,t=J[seg[k][0]],J[seg[k][1]]; r=REF.get(k,A(1,0,0))
    if b.endswith('_R'): h,t,r=mir(h),mir(t),mir(r)
    REST[b]=(h,t,basis(t-h,r))
def ik(a,t,l1,l2,pole):
    d=t-a; L=np.linalg.norm(d); L2=min(L,(l1+l2)*.9995); u=d/L
    x=(l1*l1-l2*l2+L2*L2)/(2*L2); h=np.sqrt(max(l1*l1-x*x,0)); p=n(pole-u*(pole@u)); return a+u*x+p*h, a+u*L2, p
l=lambda a,b:np.linalg.norm(J[a]-J[b])
UA,FA,TH_,SH_=l('sh','el'),l('el','wr'),l('hip','knee'),l('knee','ank')
def mean(a,b):
    u,_,v=np.linalg.svd(a+b); return u@v
def rots(p): return p.get('RP',Ry(p.get('pp',0))),p.get('RC',Ry(p.get('pc',0))),p.get('RH',Ry(p.get('ph',0)))
def trunk(p):
    """points utiles du tronc : epaule gauche, epaule droite, cou"""
    RP,RC,_=rots(p); w=p['pelvis']+RP@(J['waist']-J['pelvis']); c=w+mean(RP,RC)@(J['chest']-J['waist']); f=lambda q:c+RC@(q-J['chest'])
    return f(J['sh']),f(mir(J['sh'])),f(J['neck']),f
def solve(p):
    """p: pelvis(pos) pp(pitch bassin) pc(pitch poitrine) ph(pitch tete) ; par cote L (R = miroir)
       wr,elp(pole coude),hd(direction main),pn(normale paume),curl | ank,knp,fd(dir pied),fup,toe(deg), clav(dy,dz,dx)"""
    M={}
    def put(b,h,B):
        h0,_,B0=REST[b]; R=B@B0.T; m=np.eye(4); m[:3,:3]=R; m[:3,3]=h-R@h0; M[b]=m; return lambda q:R@(q-h0)+h
    RP,RC,RH=rots(p)
    B0=lambda b:REST[b][2]
    f=put('pelvis',p['pelvis'],RP@B0('pelvis')); w=f(J['waist'])
    g=put('spine',w,mean(RP,RC)@B0('spine')); c=g(J['chest'])
    ch=put('chest',c,RC@B0('chest')); nk=ch(J['neck'])
    ne=put('neck',nk,mean(RC,RH)@B0('neck')); put('head',ne(J['head']),RH@B0('head'))
    Rc=RC
    info={}
    for s in('_L','_R'):
        m=(lambda v:v) if s=='_L' else mir
        q={**p,**p.get(s,{})}
        gt=lambda k:m(np.asarray(q[k],D))
        a=ch(m(J['clav'])); sh=ch(m(J['sh']))+Rc@m(A(*q.get('clav',(0,0,0))))
        put('clav'+s,a,basis(sh-a,Rc@A(1,0,0)))
        el,wr,pol=ik(sh,gt('wr'),UA,FA,gt('elp')); info['wr'+s]=wr
        hd,pn=n(gt('hd')),gt('pn')
        bend=-pol                                       # le pli du coude est oppose a la pointe
        # haut du bras : la torsion est répartie entre deux os, comme une vraie rotation d'humérus
        d0=Rc@m(J['el']-J['sh']); d0=n(d0); d1=n(el-sh); ax=np.cross(d0,d1); c0=d0@d1; K=A([0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]); Rm=np.eye(3)+K+K@K/(1+c0+1e-6)
        r0=Rm@(Rc@A(1,0,0)); hu=put('uarm'+s,sh,basis(el-sh,n(.6*r0+.4*bend))); put('uarm2'+s,sh+(el-sh)*.45,basis(el-sh,bend)); fd=wr-el; fbend=n(bend-n(fd)*(bend@n(fd)))
        put('farm'+s,el,basis(fd,fbend))
        # cote pouce de la main = ref de l'avant-bras distal
        Bh=basis(hd,pn); B0h=REST['hand'+s][2]; Rh=Bh@B0h.T; th=Rh@A(1,0,0)
        thp=n(th-n(fd)*(th@n(fd))); put('fwrist'+s,(el+wr)/2,basis(fd,n(.45*fbend+.55*thp)))
        fh=put('hand'+s,wr,Bh); kn=fh(m(J['kn'])); c_=np.radians(q.get('curl',8))
        put('fing'+s,kn,basis(hd*np.cos(c_)+n(pn-hd*(pn@hd))*np.sin(c_),n(pn-hd*(pn@hd))*np.cos(c_)-hd*np.sin(c_)))
        hip=f(m(J['hip'])); k,an,kp=ik(hip,gt('ank'),TH_,SH_,gt('knp')); info['ank'+s]=an
        put('thigh'+s,hip,basis(k-hip,kp)); put('shin'+s,k,basis(an-k,kp))
        # pied : dir = avant du pied (a plat), up = dessus
        fw,up=gt('fd'),gt('fup'); Bf=basis(up,fw); B0f=basis(A(0,0,1),m(J['toe']-J['ball'])*A(1,1,0)); Rf=Bf@B0f.T
        h0,_,B=REST['foot'+s]; fo=put('foot'+s,an,Rf@B); ball=fo(m(J['ball'])); t=np.radians(q.get('toe',0))
        fwn=Bf[:,0]; upn=Bf[:,2]; Rt=basis(upn*np.cos(t)-fwn*np.sin(t),fwn*np.cos(t)+upn*np.sin(t))@B0f.T
        put('toe'+s,ball,Rt@REST['toe'+s][2]); info['ball'+s]=ball
    return M,info
AZ=J['ank'][2]
def squat(s):
    s=ease(s); hz=lerp(.932,.520,s); hx=lerp(0,-.215,s)
    arm=ease(min(1,s*1.25)); ang=np.radians(lerp(8,88,arm)); pc=lerp(2,33,s)
    pel=A(hx,0,hz); 
    top=pel+Ry(pc*.95)@A(-.005,.185,.475)
    wr=top+A(np.sin(ang),lerp(.16,-.05,arm),-np.cos(ang))*lerp(.51,.515,arm)
    return dict(pelvis=pel,pp=lerp(0,38,s),pc=pc,ph=lerp(0,10,s),wr=wr,elp=A(-.5*np.cos(ang)-.1,.5,-.6*np.sin(ang)),hd=wr-top+A(0,-.02,0),pn=A(0,-1,-.15),curl=lerp(22,8,arm),
        ank=A(-.02,.175,AZ),knp=A(1,.42,0),fd=A(1,.22,0),fup=A(0,0,1))
def pushup(s):
    s=ease(s); kx,kz=-.42,.062; th=np.radians(lerp(33.5,11.2,s)); u=A(np.cos(th),0,np.sin(th))
    pel=A(kx,0,kz)+u*(TH_+.035); pit=90-np.degrees(th)
    sho=np.radians(lerp(38,46,s)); sh=A(-np.cos(sho),0,np.sin(sho))
    return dict(pelvis=pel,pp=pit-1,pc=pit+lerp(1,0,s),ph=pit-lerp(5,11,s),wr=A(.385,.255,.0215),elp=A(-1,.75,.25),hd=A(1,.06,0),pn=A(0,0,-1),curl=0,clav=(lerp(.012,-.03,s),0,0),
        ank=A(kx,.075,kz)+sh*SH_,knp=A(.6,0,-1),fd=A(-.25,0,-1)+sh*.2+A(-.9,0,.6),fup=-sh,toe=-8)
def plank(s):
    b=(1-np.cos(np.pi*s))/2
    ax,az=-.90,.168; ly=np.radians(7.5+.55*b); u=A(np.cos(ly),0,np.sin(ly)); pel=A(ax,0,az)+u*(TH_+SH_+.032); pit=90-np.degrees(ly)
    return dict(pelvis=pel,pp=pit-2,pc=pit+2-.8*b,ph=pit-13,wr=A(.665,.115,.043),elp=A(-.55,.12,-1),hd=A(1,-.22,.02),pn=A(-.15,-1,0),curl=88,clav=(.006,0,0),
        ank=A(ax,.09,az),knp=A(.12,0,-1),fd=A(.42,0,-1),fup=A(1,0,.42),toe=66)
def row(s):
    s=ease(s); ax=-.03; th=np.radians(lerp(23.5,5.5,s)); u=A(-np.sin(th),0,np.cos(th)); pel=A(ax,0,AZ)+u*(TH_+SH_+.03)
    pit=-np.degrees(th)
    return dict(pelvis=pel,pp=pit+1,pc=pit-lerp(-3,3,s),ph=pit*.35,wr=A(.02,.318,1.13),elp=A(-1,.35,-.55),hd=A(1,-.10,.03),pn=A(0,-1,0),curl=84,clav=(lerp(.0,-.02,s),0,0) if 0 else (lerp(.03,-.03,s),0,0),
        ank=A(ax,.10,AZ),knp=A(1,.1,0),fd=A(1,.12,0),fup=A(0,0,1))
def jack(s):
    e=(1-np.cos(np.pi*s))/2; air=np.sin(np.pi*s)
    y=lerp(.095,.40,e); land=np.cos(np.pi*s)**8*.020; z=.05*air
    leg=np.sqrt((TH_+SH_)**2-(y-.095)**2); pel=A(0,0,AZ+z+leg+.028-land); tip=lerp(6,24,air)
    # épaule : abduction dans le plan des omoplates, l'humérus tourne vers l'extérieur en montant ;
    # coude à peine fléchi, toujours dans le sens du pli ; avant-bras et main suivent sans torsion
    a=np.radians(lerp(14,118,e)); roll=np.radians(88)*ease(np.clip((np.degrees(a)-45)/100,0,1)); fw=.16*np.sin(a)
    clav=A(0,-.012*e,.026*e); sh=pel+Ry(2)@A(-.005,.185,.475)+clav
    d=n(A(.06+fw,np.sin(a),-np.cos(a))); pit0=n(A(1,0,0)-d*d[0]); pit=pit0*np.cos(roll)-np.cross(pit0,d)*np.sin(roll)*-1
    if pit[1]>1e-6 and e>.6: pit=pit0*np.cos(roll)-np.cross(d,pit0)*np.sin(roll)*-1
    b=np.radians(lerp(16,13,e)-4*air); f=d*np.cos(b)+pit*np.sin(b); wr=sh+d*UA+f*FA
    pitf=pit*np.cos(b)-d*np.sin(b); palm=np.cross(f,pitf); 
    return dict(pelvis=pel,pp=1,pc=2,ph=-1,wr=wr,elp=-pit,hd=f,pn=palm,curl=12,clav=tuple(clav),
        ank=A(-.02,y,AZ+z+.03*air),knp=A(1,.22,0),fd=A(np.cos(np.radians(tip)),.20,-np.sin(np.radians(tip))),fup=A(np.sin(np.radians(tip)),0,np.cos(np.radians(tip))),toe=tip*.7)

# ================= seances B et C =================
def Rx(d):
    a=np.radians(d);c,s=np.cos(a),np.sin(a); return A([1,0,0],[0,c,-s],[0,s,c])
def Rz(d):
    a=np.radians(d);c,s=np.cos(a),np.sin(a); return A([c,-s,0],[s,c,0],[0,0,1])
def e(s,a=0,b=1): return ease(np.clip((s-a)/(b-a),0,1))
LEG=TH_+SH_; Mi=np.diag([1.,-1.,1.])
def swap(p):
    """symetrique gauche/droite d'une pose"""
    q=dict(p); q['pelvis']=mir(p['pelvis']); l,r=p.get('_L',{}),p.get('_R',{}); q['_L'],q['_R']=r,l
    for k in('RP','RC','RH'):
        if k in p: q[k]=Mi@p[k]@Mi
    return q
def foot(ball,tau,yaw=0):
    """pied appuye sur l'avant : ball = point d'appui, tau = talon leve (deg)"""
    t=np.radians(tau); R=Rz(yaw); fd=R@A(np.cos(t),0,-np.sin(t)); up=R@A(np.sin(t),0,np.cos(t))
    return dict(ank=np.asarray(ball,D)-(.1355*fd-.055*up),fd=fd,fup=up,toe=tau)
def air(d,pl=.35):
    """pied libre dans le prolongement du tibia d (corps allonge / prone)"""
    d=n(d); return d
def hang(p,sw_l,sw_r,b=18):
    """bras le long du corps, balancier avant/arriere (deg)"""
    s1,s2,_,_=trunk(p); o={}
    for s,sh,a in(('_L',s1,sw_l),('_R',mir(s2),sw_r)):
        f=lambda g:A(np.sin(np.radians(g)),.24,-np.cos(np.radians(g))); d,g=n(f(a)),n(f(a+b))
        o[s]=dict(wr=sh+d*UA+g*FA,elp=A(-1,.25,.1),hd=g,pn=A(-.1,-1,-.1),curl=28)
    return o
def merge(p,**k):
    for s in('_L','_R'): p[s]={**p.get(s,{}),**k.get(s,{})}
    return p
def lunge(s):                      # la jambe gauche recule
    st=e(s,0,.62); dn=e(s,.18,1); z=lerp(.930,.548,dn); x=lerp(0,-.375,e(s,.05,1))
    p=dict(pelvis=A(x,0,z),pp=lerp(0,4,dn),pc=lerp(0,7,dn),ph=lerp(0,2,dn),knp=A(1,.08,0))
    h=hang(p,lerp(0,24,dn),lerp(0,-20,dn),lerp(16,34,dn))
    b=foot((lerp(.115,-.72,st),.115,.030+.10*np.sin(np.pi*st)),lerp(0,62,e(s,0,.7)))
    return merge(merge(p,**h),_L=b,_R=dict(ank=A(-.02,.10,AZ),fd=A(1,.06,0),fup=A(0,0,1)))
def bridge(s):
    s=ease(s); th=lerp(0,27,s)
    p=dict(pelvis=A(0,0,0),pp=-(90+th),pc=-(90+th*.80),ph=lerp(-86,-84,s))
    p['pelvis']=A(-.62,0,lerp(.142,.150,s))-trunk(p)[2]
    p['pelvis'][2]=max(p['pelvis'][2],.14)
    return dict(p,wr=A(-.095,.30,.030),elp=A(0,1,-.12),hd=A(1,.10,-.02),pn=A(0,0,-1),curl=4,ank=A(.285,.115,AZ),knp=A(.35,.05,1),fd=A(1,.08,0),fup=A(0,0,1))
def _push(s,ballx,t0,t1,wr,y,shift):
    s=ease(s); th=lerp(t0,t1,s); r=np.radians(th); u=A(np.cos(r),0,np.sin(r)); f=foot((ballx,.085,.030),min(90-th,72)); a=f['ank'].copy(); a[1]=0
    pit=90-th; return dict(pelvis=a+u*(LEG+.034),pp=pit-1,pc=pit,ph=pit-lerp(7,12,s),wr=wr,elp=A(-1,.80,.25),hd=A(1,.05,0),pn=A(0,0,-1),curl=0,clav=(lerp(.012,-.03,s),0,0),knp=A(.1,0,-1),**f)
def pushfull(s): return _push(s,-.99,15.8,2.8,A(.375,.265,.0215),0,0)
def pushinc(s): return _push(s,-.93,34.8,20.5,A(.285,.235,.42+.0215),0,0)
def _shin(d,pl): # pied libre : d = direction du tibia, plan sagittal, pl = pointe du pied
    d=n(d); f=A(-d[2],0,d[0]); return dict(fd=n(f*(1-pl)+d*pl),fup=n(-d*(1-pl)+f*pl))
def deadbug(s):                    # bras gauche + jambe droite
    k=ease(s); p=dict(pelvis=A(.02,0,.142),pp=-91,pc=-90,ph=-84); sh=trunk(p)[0]; hip=p['pelvis']+Ry(-91)@A(0,.095,-.04)
    def arm(f):
        f=np.radians(f); d=n(A(-np.sin(f),.05,np.cos(f))); return dict(wr=sh+d*.522,elp=A(np.cos(f),.5,np.sin(f)),hd=d,pn=A(0,-1,0),curl=8)
    def leg(k):
        a=np.radians(lerp(93,11,k)); t=A(np.cos(a),0,np.sin(a)); b=np.radians(lerp(2,9,k)); c=A(np.cos(b),0,np.sin(b)) ; an=hip+t*TH_+c*SH_; an[1]=.10
        return dict(ank=an,knp=A(-.2,.05,1),**_shin(c,.18))
    return merge(p,_L={**arm(lerp(2,80,k)),**leg(0)},_R={**arm(2),**leg(k)})
def birddog(s):                    # bras gauche + jambe droite
    k=ease(s); p=dict(pelvis=A(-.20,0,.492),pp=86,pc=84,ph=lerp(76,70,k)); sh=trunk(p)[0]; hip=p['pelvis']+Ry(86)@A(0,.095,-.04)
    g=dict(wr=A(sh[0]+.0,.185,.0215),elp=A(-.8,.7,.1),hd=A(1,.05,0),pn=A(0,0,-1),curl=0)
    f=np.radians(lerp(-88,5,k)); d=n(A(np.cos(f),.03,np.sin(f))); L=lerp(np.linalg.norm(sh-g['wr']),.522,e(s,0,.4)); 
    w=n(lerp(A(0,0,-1),A(0,-1,0),e(s,.05,.6))+A(0,-.02,0)); hd=n(lerp(g['hd'],A(np.cos(.09),.03,np.sin(.09)),e(s,0,.5)))
    arm=dict(wr=sh+d*L+A(0,0,.035*np.sin(np.pi*min(1,s*2))),elp=n(lerp(A(-.8,.7,.1),A(-.1,.6,-1),k)),hd=hd,pn=n(w-hd*(w@hd)),curl=6*k)
    kn=A(hip[0],.095,.066); g2=dict(ank=A(kn[0]-SH_*.999,.10,.072),knp=A(1,0,-1),fd=A(-1,0,-.06),fup=A(-.06,0,-1))
    a=np.radians(lerp(-93,182,0)); 
    t=np.radians(lerp(270,178,k)); td=A(np.cos(t),0,np.sin(t)); c=np.radians(lerp(180,177,k)-22*np.sin(np.pi*k)); cd=A(np.cos(c),0,np.sin(c)); an=hip+td*TH_+cd*SH_; an[1]=.10
    fo=_shin(cd,.0); m=e(s,.1,.8); fd=n(lerp(A(-1,0,-.06),A(-.45,0,-1),m)); up=n(lerp(A(-.06,0,-1),A(1,0,-.45),m))
    an=lerp(g2['ank'],an,e(s,0,.25)); 
    return merge(p,_L={**arm,**g2},_R={**g,'ank':an,'knp':A(.6,0,-1),'fd':fd,'fup':up})
def dance(s):                      # q=+1 : poids a gauche
    q=-np.cos(np.pi*s); m=np.sin(np.pi*s); z=.895-.035*(1-m)
    p=dict(pelvis=A(0,.105*q,z),RP=Rx(-7*q)@Rz(10*q),RC=Rx(5*q)@Rz(-15*q)@Ry(5),RH=Rx(3*q)@Rz(4*q)@Ry(2)); s1,s2,_,_=trunk(p); o={}
    for sd,sh,w in(('_L',s1,q),('_R',mir(s2),-q)):
        up=(1-w)/2; u=n(A(lerp(-.25,.35,up),.55,lerp(-.80,-.38,up))); f=n(A(lerp(.95,.45,up),lerp(-.25,.12,up),lerp(.10,1.0,up))); el=sh+u*UA; wr=el+f*FA
        pn=n(np.cross(f,n(np.cross(np.cross(u,f),f))))
        pit=n(f-u*(f@u)); pf=n(pit-f*(pit@f)); 
        d=dict(wr=wr,elp=-pit,hd=f,pn=np.cross(f,n(-u+f*(u@f))),curl=88)
        fr=(1-w)/2; fr=ease(fr); ft=foot((.115,lerp(.235,.165,fr),.030+.035*np.sin(np.pi*fr)),lerp(0,42,fr),8)
        o[sd]={**d,**ft,'knp':A(1,lerp(.30,.02,fr),0)}
    return merge(p,**o)
def rope(t):                       # cycle complet : un saut par tour de corde
    c=2*np.pi*t; a=np.clip((t-.30)/.52,0,1); up=np.sin(np.pi*a)*(.3<t<.82); cr=max(0,1-abs(((t-.10+.5)%1)-.5)/.24); cr=cr*cr*(3-2*cr); tau=lerp(16,38,up)-6*cr
    p=dict(pelvis=A(0,0,.935+.068*up-.040*cr),pp=2+2*cr,pc=4+2*cr,ph=0); sh=trunk(p)[0]
    el=sh+n(A(-.22,.30,-1))*UA; f=n(A(.62+.13*np.cos(c),.62,-.42+.16*np.sin(c))); w=el+f*FA; u=n(el-sh); pit=n(f-u*(f@u))
    return dict(p,wr=w,elp=-pit,hd=n(f+A(.10*np.cos(c),.10,.22*np.sin(c))),pn=np.cross(f,pit),curl=86,knp=A(1,.12,0),**foot((.115,.095,.030+.075*up),tau,6))
def bicycle(s):                    # q=+1 : coude gauche vers genou droit
    q=-np.cos(np.pi*s); p=dict(pelvis=A(.05,0,.142),RP=Ry(-83)@Rz(-5*q),RC=Ry(-49)@Rz(-34*q),RH=Ry(-40)@Rz(-27*q)); _,_,_,f=trunk(p); RC=p['RC']
    hip=p['pelvis']+Ry(-83)@A(0,.095,-.04); o={}
    for sd,m,w in(('_L',lambda v:v,q),('_R',mir,-q)):
        W=lambda v:m(RC@m(np.asarray(v,D))); wr=m(f(m(A(-.030,.150,1.715))))
        k=ease((1+w)/2); 
        a=np.radians(lerp(121,14,k)); b=np.radians(lerp(-2,8,k)+10*np.sin(np.pi*k)); t=A(np.cos(a),0,np.sin(a)); c=A(np.cos(b),0,np.sin(b)); an=hip+t*TH_+c*SH_; an[1]=.10
        o[sd]=dict(wr=wr,elp=W(A(.30,1,-.10)),hd=W(A(-.42,-.80,.35)),pn=W(A(.85,-.42,0)),curl=22,ank=an,knp=A(-.2,.08,1),**_shin(c,.35))
    return merge(p,**o)
def invrow(s):
    s=ease(s); th=lerp(4.8,20.5,s); r=np.radians(th); u=A(-np.cos(r),0,np.sin(r)); ax=.78; pel=A(ax,0,.104)+u*(LEG+.034); pit=-(90-th)
    return dict(pelvis=pel,pp=pit+1,pc=pit+lerp(3,-3,s),ph=pit+lerp(8,4,s),wr=A(-.43,.245,.735),elp=A(.55,.62,-1),hd=A(0,0,1),pn=A(1,0,0),curl=86,clav=(lerp(.03,-.03,s),0,0),ank=A(ax,.075,.104),knp=A(.1,0,1),**_shin(-u,.12))
BOX=.30
def stepup(s):                     # jambe gauche d'abord
    a=e(s,0,.34); r=e(s,.34,.92); g=e(s,.50,1); x=lerp(-.27,.115,e(s,.08,.84)); z=.930+BOX*r-.02*np.sin(np.pi*e(s,.1,.5))
    p=dict(pelvis=A(x,0,z),pp=14*np.sin(np.pi*e(s,.05,.95)),pc=16*np.sin(np.pi*e(s,.05,.95)),ph=4*np.sin(np.pi*s),knp=A(1,.06,0)); w=np.sin(np.pi*e(s,.02,.98))
    L=dict(ank=A(lerp(-.29,.095,e(s,.08,.34)),.10,AZ+BOX*e(s,0,.24)+.075*np.sin(np.pi*a)),fd=n(A(1,.05,.12*np.sin(np.pi*a))),fup=n(A(-.12*np.sin(np.pi*a),0,1)))
    tau=lerp(0,52,e(s,.30,.60))*(1-e(s,.72,1)); f=foot((lerp(-.155,.230,e(s,.56,.97)),.105,.030+BOX*e(s,.48,.80)+.075*np.sin(np.pi*g)),tau,3); f['toe']*=1-e(s,.52,.64)
    return merge(merge(p,**hang(p,-20*w,20*w,18+16*w)),_L=L,_R=f)
# ================= lot 3 : les 8 plus frequents =================
def W2(w): return mir(np.asarray(w,D))     # cible monde -> repere du cote droit
def breath(s): return (1-np.cos(np.pi*s))/2
def sideplank(s):                  # appui avant-bras droit, face camera
    b=breath(s); t=np.radians(16.9); u=A(np.cos(t),0,np.sin(t)); lf=A(-np.sin(t),0,np.cos(t)); R=np.stack([A(0,1,0),lf,u],1)
    pel=A(-.17,0,.366)+lf*lerp(-.030,.006,b); an=A(-.17,0,.366)-u*(LEG+.022)
    p=dict(pelvis=pel,RP=R,RC=R@Rx(lerp(-3,0,b)),RH=R@Rx(lerp(-2,2,b))); sl,sr,_,_=trunk(p); el=A(sr[0]+.005,0,.043)
    return merge(p,_L=dict(wr=sl+n(A(.02,.05,1))*.525,elp=A(.1,-1,0),hd=A(.02,.05,1),pn=A(0,1,-.05),curl=6,ank=an+lf*.055,knp=A(0,1,0),fd=A(0,1,0),fup=u),
        _R=dict(wr=W2(A(el[0]+.03,FA+.01,.046)),elp=W2(A(0,-.6,-1)),hd=W2(A(.08,1,0)),pn=W2(A(-1,.08,0)),curl=88,ank=W2(an-lf*.050),knp=W2(A(0,1,0)),fd=W2(A(0,1,0)),fup=W2(u)))
def climber(s):                    # q=+1 : genou droit rentre
    q=-np.cos(np.pi*s); m=np.sin(np.pi*s); p=dict(pelvis=A(-.07,0,.515+.012*m),RP=Ry(86)@Rz(3*q),RC=Ry(89),RH=Ry(80)); hip=p['pelvis']+Ry(86)@A(0,.095,-.04); o={}
    g=dict(wr=A(trunk(p)[0][0]+.01,.20,.0215),elp=A(-1,.8,.25),hd=A(1,.05,0),pn=A(0,0,-1),curl=0,knp=A(1,0,-1))
    for sd,k in(('_L',(1-q)/2),('_R',(1+q)/2)):
        f=foot((-.845,.10,.030),64); a=np.radians(lerp(205,322,k)); b=np.radians(lerp(196,168,k)-16*np.sin(np.pi*k)); t=A(np.cos(a),0,np.sin(a)); c=A(np.cos(b),0,np.sin(b)); an=hip+t*TH_+c*SH_; an[1]=.10
        w=e(k,0,.45); h=_shin(c,.30); r={**g,'ank':lerp(f['ank'],an,w),'fd':n(lerp(f['fd'],h['fd'],w)),'fup':n(lerp(f['fup'],h['fup'],w)),'toe':f['toe']*(1-w)}
        r['ank'][2]=max(r['ank'][2],.175); o[sd]=r
    return merge(p,**o)
def hollow(s):
    b=breath(s); p=dict(pelvis=A(.10,0,.142),pp=-84,pc=lerp(-66,-63,b),ph=lerp(-58,-54,b)); sh=trunk(p)[0]; d=n(A(-.92,.02,lerp(.34,.40,b)))
    a=np.radians(lerp(13,16.5,b)); c=A(np.cos(a),0,np.sin(a)); an=p['pelvis']+Ry(-84)@A(0,.095,-.04)+c*LEG*.997; an[1]=.075
    return dict(p,wr=sh+d*.525,elp=A(.2,.6,1),hd=d,pn=A(0,-1,0),curl=5,ank=an,knp=A(-.1,.05,1),**_shin(c,.72))
def revcrunch(s):
    k=ease(s); p=dict(pelvis=A(0,0,0),pp=lerp(-91,-134,k),pc=lerp(-90,-99,k),ph=-84); nk=trunk(p)[2]; p['pelvis']=A(-.52,0,lerp(.150,.158,k))-nk; p['pelvis'][2]=max(.142,p['pelvis'][2])
    a=np.radians(lerp(88,146,k)); b=np.radians(lerp(-8,28,k)); t=A(np.cos(a),0,np.sin(a)); c=A(np.cos(b),0,np.sin(b)); an=p['pelvis']+Ry(p['pp'])@A(0,.095,-.04)+t*TH_+c*SH_; an[1]=.075
    return dict(p,wr=A(.005,.30,.030),elp=A(0,1,-.12),hd=A(1,.10,-.02),pn=A(0,0,-1),curl=4,ank=an,knp=A(-.3,.05,1),**_shin(c,.35))
def _reach(p,wr,L,lo,hi):
    """inclinaison du buste pour que le bras garde la longueur L (bissection)"""
    f=lambda a:np.linalg.norm(trunk({**p,'pp':a-2,'pc':a})[0]-wr)-L
    for _ in range(40):
        m=(lo+hi)/2
        if f(m)>0: lo=m
        else: hi=m
    return (lo+hi)/2
def _pike(ballx,leg,tau,wr,y=.10,pitch=None):
    r=np.radians(leg); u=A(np.cos(r),0,np.sin(r)); f=foot((ballx,y,.030),tau); a=f['ank'].copy(); a[1]=0
    return dict(pelvis=a+u*LEG*.996+(u*.034 if pitch is None else Ry(pitch-2)@A(0,0,.04)),wr=wr,elp=A(-.5,1,.2),hd=A(1,.05,0),pn=A(0,0,-1),curl=0,knp=A(.6,0,-.6),**f)
_mem={}
def _legmax(ballx,tau,wr,key):
    """angle de jambes maximal en gardant les mains au sol, bras tendus dans l'axe du buste"""
    if key not in _mem:
        lo,hi=20,75
        for _ in range(40):
            m=(lo+hi)/2; q=_pike(ballx,m,tau,wr); c=q['pelvis']; line=np.degrees(np.arctan2(wr[0]-c[0],wr[2]-c[2])); q=_pike(ballx,m,tau,wr,pitch=line); c=q['pelvis']; line=np.degrees(np.arctan2(wr[0]-c[0],wr[2]-c[2]))
            gap=min(np.linalg.norm(trunk({**q,'pp':a-2,'pc':a})[0]-wr) for a in np.linspace(line-12,line+12,25))
            lo,hi=(m,hi) if gap<.522 else (lo,m)
        _mem[key]=lo-.5
    return _mem[key]
def _taut(ballx,leg,tau,wr):
    """jambes tendues ET bras tendus : bassin et inclinaison du buste resolus ensemble"""
    a=None
    for _ in range(12):
        q=_pike(ballx,leg,tau,wr,pitch=a); c=q['pelvis']; line=np.degrees(np.arctan2(wr[0]-c[0],wr[2]-c[2])); b=_reach(q,wr,.529,line-75,line); a=b if a is None else (a+b)/2
    return q,a
def dog(s):
    k=ease(s); wr=A(.375,.20,.0215); p,a=_taut(-.86,lerp(15.4,_legmax(-.86,34,wr,'dog'),k),lerp(70,34,k),wr)
    return dict(p,pp=a-2,pc=a,ph=a+lerp(-8,2,k))
def pike(s):
    k=ease(s); wr=A(.33,.215,.0215); top=_legmax(-.53,40,wr,'pike')
    if 'pk' not in _mem: _mem['pk']=_taut(-.53,top,40,wr)[1]
    a=lerp(_mem['pk'],145,k); p=_pike(-.53,lerp(top,43,k),lerp(40,58,k),wr,pitch=a)
    return dict(p,pp=a-2,pc=a,ph=a-lerp(6,26,k),elp=A(-1,.75,.2))
def updown(t):                     # cycle : gauche monte, droite monte, gauche descend, droite descend
    l=e(t,.06,.25)*(1-e(t,.56,.75)); r=e(t,.27,.46)*(1-e(t,.77,.96)); hi=e(t,.30,.48)*(1-e(t,.56,.75)); one=max(l,r)
    z=.322+.045*one*(1-hi)+.205*hi; roll=13*(l-r)
    th=np.arcsin((z-.165)/1.335); u=A(np.cos(th),0,np.sin(th)); f=foot((-.985,.12,.030),min(90-np.degrees(th),70)); a=f['ank'].copy(); a[1]=0; pit=90-np.degrees(th)
    p=dict(pelvis=a+u*(LEG+.028),RP=Ry(pit)@Rz(.55*roll),RC=Ry(pit)@Rz(roll),RH=Ry(pit-9)@Rz(.4*roll),knp=A(.1,0,-1),**f); o={}
    for sd,k,(a1,b1,a2,b2) in(('_L',l,(.06,.25,.56,.75)),('_R',r,(.27,.46,.77,.96))):
        g=lambda x,y:np.sin(np.pi*np.clip((t-x)/(y-x),0,1)); up=.050*(g(a1,b1)+g(a2,b2))
        o[sd]=dict(wr=A(lerp(.600,.375,k),lerp(.150,.205,k),lerp(.030,.0215,k)+up),elp=n(lerp(A(-.5,.14,-1),A(-1,.7,.15),k)),hd=n(A(1,lerp(-.12,.05,k),0)),pn=A(0,0,-1),curl=lerp(6,0,k))
    return merge(p,**o)
HANDLE=A(.40,0,1.07); TOWEL=.33
def onerow(s):                     # depart les deux mains sur la serviette (symetrique), la droite lache, puis tirage
    w=ease(np.clip(s/.40,0,1)); k=ease(np.clip((s-.30)/.70,0,1)); ax=-.03; th=np.radians(lerp(onerow.th,5.0,k)); u=A(-np.sin(th),0,np.cos(th)); pit=-np.degrees(th)
    p=dict(pelvis=A(ax,0,AZ)+u*(LEG+.03),RP=Ry(pit+1),RC=Ry(pit+lerp(3,-2,k))@Rz(w*lerp(-9,9,k)),RH=Ry(pit*.35),ank=A(ax,.11,AZ),knp=A(1,.1,0),fd=A(1,.12,0),fup=A(0,0,1)); sh=trunk(p)[0]
    d=n(lerp(n(sh-HANDLE),n(A(-1,.52,.10)),k)); d=n(lerp(d*A(1,0,1),d,w)); wr=HANDLE+d*(TOWEL+.10)+A(0,.048*(1-w),0)
    L=dict(wr=wr,elp=A(-1,.45,-.75),hd=n(-d+A(0,.1*w,0)),pn=A(0,-1,0),curl=88,clav=(lerp(.03,-.03,k),0,0))
    r=hang(p,0,-6,14)['_R']; s2=mir(trunk(p)[1]); g=HANDLE+n(d*A(1,0,1))*(TOWEL+.10)+A(0,.048,0)
    if w<1:
        v0,v1=g-s2,r['wr']-s2; m=lerp(np.linalg.norm(v0),np.linalg.norm(v1),w); r=dict(r,wr=s2+n(lerp(n(v0),n(v1),w))*m,elp=n(lerp(L['elp'],r['elp'],w)),hd=n(lerp(L['hd'],r['hd'],w)),pn=n(lerp(L['pn'],r['pn'],w)),curl=lerp(87.9,r['curl'],w))
    return merge(p,_R=r,_L=L)

def _plk(ball,th,yaw=0,y0=0):
    """corps gaine tete vers +X, pieds en appui sur l'avant ; yaw = decalage lateral des epaules"""
    r=np.radians(th); u=Rz(yaw)@A(np.cos(r),0,np.sin(r)); f=foot(ball,min(90-th,72)); a=f['ank'].copy(); a[1]=y0; pit=90-th; Z=Rz(yaw)
    return dict(pelvis=a+u*(LEG+.031),RP=Z@Ry(pit-1),RC=Z@Ry(pit),RH=Z@Ry(pit-9),knp=A(.1,0,-1),pn=A(0,0,-1),curl=0,hd=A(1,.05,0),elp=A(-1,.80,.25),**f)
STEP=.40
def decline(s):
    k=ease(s); return dict(_plk((-.97,.085,STEP+.030),lerp(-.8,-15.2,k)),wr=A(.375,.265,.0215),clav=(lerp(.012,-.03,k),0,0))
def widepush(s):
    k=ease(s); return dict(_plk((-.99,.085,.030),lerp(13.2,2.6,k)),wr=A(.375,.43,.0215),hd=A(1,.35,0),elp=A(-.55,1,.35),clav=(lerp(.012,-.03,k),0,0))
def archer(s):                     # charge sur le bras gauche
    k=ease(s); p=dict(_plk((-.99,.16,.030),lerp(12.4,3.2,k),7.6*k),clav=(lerp(.012,-.02,k),0,0)); p['pelvis']=p['pelvis']-A(.018*k,0,0)
    return merge(p,_L=dict(wr=A(.375,.45,.0215),hd=A(1,.30,0),elp=A(-.9,.8,.3)),_R=dict(wr=A(.375,.45,.0215),hd=n(lerp(A(1,.30,0),A(.55,1,0),k)),elp=A(-.5,.6,.6)))
def spider(s):                     # genou gauche vers le coude
    k=ease(s); p=dict(_plk((-.99,.085,.030),lerp(15.8,4.6,k)),wr=A(.375,.265,.0215),clav=(lerp(.012,-.03,k),0,0)); hip=p['pelvis']+p['RP']@A(0,.095,-.04); a0=p['ank']
    t=n(A(.60,.78,-.10)); c=n(A(-.88,.16,-.02)); an=hip+t*TH_+c*SH_; m=e(s,.0,.95); mid=lerp(a0,an,m)+A(0,.10,.05)*np.sin(np.pi*m)
    up=n(A(.30,.10,-1)); f1=n(A(.10,.85,-.30)); f1=n(f1-c*(f1@c)*.7); u1=n(-c-f1*(-c@f1)); w=e(s,.05,.75)
    pole=n(lerp(A(.2,.35,-1),A(.75,1,-.12),e(s,0,.6)))
    return merge(p,_L=dict(ank=mid,knp=pole,fd=n(lerp(p['fd'],f1,w)),fup=n(lerp(p['fup'],u1,w)),toe=p['toe']*(1-w)))
def _clasp(p,out=.30,up=-.10):
    """mains jointes devant la poitrine"""
    _,_,_,f=trunk(p); RC=rots(p)[1]; m=f(A(-.005,0,1.425))+RC@A(out,.030,up); return dict(wr=m,elp=RC@A(-.35,.75,-1),hd=RC@A(.55,-.10,.80),pn=A(0,-1,0),curl=14)
def sumo(s):
    k=ease(s); p=dict(pelvis=A(lerp(-.01,-.10,k),0,lerp(.880,.555,k)),pp=lerp(1,17,k),pc=lerp(2,13,k),ph=lerp(0,3,k),ank=A(-.02,.385,AZ),knp=A(.72,1,0),fd=Rz(38)@A(1,0,0),fup=A(0,0,1)); return dict(p,**_clasp(p))
def jsquat(t):                     # cycle : descente, detente, envol, reception
    d=e(t,.02,.34)*(1-e(t,.38,.54)); land=np.sin(np.pi*np.clip((t-.78)/.20,0,1)); a=np.clip((t-.52)/.28,0,1); air=4*a*(1-a); d=max(d,.30*land)
    ang=np.radians(lerp(6,70,d)-34*np.sin(np.pi*np.clip((t-.42)/.40,0,1))); pc=lerp(2,31,d); tau=lerp(0,30,e(t,.44,.54))*(1-e(t,.76,.84))
    pel=A(lerp(0,-.205,d),0,lerp(.932,.545,d)+.21*air+.030*tau/30); f=foot((.115,.170,.030+.21*air),tau,12); f['toe']*=1-min(1,air*2)*.6
    p=dict(pelvis=pel,pp=lerp(0,36,d),pc=pc,ph=lerp(0,8,d)); sh=trunk(p)[0]; u=n(A(np.sin(ang),.20,-np.cos(ang))); g=ang+np.radians(lerp(14,22,d)); v=n(A(np.sin(g),lerp(.14,-.16,d),-np.cos(g))); w=sh+u*UA+v*FA; pit=n(v-u*(v@u))
    if t<.02: f=dict(f)
    return dict(p,wr=w,elp=-pit,hd=v,pn=A(0,-1,-.1),curl=18,knp=A(1,.40,0),**f)
def sidelunge(s):                  # pas vers la gauche
    st=e(s,0,.52); dn=e(s,.10,.92); y=lerp(0,.52,e(s,.10,1)); p=dict(pelvis=A(lerp(0,-.17,dn),y,lerp(.918,.600,dn)),pp=lerp(0,30,dn),pc=lerp(1,26,dn),ph=lerp(0,8,dn)); c=_clasp(p); 
    def cl(m): return dict(wr=m(lerp(p['pelvis']+A(.10,.27,.02),c['wr'],e(s,0,.6))),elp=A(-1,.5,-.7),hd=n(lerp(A(.15,0,-1),c['hd'],e(s,0,.6))),pn=A(0,-1,0),curl=16)
    L=cl(lambda v:v); cr=p['pelvis']*A(1,0,1); R=dict(L); w=L['wr']; R['wr']=A(w[0],(w[1]-y)-y,w[2])      # cote droit en coordonnees miroir
    return merge(p,_L=dict(L,ank=A(-.02,lerp(.10,.76,st),AZ+.08*np.sin(np.pi*st)),knp=A(1,.22,0),fd=n(A(1,lerp(.06,.22,st),0)),fup=A(0,0,1)),_R=dict(R,ank=A(-.02,.10,AZ),knp=A(1,.05,0),fd=A(1,.06,0),fup=A(0,0,1)))
def bridge1(s):                    # depart deux pieds au sol (symetrique), la jambe droite se tend, puis montee
    w=ease(np.clip(s/.42,0,1)); s=np.clip((s-.34)/.66,0,1)
    q=bridge(s); k=ease(s); hip=q['pelvis']+Ry(q['pp'])@A(0,.095,-.04); a=np.radians(lerp(38,27,k)); d=A(np.cos(a),0,np.sin(a)); an=hip+d*LEG*.997; an[1]=.10; f=_shin(d,.30)
    return merge(q,_R=dict(ank=lerp(q['ank'],an,w)+A(0,0,.05*np.sin(np.pi*w)),knp=n(lerp(q['knp'],A(-.3,.05,1),w)),fd=n(lerp(q['fd'],f['fd'],w)),fup=n(lerp(q['fup'],f['fup'],w))))

def pjack(s):
    b=breath(s); h=np.sin(np.pi*s); y=lerp(.075,.36,b); base=_plk((-.97,.075,.030),15.4+.5*h); hx=np.sqrt(.82**2-.02**2)-np.sqrt(.82**2-(y-.095)**2)
    a=base['ank']+A(hx,0,.045*h); a[1]=y; return dict(base,ank=a,wr=A(.375,.225,.0215))
def hiknees(s):                    # q=+1 : genou droit haut
    q=-np.cos(np.pi*s); m=np.sin(np.pi*s); p=dict(pelvis=A(0,0,.925+.045*m),RP=Ry(-2)@Rz(6*q),RC=Ry(3)@Rz(-7*q),RH=Ry(0)); s1,s2,_,_=trunk(p); o={}
    for sd,sh,k in(('_L',s1,(1-q)/2),('_R',mir(s2),(1+q)/2)):
        f=foot((.115,.095,.030+.045*m),16); hip=p['pelvis']+p['RP']@A(0,.095 if sd=='_L' else -.095,-.04); hip=hip if sd=='_L' else mir(hip)
        a=np.radians(lerp(4,93,k)); b=np.radians(lerp(-4,-6,k)-48*np.sin(np.pi*k)); t=A(np.sin(a),0,-np.cos(a)); c=A(np.sin(b),0,-np.cos(b)); an=hip+t*TH_+c*SH_; an[1]=.095; w=e(k,0,.4); h=_shin(c,.18)
        g=np.radians(lerp(46,-40,k)); u=n(A(np.sin(g),.38,-np.cos(g))); g2=g+np.radians(92); v=n(A(np.sin(g2),.14,-np.cos(g2))); pit=n(v-u*(v@u))
        o[sd]=dict(ank=lerp(f['ank'],an,w),knp=A(1,.08,0),fd=n(lerp(f['fd'],h['fd'],w)),fup=n(lerp(f['fup'],h['fup'],w)),toe=f['toe']*(1-w),wr=sh+u*UA+v*FA,elp=-pit,hd=v,pn=A(0,-1,0),curl=45)
    return merge(p,**o)
# ================= lot 5 =================
def calf(s):
    k=ease(s); f=foot((.115,.095,.030),lerp(0,44,k)); a=f['ank']; p=dict(pelvis=A(a[0]+.012,0,a[2]+LEG+.036),pp=1,pc=2,ph=0,knp=A(1,.05,0),**f); return merge(p,**hang(p,2,2,12))
def calf1(s):                      # appui gauche ; depart et arrivee sur deux pieds
    u=e(s,0,.34); k=e(s,.36,1); f=foot((.115,.095-.0*u,.030),lerp(0,42,k)); a=f['ank']; p=dict(pelvis=A(a[0]+.012,.062*u,a[2]+LEG+.034-.004*u),RP=Rx(-2*u),RC=Rx(1.5*u)@Ry(2),RH=Ry(0),knp=A(1,.05,0))
    hip=mir(p['pelvis']+p['RP']@A(0,-.095,-.04)); t=np.radians(lerp(0,10,u)); b=np.radians(lerp(0,-72,u)); c=A(np.sin(b),0,-np.cos(b)); an=hip+A(np.sin(t),0,-np.cos(t))*TH_+c*SH_; an[1]=.095+.0*u; g=A(-.0205,.095,AZ); h=_shin(c,.25); w=e(u,0,.35)
    return merge(merge(p,**hang(p,2,2,12)),_L=f,_R=dict(ank=lerp(g,an,w),fd=n(lerp(A(1,.04,0),h['fd'],u)),fup=n(lerp(A(0,0,1),h['fup'],u))))
STR=.8355                          # longueur d'un pas
def walklunge(t):                  # demi-cycle : du bas (droite devant) au bas (gauche devant)
    X=STR*t; px=-.355+STR*(t-.085*np.sin(2*np.pi*t)); up=np.sin(np.pi*t)**2; p=dict(pelvis=A(px-X,0,.548+.352*up),pp=lerp(5,2,up),pc=lerp(8,3,up),ph=2,knp=A(1,.08,0),sol=X)
    w=e(t,.12,.88); h=hang(p,lerp(24,-20,w),lerp(-20,24,w),30)
    m=e(t,.10,.80); f0=foot((-.70,.105,.030),62); tau=62*(1-e(t,.10,.55))-14*np.sin(np.pi*np.clip((t-.5)/.34,0,1)); r=np.radians(tau); a=lerp(f0['ank'],A(STR,.105,AZ),m)+A(0,0,.10*np.sin(np.pi*m)**1.2); a[0]-=X
    L=dict(ank=a,fd=A(np.cos(r),.05,-np.sin(r)),fup=A(np.sin(r),0,np.cos(r)),toe=62*(1-e(t,.06,.26)))
    R=foot((.1355-X,.105,.030),62*e(t,.46,.98)); return merge(merge(p,**h),_L=L,_R=R)
def _run(p,sh,g,b=92,out=.18):
    g=np.radians(g); u=n(A(np.sin(g),out,-np.cos(g))); g2=g+np.radians(b); v=n(A(np.sin(g2),-.12+(out-.18)*1.6,-np.cos(g2))); pit=n(v-u*(v@u)); return dict(wr=sh+u*UA+v*FA,elp=-pit,hd=v,pn=A(0,-1,0),curl=45)
def jumplunge(t):                  # demi-cycle : droite devant -> gauche devant
    a=np.clip((t-.30)/.40,0,1); air=4*a*(1-a)*.17; g=e(t,.02,.32)*(1-e(t,.68,1)); p=dict(pelvis=A(0,0,.560+.265*g+air),pp=lerp(6,2,g),pc=lerp(9,3,g),ph=2,knp=A(1,.08,0)); s1,s2,_,_=trunk(p); w=e(t,.24,.76); m=ease(a)
    rear=foot((-.345,.10,.030),62); front=dict(ank=A(.355,.10,AZ),fd=A(1,.05,0),fup=A(0,0,1),toe=0)
    def mix(A0,B0,k,ex):
        r=dict(ank=lerp(A0['ank'],B0['ank'],k)+A(0,0,air*.95+ex),fd=n(lerp(A0['fd'],B0['fd'],k)),fup=n(lerp(A0['fup'],B0['fup'],k)),toe=lerp(A0['toe'],B0['toe'],k)); return r
    return merge(p,_L=dict(mix(rear,front,m,.05*np.sin(np.pi*a)),**_run(p,s1,lerp(34,-34,w))),_R=dict(mix(front,rear,m,0),**_run(p,mir(s2),lerp(-34,34,w))))
def bulgarian(s):
    k=ease(s); p=dict(pelvis=A(lerp(.02,-.07,k),0,lerp(.868,.590,k)),pp=lerp(5,14,k),pc=lerp(5,17,k),ph=lerp(1,5,k)); c=_clasp(p)
    return merge(dict(p,**c),_L=dict(ank=A(.25,.10,AZ),knp=A(1,.06,0),fd=A(1,.06,0),fup=A(0,0,1)),_R=dict(ank=A(-.455,.10,.40+.070),knp=A(1,.05,-.6),fd=A(-1,0,-.12),fup=A(.12,0,-1)))
def russian(s):                    # q=+1 : vers la gauche
    q=-np.cos(np.pi*s); p=dict(pelvis=A(-.10,0,.150),RP=Ry(-44)@Rz(6*q),RC=Ry(-34)@Rz(40*q),RH=Ry(-14)@Rz(24*q)); _,_,_,f=trunk(p); RC=p['RC']; c=f(A(.315,.05*q,1.215-.05*q*q)); o={}
    for sd,m,g in(('_L',lambda v:v,1),('_R',mir,-1)):
        W=lambda v:m(RC@m(np.asarray(v,D))); o[sd]=dict(wr=m(c+RC@A(0,.032*g,0)),elp=W(A(-.25,.9,-.75)),hd=W(A(.95,-.10,.05)),pn=W(A(0,-1,0)),curl=30)
    hip=p['pelvis']+Ry(-44)@A(0,.095,-.04); t,b=np.radians(50),np.radians(-14); c2=A(np.cos(b),0,np.sin(b)); an=hip+A(np.cos(t),0,np.sin(t))*TH_+c2*SH_; an[1]=.085
    return merge(p,**{k:dict(v,ank=an,knp=A(-.2,.05,1),**_shin(c2,.30)) for k,v in o.items()})
def flutter(s):
    q=-np.cos(np.pi*s); p=dict(pelvis=A(.02,0,.142),pp=-89,pc=-86,ph=-72); hip=p['pelvis']+Ry(-89)@A(0,.095,-.04); o={}
    for sd,g in(('_L',q),('_R',-q)):
        a=np.radians(16+9.5*g); c=A(np.cos(a),0,np.sin(a)); an=hip+c*LEG*.995; an[1]=.09; o[sd]=dict(ank=an,knp=A(-.1,.05,1),**_shin(c,.62))
    return merge(dict(p,wr=A(.035,.285,.030),elp=A(0,1,-.12),hd=A(1,.02,-.02),pn=A(0,0,-1),curl=4),**o)
def toetouch(s):
    k=ease(s); p=dict(pelvis=A(.06,0,.144),pp=lerp(-91,-78,k),pc=lerp(-90,-36,k),ph=lerp(-86,-24,k)); sh=trunk(p)[0]; hip=p['pelvis']+Ry(p['pp'])@A(0,.095,-.04); a=np.radians(lerp(88,97,k)); c=A(np.cos(a),0,np.sin(a)); an=hip+c*LEG*.997; an[1]=.075
    d=n(lerp(A(-.10,-.02,1),n(an+A(.02,.05,.10)-sh),k)); return dict(p,wr=sh+d*.525,elp=n(A(.6,.7,-.3)),hd=d,pn=A(0,-1,0),curl=5,ank=an,knp=A(-1,.05,.2),**_shin(c,.10))
DIPH=.42
def dips(s):
    k=ease(s); return dict(pelvis=A(-.105,0,lerp(.450,.232,k)),pp=lerp(-4,2,k),pc=lerp(-2,7,k),ph=lerp(0,3,k),wr=A(-.345,.235,DIPH+.0215),elp=A(-1,.12,.15),hd=A(1,-.02,-.05),pn=A(0,0,-1),curl=22,clav=(0,0,lerp(0,.022,k)),ank=A(.46,.10,AZ),knp=A(.25,.05,1),fd=A(1,.06,0),fup=A(0,0,1))
def boxing(t):                     # direct du gauche puis du droit
    w=lambda a:e(t,a,a+.13)*(1-e(t,a+.19,a+.40)); j,x=w(.05),w(.52); bob=.012*np.sin(4*np.pi*t); yw=-24-14*j+58*x
    p=dict(pelvis=A(.02+.035*j+.055*x,0,.872+bob-.012*x),RP=Ry(3)@Rz(-22-4*j+34*x),RC=Ry(6)@Rz(yw),RH=Ry(5)@Rz(-6+4*x)); s1,s2,_,_=trunk(p); hd=trunk(p)[2]; o={}
    for sd,m,sh,k,gd,tg in(('_L',lambda v:v,s1,j,A(.285,.125,-.015),.02),('_R',mir,s2,x,A(.225,-.130,-.025),-.02)):
        g=hd+gd; d=n(A(1,(tg-sh[1])*1.6,.06)); tip=sh+d*.522; wr=lerp(g,tip,k); v=n(lerp(n(A(.42,-.22*np.sign(gd[1]),1)),d,min(1,k*1.4))); pn=n(lerp(A(-.45,-np.sign(gd[1]),0),A(0,0,-1),k)); y=np.sign(gd[1])
        o[sd]=dict(wr=m(wr),elp=m(n(lerp(A(.05,.35*y,-1),A(-.1,.75*y,-.65),k))),hd=m(v),pn=m(n(pn-v*(pn@v))),curl=128)
    L=dict(ank=A(.20,.13,AZ),knp=A(1,-.05,0),fd=A(1,-.12,0),fup=A(0,0,1)); R=dict(foot((-.17,.17,.030),lerp(20,40,x),lerp(38,12,x)),knp=A(1,lerp(.55,.15,x),0))
    return merge(p,_L=dict(o['_L'],**L),_R=dict(o['_R'],**R))
# ================= lot 6 =================
def dipsd(s):
    k=ease(s); q=dips(s); q['pelvis']=q['pelvis']+A(.030,0,-.018); return dict(q,wr=A(-.366,.066,DIPH+.0215),elp=A(-1,.75,.10),hd=A(1,-.30,-.05))
def tappush(i):                    # images : 0-13 pompe, 14-22 main gauche a l'epaule droite, 23-31 l'inverse
    if i>22: return swap(tappush(i-9))
    k=ease(i/13) if i<14 else 0; m=e((i-13)/9) if i>13 else 0
    p=dict(_plk((-.99,.17,.030),lerp(15.6,2.8,k)),wr=A(.375,.225,.0215),clav=(lerp(.012,-.03,k),0,0))
    if m>0:
        p['pelvis']=p['pelvis']+A(0,-.035*m,0); p['RC']=p['RC']@Rz(3*m); sl,sr,_,_=trunk(p); h1=n(A(-.10,-1,.22)); tg=sr+p['RC']@A(.045,.030,.098); w1=tg-h1*.135; g=A(.375,.225,.0215)
        w=e(m,.05,1); hd=n(lerp(A(1,.05,0),h1,w)); pn=n(lerp(A(0,0,-1),A(-1,.05,.25),w)); pn=n(pn-hd*(pn@hd))
        p=merge(p,_L=dict(wr=lerp(g,w1,m)+A(.06,.03,.02)*np.sin(np.pi*m),elp=n(lerp(A(-1,.80,.25),A(-.2,.8,-1),e(m,0,.6))),hd=hd,pn=pn,curl=10*m))
    return p
def vup(s):
    k=ease(s); p=dict(pelvis=A(.0,0,.144),pp=lerp(-90,-66,k),pc=lerp(-88,-40,k),ph=lerp(-84,-28,k)); sh=trunk(p)[0]; hip=p['pelvis']+Ry(p['pp'])@A(0,.095,-.04); a=np.radians(lerp(3,60,k)); c=A(np.cos(a),0,np.sin(a)); an=hip+c*LEG*.997; an[1]=.075
    v=an-sh; g1=np.arctan2(v[2],v[0])+.03; g=lerp(np.radians(172),g1,k); d=n(A(np.cos(g),lerp(.02,-.10,k),np.sin(g))); return dict(p,wr=sh+d*.525,elp=n(A(-np.sin(g)*-.7,.55,-np.cos(g)*.9)),hd=d,pn=A(0,-1,0),curl=5,ank=an,knp=A(-.3,.05,1),**_shin(c,.60))
def sidelift(s):                   # planche laterale, jambe du dessus levee
    k=ease(s); p=sideplank(1); R=p['RP']; u,lf=R[:,2],R[:,1]; hip=p['pelvis']+R@A(0,.095,-.04); a=np.radians(lerp(-2,36,k)); d=-u*np.cos(a)+lf*np.sin(a); L=dict(p['_L'],ank=hip+d*LEG*.997,fup=-d); return dict(p,_L=L)
def _arms(p,g,b=8,out=.16,sd='_L'):        # bras leves devant : g = angle de l'humerus (deg)
    sh=trunk(p)[0] if sd=='_L' else mir(trunk(p)[1]); f=lambda x:n(A(np.sin(np.radians(x)),out,-np.cos(np.radians(x)))); u,v=f(g),f(g+b); pit=n(v-u*(v@u)); return dict(wr=sh+u*UA+v*FA,elp=-pit,hd=v,pn=A(0,-1,0),curl=14)
def burpee(i):                     # 0-8 debout->accroupi, 9-15 planche, 16-22 pompe, 23-30 saut
    g0=A(.375,.262,.0215); st=dict(pelvis=A(-.125,0,.930),pp=1,pc=2,ph=0)
    if i>22:
        v=(i-22)/8; a=e(v,0,.38); air=np.clip((v-.30)/.70,0,1); air=1-(1-air)**2; f=foot((0,.12,.030+.17*air),lerp(0,34,e(v,.05,.45))); p=dict(st,pelvis=A(f['ank'][0]+.012,0,f['ank'][2]+LEG+.030),knp=A(1,.1,0),**f); return dict(p,**_arms(p,lerp(4,128,e(v,0,.9)),8,.18))
    cr=dict(pelvis=A(-.072,0,.404),pp=66,pc=77,ph=58)
    if i<=8:
        k=ease(i/8); m=np.sin(np.pi*k); p={q:lerp(st[q],cr[q],k) for q in cr}; p['pelvis']=p['pelvis']+A(-.10*m,0,0); f=foot((0,.12,.030),lerp(0,38,e(k,.35,1))); p=dict(p,knp=A(1,-.02,0),**f); ar=_arms(p,lerp(4,62,min(1,k*1.4)),8,.18); w=e(k,.35,1)
        hd=n(lerp(ar['hd'],A(1,.05,0),w)); pn=n(lerp(A(0,-1,0),A(0,0,-1),w)); pn=n(pn-hd*(pn@hd)); return dict(p,wr=lerp(ar['wr'],g0,w),elp=n(lerp(ar['elp'],A(-1,.8,.25),w)),hd=hd,pn=pn,curl=14*(1-w))
    pl=_plk((-.99,.10,.030),15.8)
    if i<=15:
        k=ease((i-8)/7); h=np.sin(np.pi*k); pp0,pc0=74.2-1,74.2; p=dict(pelvis=lerp(cr['pelvis'],pl['pelvis'],k)+A(0,0,.20*h),pp=lerp(66,pp0,k)+24*h,pc=lerp(77,pc0,k)+20*h,ph=lerp(58,pc0-9,k)); f=foot((lerp(0,-.99,k),lerp(.12,.10,k),.030+.085*h),lerp(38,72,k)); f['toe']*=1-.5*h
        sh=trunk(p)[0]; gap=np.linalg.norm(sh-g0)-.528; p['pelvis']=p['pelvis']-(n(sh-g0)*max(0,gap)); return dict(p,wr=g0,elp=A(-1,.8,.25),hd=A(1,.05,0),pn=A(0,0,-1),curl=0,knp=n(A(lerp(1,.1,k),.18*(1-k),-k)),**f)
    k=ease((i-15)/7); return dict(_plk((-.99,.10,.030),lerp(15.8,2.8,k)),wr=g0,clav=(-.03*k,0,0))
def star(s):
    a=np.clip((s-.36)/.64,0,1); air=1-(1-a)**2; x=e(s,.0,.42); w=e(s,.34,.98); f=foot((.115,.09,.030),lerp(0,34,e(s,.22,.46))); p=dict(pelvis=A(lerp(-.09,0,x),0,lerp(.735,f['ank'][2]+LEG+.028,x)),pp=lerp(20,1,x),pc=lerp(26,2,x),ph=lerp(8,-2,x))
    y=lerp(.09,.40,w); p['pelvis'][2]+=.24*air-.075*w*0; hip=p['pelvis']+Ry(p['pp'])@A(0,.095,-.04)
    if a>0: v=n(A(f['ank'][0]-hip[0],y-.095,-np.sqrt(max(.01,.80**2-(y-.095)**2)))); an=lerp(f['ank']+A(0,0,.24*air),hip+v*.815,e(a,0,.5))
    else: an=f['ank']
    sh=trunk(p)[0]; g=np.radians(lerp(16,124,w)); roll=np.radians(80)*ease(np.clip((np.degrees(g)-45)/100,0,1)); d=n(A(.10+.25*(1-x)*0+.45*(1-e(s,.1,.5)),np.sin(g),-np.cos(g))); pit0=n(A(1,0,0)-d*d[0]); pit=pit0*np.cos(roll)+np.cross(pit0,d)*np.sin(roll); b=np.radians(lerp(26,8,w)); v=d*np.cos(b)+pit*np.sin(b); pf=pit*np.cos(b)-d*np.sin(b)
    return dict(p,wr=sh+d*UA+v*FA,elp=-pit,hd=v,pn=np.cross(v,pf),curl=12,ank=an,knp=A(1,.30,0),fd=f['fd']*A(1,1,1)+A(0,.18*w,0),fup=f['fup'],toe=f['toe']*(1-a*.5))
def skater(t):                     # demi-cycle : appui droit -> appui gauche
    y=lerp(-.40,.40,e(t,.10,.90)); a=np.clip((t-.30)/.38,0,1); air=4*a*(1-a)*.10; up=np.sin(np.pi*t)**2; dn=1-up; p=dict(pelvis=A(lerp(-.09,0,up),y,.735+.135*up+air),RP=Ry(lerp(24,9,up)),RC=Ry(lerp(33,13,up))@Rz(lerp(16,-16,e(t,.2,.9))),RH=Ry(6)); s1,s2,_,_=trunk(p)
    tr=dict(ank=A(-.40,-.34,.235),fd=n(A(.55,0,-1)),fup=n(A(1,0,.55))); pl=dict(ank=A(-.02,.44,AZ),fd=A(1,.05,0),fup=A(0,0,1))
    def leg(A0,B0,k,h): return dict(ank=lerp(A0['ank'],B0['ank'],k)+A(0,0,h),fd=n(lerp(A0['fd'],B0['fd'],k)),fup=n(lerp(A0['fup'],B0['fup'],k)),knp=A(1,.05,0))
    kl,kr=e(t,.12,.66),e(t,.34,.88); w=e(t,.15,.85); L=leg(tr,pl,kl,.05*np.sin(np.pi*kl)); R=leg(pl,tr,kr,.05*np.sin(np.pi*kr))
    return merge(p,_L=dict(L,**_run(p,s1,lerp(40,-48,w),lerp(105,55,w),.34)),_R=dict(R,**_run(p,mir(s2),lerp(-48,40,w),lerp(55,105,w),.34)))
def wallpulse(s):
    k=ease(s); z=lerp(.590,.515,k); return dict(pelvis=A(-.22,0,z),pp=0,pc=0,ph=0,wr=A(.045,.135,z+.112),elp=A(-.35,1,-.35),hd=A(1,-.10,-.10),pn=A(0,0,-1),curl=14,ank=A(.20,.115,AZ),knp=A(1,.06,0),fd=A(1,.06,0),fup=A(0,0,1))
def _prone(lift=0):
    p=dict(pelvis=A(-.12,0,.140),pp=90,pc=82-lift,ph=72-lift); hip=p['pelvis']+Ry(90)@A(0,.095,-.04); return dict(p,ank=A(hip[0]-LEG*.995,.10,.078),knp=A(0,0,-1),fd=A(-1,0,-.10),fup=A(-.10,0,-1))
def _flat(sh,u,v,pn):
    v=n(v); u=n(u); pn=n(pn-v*(pn@v)); pit=v-u*(v@u); th=np.cross(pn,v); el=-pit if np.linalg.norm(pit)>.12 else -(.6*th+.6*pn); return dict(wr=sh+u*UA+v*FA,elp=el,hd=v,pn=pn,curl=4)
def snowangel(s):
    k=ease(s); p=_prone(3); sh=trunk(p)[0]; f=np.radians(lerp(9,163,k)); d=A(-np.cos(f),np.sin(f),lerp(.02,.10,k)); g=f+np.radians(5); return dict(p,**_flat(sh,d,A(-np.cos(g),np.sin(g),d[2]),A(0,0,-1)))
def ytw(s):                        # 0 = Y, 1 = T, 2 = W
    p=_prone(5); sh=trunk(p)[0]; U=[A(.80,.60,.16),A(.02,1,.16),A(-.62,.78,.20)]; W=[A(.82,.57,.16),A(.06,1,.16),A(.80,.55,.16)]; a=ease(np.clip(s,0,1)); b=ease(np.clip(s-1,0,1)); return dict(p,**_flat(sh,lerp(lerp(U[0],U[1],a),U[2],b),lerp(lerp(W[0],W[1],a),W[2],b),A(0,0,-1)))
def ytw_i(i): return ytw(i/8)
# ================= lot 7 =================
def _lift(R,s,h=.085,b=.60):
    R['ank']=R['ank']+A(0,0,h*np.sin(np.pi*np.clip(s/b,0,1))); return R
def _stand1(s,z1,x1,pp,pc,ph,a0=0,y=.062):
    """depart sur deux pieds, transfert sur la jambe gauche, puis descente"""
    u=e(s,0,.32); k=e(s,.16,1); p=dict(pelvis=A(lerp(-.005,x1,k),y*u,lerp(.931,z1,k)),RP=Ry(pp*k),RC=Ry(2+(pc-2)*k),RH=Ry(ph*k)); hip=mir(p['pelvis']+p['RP']@A(0,-.095,-.04)); return p,u,k,hip
ST=lambda y=.095:dict(ank=A(-.0205,y,AZ),knp=A(1,.10,0),fd=A(1,.05,0),fup=A(0,0,1))
def _free(hip,t,b,w,pl):           # jambe libre : t cuisse, b tibia (deg, 0 = vers le bas, + = avant)
    t,b=np.radians(t),np.radians(b); c=A(np.sin(b),0,-np.cos(b)); an=hip+A(np.sin(t),0,-np.cos(t))*TH_+c*SH_; an[1]=.095; an[2]+=.075*np.sin(np.pi*np.clip(w*.5,0,1))*(1-w)*2; g=ST(); h=_shin(c,pl); return dict(ank=lerp(g['ank'],an,w),knp=A(1,.05,.05),fd=n(lerp(g['fd'],h['fd'],w)),fup=n(lerp(g['fup'],h['fup'],w)))
def pistol(s):
    p,u,k,hip=_stand1(s,.375,-.185,42,46,14); m=e(s,.02,.95); R=_free(hip,lerp(0,97,m),lerp(0,93,m)-26*np.sin(np.pi*m),e(s,0,.3),.12); return merge(merge(p,**{q:_arms(p,lerp(4,84,e(s,.05,.8)),5,.06,q) for q in('_L','_R')}),_L=ST(),_R=_lift(R,s))
def skatersq(s):
    p,u,k,hip=_stand1(s,.585,-.125,30,36,12); R=_free(hip,lerp(0,-16,e(s,.1,1))+8*u*(1-k),lerp(0,-97,e(s,0,.70)),e(s,0,.3),lerp(.25,.80,e(s,.15,.8))); return merge(merge(p,**{q:_arms(p,lerp(4,80,e(s,.05,.9)),5,.06,q) for q in('_L','_R')}),_L=ST(),_R=_lift(R,s,.11))
def sldl(s):
    p,u,k,hip=_stand1(s,.905,-.075,76,84,58); R=_free(hip,lerp(0,-84,e(s,.06,1)),lerp(0,-88,e(s,.04,1)),e(s,0,.3),.25); L=ST(); L['knp']=A(1,.05,0); return merge(merge(p,**{q:_arms(p,lerp(4,6,k),4,.04+.16*np.sin(np.pi*e(s,0,.75)),q) for q in('_L','_R')}),_L=L,_R=_lift(R,s))
def cossack(s):                    # q=+1 : assis sur la jambe gauche
    q=-np.cos(np.pi*s); d=q*q; z=lerp(.835,.455,d**.9); p=dict(pelvis=A(lerp(-.02,-.17,d),.352*q,z),RP=Ry(lerp(4,30,d))@Rx(0),RC=Ry(lerp(5,29,d))@Rx(4*q),RH=Ry(8*d)); _,_,_,f=trunk(p); RC=p['RC']; c=f(A(.30,0,1.33)); o={}
    for sd,m,w,g in(('_L',lambda v:v,q,1),('_R',mir,-q,-1)):
        st=ease(np.clip(-w,0,1)); W=lambda v:m(RC@m(np.asarray(v,D))); o[sd]=dict(wr=m(c+A(0,.030*g,0)),elp=W(A(-.35,.75,-1)),hd=W(A(.55,-.10,.80)),pn=W(A(0,-1,0)),curl=14,ank=A(-.02,.475,AZ-.010*st),knp=n(A(1,lerp(.45,.15,st),.02)),fd=n(lerp(A(1,.35,0),A(.62,.20,.78),st)),fup=n(lerp(A(0,0,1),A(-.55,-.45,.62),st)))
        fu=o[sd]['fup']-o[sd]['fd']*(o[sd]['fup']@o[sd]['fd']); o[sd]['fup']=n(fu)
    return merge(p,**o)
_hk=None
def hindu(t):
    """jambes tendues du debut a la fin : angle des jambes (tl) + angle du buste (ep) ; le corps passe par la ligne droite
       en bas (buste rasant) puis en haut (planche)"""
    global _hk
    if _hk is None:
        from scipy.interpolate import PchipInterpolator
        d=dog(1); h=d['pelvis']-d['ank']; t0=np.degrees(np.arctan2(h[2],h[0])); e0=90-d['pc']
        K=[(0,t0,e0,0,d['ph']-d['pc'],34),(.20,31,-27,0,-22,54),(.38,2.0,2.5,4,-26,71),(.58,-.5,49,20,-22,74),(.80,15.2,15.0,0,-9,70)]
        K=np.array([(a-1,*b) for a,*b in K]+K+[(a+1,*b) for a,*b in K],float); _hk=PchipInterpolator(K[:,0],K[:,1:])
    tl,ep,cv,hd,tau=_hk(t%1); f=foot((-.86,.10,.030),tau); r=np.radians(tl); u=A(np.cos(r),0,np.sin(r)); pit=90-ep; pp,pc=pit+cv,pit-.8*cv
    hip=f['ank']*A(1,0,1)+u*LEG*.996; p=dict(pelvis=hip-Ry(pp)@A(0,0,-.04),pp=pp,pc=pc,ph=pc+hd,wr=A(.375,.215,.0215),elp=A(-1,.50,.40),hd=A(1,.05,0),pn=A(0,0,-1),curl=0,knp=A(.5,0,-.8),**f)
    for _ in range(20):            # bras : jamais plus longs que nature, on incline le buste
        g=np.linalg.norm(trunk(p)[0]-p['wr'])-.528
        if g<=0: break
        p['pc']+=60*g*(1 if ep>0 else -1); p['pp']+=30*g*(1 if ep>0 else -1)
    return p
def clap(t):                       # cycle balistique : bas, poussee, envol + claquement, reception
    t=t%1; a,b=.30,.66; m=(a+b)/2; H=7.2; v=2*H/((b-a)/2)
    def her(x,s1): return (3*x*x-2*x**3)+(x**3-x*x)*s1
    if t<a: th=2.8+13*her(t/a,v*a/13)
    elif t<b: th=15.8+H*(1-((t-m)/((b-a)/2))**2)
    else: th=2.8+13*her((1-t)/(1-b),v*(1-b)/13)
    k=np.clip((15.8-th)/13,0,1); c=np.sin(np.pi*np.clip((t-a)/(b-a),0,1))**2 if a<t<b else 0; g=A(.375,.255,.0215); p=dict(_plk((-.99,.10,.030),th),clav=(lerp(.012,-.03,k),0,0)); sh=trunk(p)[0]
    w=np.clip(c*1.15,0,1); hd=n(lerp(A(1,.05,0),A(1,-.42,-.10),w)); pn=n(lerp(A(0,0,-1),A(-.40,-1,0),w)); lift=A(0,0,1)*max(0,np.linalg.norm(sh-g)-.525)
    return dict(p,wr=lerp(g+lift,A(sh[0]+.10,.030,sh[2]-.27),w),hd=hd,pn=n(pn-hd*(pn@hd)),elp=n(lerp(A(-1,.80,.25),A(-.55,1,.15),w)),curl=5*w)
PAS=.20
def _crawl(t,hx,fx,lift): return hx+PAS*(t-.5),fx+PAS*(t-.5),hx-PAS*(t-.5),fx-PAS*(t-.5),lift*np.sin(np.pi*t)
def bear(t):                       # demi-cycle : main gauche + pied droit avancent
    w=ease(t)*.6+t*.4; hs,fs,hp,fp,l=_crawl(w,.33,-.60,.075); hp,fp=.33-PAS*(t-.5),-.60-PAS*(t-.5); sw=np.sin(2*np.pi*(t-.5)*.5)
    p=dict(pelvis=A(-.145,.012*np.cos(np.pi*t),.590),RP=Ry(95)@Rz(-4*np.cos(np.pi*t)),RC=Ry(97)@Rz(3*np.cos(np.pi*t)),RH=Ry(76),sol=PAS*t,pas=PAS,elp=A(-1,.6,.2),pn=A(0,0,-1),curl=0,hd=A(1,.05,0),knp=A(1,.12,-1))
    tau=lambda x:np.clip(58+(-.60-x)*90,40,74); a=foot((fs,.11,.030+l*.8),tau(fs)); b=foot((fp,.11,.030),tau(fp)); return merge(p,_L=dict(b,wr=A(hs,.20,.0215+l)),_R=dict(a,wr=A(hp,.20,.0215)))
def crab(t):
    w=ease(t)*.6+t*.4; hs,fs,hp,fp,l=_crawl(w,-.455,.47,.065); hp,fp=-.455-PAS*(t-.5),.47-PAS*(t-.5)
    p=dict(pelvis=A(.0,.012*np.cos(np.pi*t),.325),RP=Ry(-72)@Rz(3*np.cos(np.pi*t)),RC=Ry(-64)@Rz(-3*np.cos(np.pi*t)),RH=Ry(-30),sol=PAS*t,pas=PAS,elp=A(-1,.35,.1),pn=A(0,0,-1),curl=0,hd=A(.75,.65,0),knp=A(.2,.05,1),fup=A(0,0,1),fd=A(1,.08,0))
    return merge(p,_L=dict(wr=A(hs,.225,.0215+l),ank=A(fp,.115,AZ)),_R=dict(wr=A(hp,.225,.0215),ank=A(fs,.115,AZ+l)))
def wipers(s):                     # q=+1 : jambes vers la gauche ; le bassin roule DANS LE SENS des jambes, buste et bras fixes
    q=-np.cos(np.pi*s); f=np.radians(58*q); d=n(A(.06,np.sin(f),np.cos(f))); RP=Ry(-90)@Rz(50*q); a=abs(q)
    p=dict(pelvis=A(.30,0,.150+.028*np.sin(np.pi/2*a)**2),RP=RP,RC=Ry(-90),RH=Ry(-85)); ce=trunk(dict(p,pelvis=A(.30,0,.150),RP=Ry(-90)))[2]; p['pelvis']=p['pelvis']+A(ce[0]-trunk(p)[2][0],-trunk(p)[2][1],0)
    sl,_,_,_=trunk(p); o={}; lat=RP@A(0,1,0); lat=n(lat-d*(lat@d))
    for sd,m,g in(('_L',lambda v:v,1),('_R',mir,-1)):
        hip=p['pelvis']+RP@A(0,.095*g,-.04); an=hip+n(d*LEG-lat*.030*g)*LEG*.995
        o[sd]=dict(ank=m(an),knp=m(A(-1,0,0)),fd=m(n(A(-1,0,0)+.75*d)),fup=m(n(-d-.75*A(1,0,0))))
    return merge(dict(p,wr=A(sl[0]+.02,sl[1]+.512,.032),elp=A(1,.05,-.12),hd=A(.05,1,-.03),pn=A(0,0,-1),curl=3),**o)
def revplank(s):
    k=ease(s); T=A(lerp(-.565,-.700,k),0,lerp(.522,.540,k)); b=np.radians(lerp(50,20.4,k)); an=A(.549,.085,.106); pit=-(90-np.degrees(b)); p=dict(pelvis=T+A(np.cos(b),0,-np.sin(b))*.475,pp=pit+lerp(-14,1,k),pc=pit,ph=pit+lerp(18,6,k)); sh=trunk(p)[0]; p['pelvis']=p['pelvis']+A(T[0]-sh[0],0,T[2]-sh[2])
    hip=p['pelvis']+Ry(p['pp'])@A(0,.095,-.04); c=n(an-hip); return dict(p,wr=A(-.690,.215,.0215),elp=A(-1,.35,.1),hd=A(1,.12,0),pn=A(0,0,-1),curl=0,ank=an,knp=A(.1,.02,1),**_shin(A(c[0],0,c[2]),.22))
onerow.th=24.0
for _ in range(30):
    _q=onerow(0); onerow.th+=60*(.522-np.linalg.norm(trunk(_q)[0]+Ry(-onerow.th)@A(0,.03,0)-_q['_L']['wr']))
# ---------- lot 7
def fastfeet(t):                   # demi-cycle : le pied gauche se leve, le droit est au sol
    m=np.sin(np.pi*t); p=dict(pelvis=A(-.135,-.014*m,.785+.010*m),RP=Ry(22)@Rz(-3*m),RC=Ry(28)@Rz(4*m),RH=Ry(8)); s1,s2,_,_=trunk(p)
    a=foot((.105,.150,.030),14,6); b=foot((.095,.150,.030+.125*m),14+16*m,6); b['toe']*=1-.6*m
    return merge(p,_L=dict(b,knp=A(1,.16,0),**_run(p,s1,12-34*m,86,.24)),_R=dict(a,knp=A(1,.16,0),**_run(p,mir(s2),12+34*m,86,.24)))
LSH=.20                            # hauteur des appuis du L-sit
def lsit(s):
    k=ease(s); p=dict(pelvis=A(-.02,0,lerp(.150,.268,k)),pp=lerp(-3,1,k),pc=lerp(4,9,k),ph=lerp(4,2,k)); hip=p['pelvis']+Ry(p['pp'])@A(0,.095,-.04); z=lerp(.106,.268,k); an=hip+n(A(np.sqrt(1-((z-hip[2])/LEG)**2),0,(z-hip[2])/LEG))*LEG*.996; an[1]=.080; c=n(an-hip)
    return dict(p,wr=A(.015,.280,LSH+.0215),elp=A(-1,.35,.1),hd=A(1,.04,0),pn=A(0,0,-1),curl=4,clav=(0,0,lerp(.012,-.012,k)),ank=an,knp=A(-.1,.03,1),**_shin(A(c[0],0,c[2]),lerp(.20,.62,k)))
def jtuck(t):                      # squat saute, genoux a la poitrine au sommet
    t=float(np.interp(t,(0,.42,.82,1),(0,.52,.80,1))); p=jsquat(t); a=np.clip((t-.52)/.28,0,1); m=np.sin(np.pi*a)**2      # plus d'images en l'air
    if m<=0: return p
    p=dict(p); p['pelvis']=p['pelvis']+A(-.03*m,0,.13*m); p['pp']=lerp(p['pp'],4,m); p['pc']=lerp(p['pc'],30,m); p['ph']=lerp(p['ph'],10,m); hip=p['pelvis']+Ry(p['pp'])@A(0,.095,-.04)
    h,b=np.radians(lerp(10,121,m)),np.radians(lerp(-8,-12,m)-30*np.sin(np.pi*m)); c=A(np.sin(b),0,-np.cos(b)); an=hip+A(np.sin(h),.05,-np.cos(h))*TH_+c*SH_; an[1]=lerp(p['ank'][1],.135,m); f=_shin(c,.45); w=min(1,m*1.6)
    p.update(ank=lerp(p['ank'],an,w),knp=n(lerp(A(1,.40,0),A(1,.16,.3),m)),fd=n(lerp(p['fd'],f['fd'],w)),fup=n(lerp(p['fup'],f['fup'],w)),toe=p['toe']*(1-w)); r=_arms(p,44,38,.34); g=np.radians
    u0=trunk(p)[0]; p.update(wr=lerp(jsquat(t)['wr']+p['pelvis']-jsquat(t)['pelvis'],r['wr'],m),elp=n(lerp(p['elp'],r['elp']+A(0,.5,0),m)),hd=n(lerp(p['hd'],r['hd'],m)))
    return p
def _side(sh,g,b,x):               # bras dans un plan frontal : g = angle humerus (0 bas, 180 haut), b = angle avant-bras
    g,b=np.radians(g),np.radians(b); u,v=n(A(x,np.sin(g),-np.cos(g))),n(A(0,np.sin(b),-np.cos(b))); return dict(wr=sh+u*UA+v*FA,elp=n(u-v*(u@v)),hd=v)
WX=-.40                            # face du mur derriere le dos
def wallangel(s):
    k=ease(s); p=dict(pelvis=A(WX+.150,0,.905),pp=-1,pc=0,ph=0); sh=trunk(p)[0]
    return dict(p,**_side(sh,lerp(66,146,k),lerp(172,170,k),-.20),pn=A(1,0,0),curl=6,ank=A(WX+.245,.115,AZ),knp=A(1,.10,0),fd=A(1,.08,0),fup=A(0,0,1))
WF=.285                            # face du mur devant
def wallslide(s):
    k=ease(s); p=dict(pelvis=A(-.005,0,.925),pp=5,pc=6,ph=lerp(0,-8,k)); sh=trunk(p)[0]; x=WF-.050; dy=lerp(.010,.055,k); dx=x-sh[0]; h=np.sqrt(UA**2-dx*dx-dy*dy); el=sh+A(dx,dy,lerp(-h,h,k)); d2=(sh+A(dx,dy,0))-sh
    a=lerp(-1,1,k)*np.arcsin(h/UA); r=np.hypot(dx,dy); dz=UA*np.sin(a); lx=dx; ly=np.sqrt(max(0,UA**2-dz*dz-dx*dx)); el=sh+A(lx,lerp(1,.75,k)*ly,dz); v=n(A(0,lerp(.02,.16,k),1)); wr=el+v*FA
    return dict(p,wr=wr,elp=n(el-(sh+wr)/2),hd=v,pn=A(1,0,0),curl=2,ank=A(-.115,.105,AZ),knp=A(1,.06,0),fd=A(1,.05,0),fup=A(0,0,1))
def _raise(s,u,lo,hi):             # sur le ventre : bras du sol vers le haut, dans la direction u
    k=ease(s); p=_prone(lerp(0,6,k)); sh=trunk(p)[0]; d=np.array(u,D); z0=(lo-sh[2])/(UA+FA); d[2]=lerp(z0,hi,k); return dict(p,**_flat(sh,d,A(u[0],u[1],d[2]),A(0,0,-1)))
def yraise(s): return _raise(s,(.80,.60,0),.058,.23)
def traise(s): return _raise(s,(.02,1,0),.058,.19)
PW=.10
def revwalk(t):                    # demi-cycle : main gauche + pied droit reculent (vers la tete)
    w=ease(t)*.6+t*.4; st=PW*(w-.5); pl=PW*(t-.5); q=np.cos(np.pi*t); T=A(-.700,0,.549); b=np.radians(12.5); pit=-(90-np.degrees(b)); p=dict(pelvis=A(0,0,0),RP=Ry(pit-1)@Rz(-2.5*q),RC=Ry(pit)@Rz(2*q),RH=Ry(pit+8)); mid=lambda: (trunk(p)[0]+trunk(p)[1])/2
    p['pelvis']=T-mid(); l=np.sin(np.pi*t); hx,fx=-.700,.500; o={}
    for sd,h,f,lh,lf in(('_L',hx-st,fx+pl,.042*l,0),('_R',hx+pl,fx-st,0,.045*l)):
        an=A(f,.095,.106+lf); hip=p['pelvis']+p['RP']@A(0,.095 if sd=='_L' else -.095,-.04); hip=hip if sd=='_L' else mir(hip); c=n(an-hip); o[sd]=dict(wr=A(h,.215,.0215+lh),ank=an,**_shin(A(c[0],0,c[2]),.20))
    return merge(dict(p,sol=-PW*t,pas=-PW,elp=A(-1,.35,.1),hd=A(1,.12,0),pn=A(0,0,-1),curl=0,knp=A(.1,.02,1)),**o)
def pseudo(s):                     # mains a hauteur de taille, epaules en avant des mains
    k=ease(s); return dict(_plk((-.99,.085,.030),lerp(14.4,3.0,k)),wr=A(.180,.262,.0215),hd=A(.55,.84,0),elp=A(-1,.55,.35),clav=(lerp(.012,-.02,k),0,0))
# ---------- lot 8
BAR=1.95; BOXN=.300                # barre de traction, caisse des negatives
def _pull(k,**o):                  # k=0 bras tendus, k=1 menton au-dessus de la barre ; jambes repliees derriere
    wz=BAR-.075; p=dict(pelvis=A(lerp(0,-.175,k),0,lerp(wz-.991,wz-.480,k)),pp=lerp(2,-6,k),pc=lerp(0,-10,k),ph=lerp(-6,-4,k),wr=A(-.030,.270,wz),elp=A(.12,.85,-1),hd=A(0,0,1),pn=A(1,0,0),curl=86,clav=(0,0,lerp(.022,-.012,k)))
    hip=p['pelvis']+Ry(p['pp'])@A(0,.095,-.04); a,b=np.radians(o.get('a',-8)),np.radians(o.get('b',-82)); c=A(np.sin(b),0,-np.cos(b)); an=hip+A(np.sin(a),0,-np.cos(a))*TH_+c*SH_; an[1]=.085
    return dict(p,ank=an,knp=A(1,.06,0),**_shin(c,.55)),hip
def isohold(t): return _pull(.985-.035*(1-np.cos(2*np.pi*t)),a=-8+2*np.sin(2*np.pi*t),b=-80+3*np.sin(2*np.pi*t))[0]
def negative(t):                   # descente lente, puis la caisse aide a remonter
    I=lambda x,y:float(np.interp(t,x,y)); k=ease(1-I((.04,.58),(0,1))) if t<.64 else ease(I((.70,.92),(0,1))); w=ease(I((.58,.70),(0,1))) if t<.8 else 1-ease(I((.88,1),(0,1)))
    p,hip=_pull(k,a=-10,b=-84)
    if w<=0: return p
    f=foot((.085,.105,BOXN+.030),lerp(22,48,k),4); v=f['ank']-hip; L=np.linalg.norm(v); an=hip+v*min(1,LEG*.985/L); an[1]=.105; h=np.sin(np.pi*w)*(.10 if k<.5 else 0)
    p.update(ank=lerp(p['ank'],an,w)+A(0,0,h),knp=A(1,.06+.25*w,0),fd=n(lerp(p['fd'],f['fd'],w)),fup=n(lerp(p['fup'],f['fup'],w)),toe=f['toe']*w*(1 if L<LEG*.985 else .5)); return p
RBAR=A(-.330,0,.815)               # barre basse des tirages inverses
def _barrow(s,y,pn,elp,top,cl=0):
    k=ease(s); wr=A(RBAR[0]-.030*pn,y,RBAR[2]-.075); ax=.78
    def body(th,k):
        r=np.radians(th); u=A(-np.cos(r),0,np.sin(r)); pit=-(90-th); return dict(pelvis=A(ax,0,.104)+u*(LEG+.034),pp=pit+1,pc=pit+lerp(3,-3,k),ph=pit+lerp(8,4,k),wr=wr,elp=elp,hd=A(0,0,1),pn=A(pn,0,0),curl=86,clav=(lerp(.03,-.03,k),0,0),ank=A(ax,.075,.104),knp=A(.1,0,1),**_shin(-u,.12))
    if ('br',y) not in _mem:
        th=2.0
        while th<top and np.linalg.norm(trunk(body(th,0))[0]+A(0,0,.03)-wr)>.526: th+=.1
        _mem['br',y]=th
    return body(lerp(_mem['br',y],top,k),k)
def ausrow(s): return _barrow(s,.225,1,A(.75,.50,-1),23.0)
def widerow(s): return _barrow(s,.420,1,A(.25,1.0,-.75),23.0)
def closerow(s): return _barrow(s,.090,-1,A(.95,.50,-1),22.0)
def revfly(s):                     # sur le ventre, coudes souples, omoplates serrees
    k=ease(s); p=_prone(lerp(0,8,k)); p['clav']=(lerp(0,-.03,k),0,0); sh=trunk(p)[0]; z0=(.060-sh[2])/(UA+FA); return dict(p,**_flat(sh,A(lerp(.10,-.06,k),1,lerp(z0,.26,k)),A(lerp(.75,.62,k),1,lerp(z0,.30,k)),A(0,0,-1)))
WH=.235                            # mur derriere l'equilibre
HB,HE,HSH=.486,30,.10            # epaules en bas, tete, hauteur des appuis
def hspu(s):
    k=ease(s); hz=lerp(.548+HSH,HB,k); sx=lerp(-.050,-.085,k); heel=WH-.113; a=np.arcsin((heel-sx)/(.475+LEG+.04)); p=dict(pelvis=A(0,0,0),pp=180+np.degrees(a)-1,pc=180+np.degrees(a)+1,ph=180+np.degrees(a)-lerp(14,HE,k)); p['pelvis']=A(sx,0,hz)-(trunk(p)[0]+trunk(p)[1])/2
    hip=p['pelvis']+Ry(p['pp'])@A(0,.095,-.04); u=n(A(heel,0,0)-hip*A(1,0,0)+A(0,0,1)*np.sqrt(LEG**2-(heel-hip[0])**2)); an=hip+u*LEG*.996; an[1]=.075
    return dict(p,wr=A(-.020,.275,HSH+.0215),hd=A(1,.10,0),pn=A(0,0,-1),curl=0,elp=A(-1,.55,.10),ank=an,knp=A(-1,.05,0),**_shin(u,.45))
def divebomb(s): return hindu(.58*(.5*ease(s)+.5*s))
def towelrow(s):                   # serviette passee autour de la poignee, un bout dans chaque main
    k=ease(s); ax=-.03
    def body(t):
        th=np.radians(t); u=A(-np.sin(th),0,np.cos(th)); pit=-t; p=dict(pelvis=A(ax,0,AZ)+u*(LEG+.03),pp=pit+1,pc=pit+lerp(3,-2,k),ph=pit*.35,ank=A(ax,.11,AZ),knp=A(1,.1,0),fd=A(1,.12,0),fup=A(0,0,1),clav=(lerp(.03,-.03,k),0,0)); sh=trunk(p)[0]
        d=n(lerp(n(sh*A(1,1.95,1)-HANDLE),n(A(-1,.50,.10)),k)); return p,sh,d,HANDLE+d*(TOWEL+.10)
    if 'tw' not in _mem:
        t=8.0
        while t<40 and np.linalg.norm(body(t)[1]-body(t)[3])<.505: t+=.1
        _mem['tw']=t
    p,sh,d,wr=body(lerp(_mem['tw'],5.0,k)); return dict(p,wr=wr,elp=A(-1,.45,-.75),hd=-d,pn=A(0,-1,0),curl=88)
if __name__=='__main__':
    print('inclinaison rowing',onerow.th)
    TS={'tappush':range(32),'burpee':range(31),'ytw':np.linspace(0,2,25)}
    for fn in(isohold,negative,ausrow,widerow,closerow,revfly,hspu,divebomb,towelrow,fastfeet,lsit,jtuck,wallangel,wallslide,yraise,traise,revwalk,pseudo,pistol,skatersq,sldl,cossack,hindu,clap,bear,crab,wipers,revplank,dipsd,tappush,vup,sidelift,burpee,star,skater,wallpulse,snowangel,ytw,calf,calf1,walklunge,jumplunge,bulgarian,russian,flutter,toetouch,dips,boxing,decline,widepush,archer,spider,sumo,jsquat,sidelunge,bridge1,pjack,hiknees,sideplank,climber,hollow,revcrunch,dog,pike,updown,onerow,lunge,bridge,pushfull,pushinc,deadbug,birddog,dance,rope,bicycle,invrow,stepup):
        bad=0; zmin=9; wz=9
        for s in TS.get(fn.__name__,np.linspace(0,1,25)):
            q=fn(s); M,i=solve(q)
            for sd,m in(('_L',lambda v:v),('_R',mir)):
                t={**q,**q.get(sd,{})}; bad=max(bad,np.linalg.norm(i['ank'+sd]-m(t['ank'])),np.linalg.norm(i['wr'+sd]-m(t['wr'])))
                kn=M['shin'+sd]@np.append(m(J['knee']),1); el=M['farm'+sd]@np.append(m(J['el']),1); zmin=min(zmin,kn[2],el[2]); wz=min(wz,i['wr'+sd][2],i['ball'+sd][2])
        print(f"{fn.__name__:9s} ecart IK {bad*1000:5.1f} mm  genou/coude min {zmin:.3f}  poignet/avant-pied min {wz:.3f}")
