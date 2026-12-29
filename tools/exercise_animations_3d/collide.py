"""collisions entre parties non voisines : profondeur de penetration (capsules des membres, mm)"""
import numpy as np,sys,poses,render
from model import J
R=dict(uarm=.045,farm=.037,hand=.030,thigh=.070,shin=.045,foot=.048); SG=dict(uarm=('sh','el'),farm=('el','wr'),hand=('wr','ft'),thigh=('hip','knee'),shin=('knee','ank'),foot=('ank','toe'))
def segs(p):
    M=poses.solve(p)[0]; o={}
    for b,(a,c) in SG.items():
        for s,m in(('_L',np.array([1,1,1.])),('_R',np.array([1,-1,1.]))):
            f=lambda q,bn:(M[bn+s]@np.append(np.asarray(J[q],float)*m,1))[:3]; o[b+s]=(f(a,b if b!='farm' else 'farm'),f(c,{'uarm':'uarm2','farm':'fwrist','hand':'fing','foot':'toe'}.get(b,b)),R[b])
    c=lambda q,bn:(M[bn]@np.append(np.asarray(q,float),1))[:3]; o['ventre']=(c((0,0,1.02),'spine'),c((0,0,1.14),'spine'),.105); o['buste']=(c((0,0,1.22),'chest'),c((0,0,1.36),'chest'),.115); o['tete']=(c((0,0,1.64),'head'),c((0,0,1.70),'head'),.10); return o
def dist(a,b,c,d):
    t=np.linspace(0,1,15); P=a+(b-a)*t[:,None]; Q=c+(d-c)*t[:,None]; return np.linalg.norm(P[:,None]-Q[None],axis=-1).min()
SKIP={frozenset(x) for x in(('uarm','farm'),('farm','hand'),('thigh','shin'),('shin','foot'),('uarm','buste'),('thigh','ventre'),('ventre','buste'))}
def run(ex):
    w={}
    for i in range(render.EX[ex][4]):
        s=segs(render.posefor(ex,i)); k=list(s)
        for x in range(len(k)):
            for y in range(x):
                a,b=k[x],k[y]; A,B=a.split('_')[0],b.split('_')[0]
                if frozenset((A,B)) in SKIP and (a[-2:]==b[-2:] or 'buste' in(A,B) or 'ventre' in(A,B)): continue
                if A==B=='thigh': continue
                d=(dist(s[a][0],s[a][1],s[b][0],s[b][1])-s[a][2]-s[b][2])*1000
                if d<-8 and d<w.get((b,a),(0,))[0]: w[(b,a)]=(round(d),i)
    return w
if __name__=='__main__':
    for ex in sys.argv[1:] or render.EX:
        w=run(ex)
        if w: print(ex,'; '.join(f'{a}/{b} {d} mm (im.{i})' for (a,b),(d,i) in sorted(w.items(),key=lambda x:x[1][0])[:5]))
