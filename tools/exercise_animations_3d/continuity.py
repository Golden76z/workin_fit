"""fluidite : plus grand deplacement et plus grande rotation d'un os entre deux images qui se suivent, raccord compris"""
import sys
import numpy as np,poses,render,assemble
for ex in sys.argv[1:] or assemble.C:
    r=[i for i,_ in assemble.sequence(ex)[0]]; P=[]; Q=[]
    for i in r:
        M=poses.solve(render.posefor(ex,i))[0]; P.append(np.array([(m@np.append(poses.REST[b][0],1))[:3] for b,m in M.items()])); Q.append(np.array([m[:3,:3] for m in M.values()]))
    N=list(M); K=len(P); d=np.array([np.linalg.norm(P[(k+1)%K]-P[k],axis=1)*100 for k in range(K)]); a=np.array([[np.degrees(np.arccos(np.clip((np.trace(Q[(k+1)%K][b].T@Q[k][b])-1)/2,-1,1))) for b in range(len(N))] for k in range(K)])
    k,b=np.unravel_index(d.argmax(),d.shape); k2,b2=np.unravel_index(a.argmax(),a.shape); print(f'{ex} deplacement {d.max():.1f} cm {N[b]} (im.{r[k]}) | rotation {a.max():.0f} deg {N[b2]} (im.{r[k2]})')
