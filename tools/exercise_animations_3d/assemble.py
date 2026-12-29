"""images out/<ex>_mix/f###.png -> assets/exercises/movements/<ex>/tutorial.webp (option --gif : preview/<Nom>.gif)

usage : python3 assemble.py [--gif] <ex> [ex...] | all"""
import subprocess,os,shutil,sys
from PIL import Image
# id : (nom, N, type, pause debut, pause fin, ms par image)
C=dict(pull_011=('Tirage isometrique',18,'cyc',0,0,110),pull_017=('Traction negative',46,'seq',0,0,75),pull_016=('Traction australienne',22,'pp',5,6,42),pull_019=('Rowing inverse prise large',22,'pp',5,6,42),
 pull_020=('Rowing inverse prise serree',22,'pp',5,6,42),pull_018=('Oiseau',14,'pp',4,9,55),pull_014=('Rowing serviette',22,'pp',5,6,45),push_019=('Pompes en equilibre',20,'pp',6,3,52),push_020=('Pompes plongeantes',26,'pp',5,6,52),
 cardio_011=('Pieds rapides',12,'cyc',0,0,38),core_017=('L-sit',18,'pp',4,16,50),legs_024=('Squat saute genoux poitrine',42,'cyc',0,0,42),pull_005=('Anges au mur',18,'pp',4,6,60),
 pull_010=('Glissades au mur',18,'pp',4,6,60),pull_006=('Elevations en Y',14,'pp',4,9,55),pull_007=('Elevations en T',14,'pp',4,9,55),pull_012=('Marche en planche inversee',26,'cyc',0,0,55),push_016=('Pompes pseudo planche',20,'pp',5,3,48),
 legs_001=('Squat',26,'pp',8,5,40),pull_015=('Rowing encadrement de porte',26,'pp',6,6,40),core_001=('Planche',24,'pp',0,0,70),
 push_008=('Pompes sur les genoux',24,'pp',6,3,40),cardio_001=('Jumping jacks',12,'pp',1,1,40),legs_006=('Fente arriere',17,'alt',4,5,50),legs_012=('Pont fessier',20,'pp',4,9,45),push_002=('Pompes inclinees',22,'pp',5,3,40),core_007=('Dead bug',16,'alt',3,7,55),
 core_008=('Bird dog',16,'alt',3,9,55),cardio_014=('Danse sur place',15,'pp',0,0,33),push_001=('Pompes',22,'pp',5,3,40),pull_001=('Tirage sous table',22,'pp',5,6,40),
 legs_020=('Montee sur banc',20,'alt',4,5,50),core_004=('Crunch velo',18,'pp',2,2,45),cardio_010=('Saut a la corde',15,'cyc',0,0,36),
 core_002=('Planche laterale',14,'pp',2,4,75),core_003=('Grimpeurs',13,'pp',0,0,33),core_009=('Corps creux',14,'pp',2,3,75),core_012=('Crunch inverse',20,'pp',4,4,45),
 core_018=('Planche vers chien tete en bas',22,'pp',5,8,50),core_020=('Planche haut-bas',36,'cyc',0,0,85),push_006=('Pompes pike',20,'pp',5,3,45),pull_013=('Rowing un bras',24,'alt',2,6,45),
 push_003=('Pompes declinees',20,'pp',5,3,42),push_005=('Pompes larges',20,'pp',5,3,42),push_009=('Pompes archer',15,'alt',4,4,60),push_011=('Pompes Spiderman',15,'alt',4,4,60),legs_021=('Squat sumo',20,'pp',5,4,48),
 legs_002=('Squat saute',30,'cyc',0,0,50),legs_009=('Fente laterale',16,'alt',3,5,58),legs_013=('Pont une jambe',20,'alt',2,7,52),core_013=('Planche sautee',10,'pp',1,1,36),cardio_002=('Genoux hauts',13,'pp',0,0,28),
 legs_010=('Mollets',18,'pp',4,7,45),legs_011=('Mollets une jambe',20,'alt',3,6,50),legs_007=('Fente marchee',38,'cyc',0,0,60),legs_008=('Fente sautee',32,'jl',3,0,58),legs_004=('Squat bulgare',20,'pp',4,4,50),
 core_005=('Twists russes',16,'pp',1,1,42),core_006=('Battements de jambes',9,'pp',0,0,34),core_011=('Touches d orteils',18,'pp',3,4,45),push_013=('Dips sur banc',20,'pp',4,3,46),cardio_009=('Boxe dans le vide',32,'cyc',0,0,42),
 push_014=('Dips diamant',20,'pp',4,3,46),push_012=('Pompes tapotement epaule',32,'seq',0,0,45),core_010=('V-ups',20,'pp',3,4,45),core_019=('Planche laterale jambe levee',18,'pp',3,5,50),cardio_004=('Burpees',31,'seq',0,0,50),
 cardio_006=('Sauts en etoile',15,'pp',2,1,42),cardio_005=('Sauts de patineur',34,'cyc',0,0,48),legs_025=('Chaise pulsee',10,'pp',1,1,50),pull_003=('Anges de neige inverses',20,'pp',3,4,58),pull_004=('Elevations Y-T-W',17,'seq',0,0,55),
 legs_003=('Pistol squat',19,'alt',3,4,58),legs_019=('Squat patineur',18,'alt',3,4,58),legs_018=('Souleve de terre une jambe',18,'alt',3,6,62),legs_023=('Squat cosaque',19,'pp',4,4,62),push_010=('Pompes hindoues',34,'seq',0,0,78),
 push_017=('Pompes claquees',26,'seq',0,0,48),core_014=('Marche de l ours',26,'cyc',0,0,52),core_015=('Marche du crabe',26,'cyc',0,0,52),core_016=('Essuie-glaces',19,'pp',3,3,68),pull_009=('Planche inversee',16,'pp',4,14,55))
