"""vues multiples : look.py exo images... ; 3 cameras : actuelle, cote, dessus"""
import sys,os; os.environ.setdefault('SPP','10')
import bpy,render,poses; from mathutils import Vector
ex=sys.argv[1]; ids=[int(x) for x in sys.argv[2].split(',')]; render.STYLE='mix'; S,ao=render.build(ex,(640,400),10); cam=S.camera; os.makedirs('preview/look',exist_ok=True)
t=Vector((.1,0,.3)); V=[None,(( -.3,3.9,1.2),50),((.1,.02,4.6),50)]
base=(cam.location.copy(),cam.rotation_euler.copy(),cam.data.lens); n=0
for i in ids:
    render.setpose(ao,render.posefor(ex,i))
    for k,v in enumerate(V):
        if v is None: cam.location,cam.rotation_euler,cam.data.lens=base
        else: cam.location=v[0]; cam.rotation_euler=(t-Vector(v[0])).to_track_quat('-Z','Y').to_euler(); cam.data.lens=v[1]
        S.render.filepath=f'preview/look/{n:02d}.png'; n+=1; bpy.ops.render.render(write_still=True)
