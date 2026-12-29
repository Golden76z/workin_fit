"""controle sur la vraie surface : point le plus bas de chaque partie, toutes les images de tous les exercices"""
import numpy as np,sys,poses,render
from model import BONES
c=np.load('char.npz'); P={}
for o in('body','shoe','sole','shorts','tank','hair'):
    v,w=c[o+'_v'],c[o+'_w']; s=slice(None,None,9 if o=='body' else 5); P[o]=(np.c_[v[s],np.ones(len(v[s]))],w[s])
bad={}
for ex in(sys.argv[1:] or render.EX):
    for i in range(render.EX[ex][4]):
        M=poses.solve(render.posefor(ex,i))[0]; T=np.stack([M[b] for b in BONES])
        for o,(v,w) in P.items():
            z=np.einsum('vb,bj,vj->v',w,T[:,2],v).min()
            if z<-.010: k=(ex,o); bad.setdefault(k,[0,0,0]); q=bad[k]; q[0]+=1; (q.__setitem__(1,z),q.__setitem__(2,i)) if z<q[1] else None
for (e,o),(n,z,i) in sorted(bad.items(),key=lambda x:x[1][1]): print(f'{e:11s}{o:7s} {n:3d} images, pire {z*1000:6.0f} mm (image {i})')
print('fini')
