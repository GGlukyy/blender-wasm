from PIL import Image; import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
im=Image.open('/mnt/user-data/uploads/2e2b158b-image.png').convert('RGB'); s=im.size[0]/2297
G=np.asarray(im).astype(float).mean(2)
for n,b in {'lit head':(780,240,940,500),'mid head':(1050,420,1190,530),'dark band':(1050,610,1195,700),'chin dark':(960,730,1160,790),'torso':(900,960,1040,1200),'dark leg':(1050,1130,1080,1200)}.items():
    x0,y0,x1,y1=[int(v*s) for v in b]; g=G[y0:y1,x0:x1]; p=np.pad(g,4,mode='edge'); med=np.median(sw(p,(9,9)).reshape(*g.shape,-1),axis=2)
    q=np.pad(g,1,mode='edge'); mn=sw(q,(3,3)).reshape(*g.shape,-1).min(2); c=((med-g)>7)&(g<=mn)
    v=g[c]; print(f'{n:10s} surround {np.median(g):.0f} dots {c.sum():4d} /Mpx {c.sum()/g.size*1e6:.0f} dot value pct10/50/90 {np.percentile(v,[10,50,90]).round() if len(v) else None} hist(20) {np.histogram(v,bins=range(0,200,20))[0]}')
