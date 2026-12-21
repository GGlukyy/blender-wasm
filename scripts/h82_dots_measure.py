from PIL import Image
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
def agx_free_lin(s): 
    s=s/255.; return np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)
for f,box in (('/mnt/user-data/uploads/b3f1043f-image.png',(640,520,1380,900)),('/mnt/user-data/uploads/f6e7e883-image.png',(560,660,1230,1150)),('/mnt/user-data/uploads/5305479a-image.png',(930,340,1200,740))):
    im=Image.open(f).convert('RGB'); s=im.size[0]/2297; b=[int(v*s) for v in box]
    g=np.asarray(im.crop(b)).astype(float).mean(2); p=np.pad(g,4,mode='edge')
    med=np.median(sw(p,(9,9)).reshape(*g.shape,-1),axis=2); m=(med-g)>10
    # local minima only (dot centres)
    q=np.pad(g,1,mode='edge'); mn=sw(q,(3,3)).reshape(*g.shape,-1).min(2); c=m&(g<=mn)
    r=(g/med)[c]; print(f[-20:],im.size,'dots',c.sum(),'per Mpx',int(c.sum()/g.size*1e6),'ratio pct',np.percentile(r,[1,10,25,50,75,90]).round(2)); print('   hist',np.histogram(r,bins=np.arange(0.3,1.01,.05))[0])