F=lambda a,b:list(range(a,b+1)) if b>=a else list(range(a,b-1,-1))
SEQ=dict(push_017=[0]*3+F(1,25), push_010=[0]*4+F(1,20)+[20]*3+F(21,33),
 push_012=[0]*2+F(0,13)+[13]*2+F(12,0)+F(14,22)+[22]*3+F(21,14)+[0]*2+F(0,13)+[13]*2+F(12,0)+F(23,31)+[31]*3+F(30,23),
 cardio_004=[0]*2+F(0,22)+[22]+F(21,0)+F(23,30)+[30]+F(29,23), pull_017=[0]*8+F(1,45), pull_004=[0]*9+F(1,8)+[8]*9+F(9,16)+[16]*9+F(15,1))
# meme mouvement sous un autre identifiant dans l'appli
ALIAS=dict(legs_002=['cardio_012'],legs_008=['cardio_013','cardio_015'],legs_003=['legs_022'])
ASSETS=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../assets/exercises/movements')

def sequence(ex):
    """[[numero d'image, duree en ms], ...] pour une boucle complete"""
    _,N,ty,a,b,ms=C[ex]
    side=lambda f:[f(0)]*a+[f(i) for i in range(N)]+[f(N-1)]*b+[f(i) for i in range(N-2,0,-1)]
    if ty=='seq': sq=SEQ[ex]
    elif ty=='cyc': sq=list(range(N))
    elif ty=='jl': sq=[0]*a+list(range(N//2))+[N//2]*a+list(range(N//2,N))
    else: sq=side(lambda i:i)+(side(lambda i:0 if i==0 else N-1+i) if ty=='alt' else [])
    runs=[]
    for i in sq:
        if runs and runs[-1][0]==i: runs[-1][1]+=ms
        else: runs.append([i,ms])
    return runs,sq

def main(args):
    gif='--gif' in args; ids=[a for a in args if a!='--gif']; ids=list(C) if ids==['all'] else ids
    for ex in ids:
        runs,sq=sequence(ex); n,ms=C[ex][0],C[ex][5]; d=f'out/{ex}_mix/'
        im=[Image.open(f'{d}f{i:03d}.png').convert('RGB') for i,_ in runs]
        for t in [ex]+ALIAS.get(ex,[]):
            w=os.path.join(ASSETS,t); os.makedirs(w,exist_ok=True); p=os.path.join(w,'tutorial.webp')
            im[0].save(p,save_all=True,append_images=im[1:],duration=[x for _,x in runs],loop=0,quality=84,method=4)
            print(t,n,round(len(sq)*ms/1000,2),'s',os.path.getsize(p)//1024,'Ko',flush=True)
        if gif:
            shutil.rmtree('tmp',ignore_errors=True); os.makedirs('tmp'); os.makedirs('preview',exist_ok=True)
            for k,i in enumerate(sq): shutil.copy(f'{d}f{i:03d}.png',f'tmp/{k:03d}.png')
            subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(1000/ms),'-i','tmp/%03d.png','-vf','scale=720:-2:flags=lanczos,split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=sierra2_4a:diff_mode=rectangle','-loop','0',f'preview/{n}.gif'],check=True)

if __name__=='__main__': main(sys.argv[1:] or sys.exit(__doc__))
