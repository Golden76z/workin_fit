import sys,os; os.makedirs("preview",exist_ok=True)
from PIL import Image
n=int(sys.argv[1]); im=[Image.open(p).convert('RGB') for p in sys.argv[2:]]; w,h=im[0].size
s=Image.new('RGB',(w*n,h*-(-len(im)//n)))
for i,a in enumerate(im): s.paste(a,((i%n)*w,(i//n)*h))
s.save('preview/planche.png')
