"""Small OpenPIV environment worker: actual decoded frames, no training."""
from pathlib import Path
import sys,json
import cv2,numpy as np
from scipy.interpolate import RegularGridInterpolator
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT));from scripts.pilot_v03 import piv
cv2.setNumThreads(1)
config=json.loads(Path(sys.argv[1]).read_text(encoding='utf8'));out=ROOT/'ceus_v22/experiments/vision';out.mkdir(exist_ok=True)
rng=np.random.default_rng(22);a=(rng.random((128,128))*255).astype('uint8');b=cv2.warpAffine(a,np.float32([[1,0,2],[0,1,1]]),(128,128));_,_,f,_=piv.first(a,b,32);sign=np.sign(np.nanmedian(f,axis=(0,1)));original=piv.first
def calibrated_first(a,b,w):
 x,y,f,q=original(a,b,w);return x,y,f*sign,q
piv.first=calibrated_first
sanity=piv.two_pass(a,b,32);check=np.nanmedian(sanity['flow'],axis=(0,1));assert np.max(abs(check-[2,1]))<.3
for item in config:
 folder=Path(item['folder']);cap=cv2.VideoCapture(str(folder/'video.mp4'));frames=[]
 while len(frames)<7:
  ok,im=cap.read()
  if not ok:break
  frames.append(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY))
 cap.release();e=np.load(folder/'image_estimates.npz');grid=e['grid'];pairs=[0,min(4,len(frames)-2)];methods={m:[] for m in ['NCC','Farneback','two_pass_PIV']}
 for i in pairs:
  a,b=frames[i:i+2];flow=cv2.calcOpticalFlowFarneback(a,b,None,.5,4,21,4,7,1.5,0);methods['Farneback'].append(flow[grid[:,1].astype(int),grid[:,0].astype(int)]);methods['NCC'].append(e['flow'][i]);p=piv.pair(a,b,32);v=p['flow'].copy();v[~p['valid']]=np.nan;methods['two_pass_PIV'].append(RegularGridInterpolator((p['y'][:,0],p['x'][0]),v,bounds_error=False,fill_value=np.nan)(grid[:,::-1]))
 np.savez_compressed(out/(item['name']+'.npz'),pair_indices=pairs,grid=grid,axis_test_displacement=check,**{m:np.stack(v) for m,v in methods.items()});print('FRONTEND',item['name'],flush=True)

# A fixed external orthographic particle crop, same source frame0->1 for all methods.
from scripts.city_production_v11.image_math import ncc
article=ROOT/'data/extracted/bodart/00_article_cases/00_article_cases';cap=cv2.VideoCapture(str(article/'01_particles.mp4'));frames=[]
for i in range(2):
 ok,im=cap.read();assert ok;frames.append(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)[1100:1612,1400:1912])
cap.release();grid=np.array([(x,y) for y in range(40,472,32) for x in range(40,472,32)]);a,b=frames;f,cc=ncc(a,b,grid,32,24);f[cc<.6]=np.nan;dense=cv2.calcOpticalFlowFarneback(a,b,None,.5,4,21,4,7,1.5,0);p=piv.pair(a,b,32);vv=p['flow'].copy();vv[~p['valid']]=np.nan;pflow=RegularGridInterpolator((p['y'][:,0],p['x'][0]),vv,bounds_error=False,fill_value=np.nan)(grid[:,::-1]);flows=dict(NCC=f,Farneback=dense[grid[:,1],grid[:,0]],two_pass_PIV=pflow);pixel=grid+[1400,1100];world=np.c_[(pixel[:,0]/1560-1+4.70377)/.188679,(1-pixel[:,1]/1320)/.222985];refs=[]
for i in [0,1]:
 arr=np.loadtxt(article/f'00_reference_velocities/ref_vel{i:04}.dat',skiprows=1);xs=np.unique(arr[:,0]);ys=np.unique(arr[:,1]);order=np.lexsort((arr[:,0],arr[:,1]));v=arr[order,2:4].reshape(len(ys),len(xs),2);refs.append(RegularGridInterpolator((ys,xs),v,bounds_error=False,fill_value=np.nan)(world[:,::-1]))
scale=np.array([1/(1560*.188679),-1/(1320*.222985)])*30
np.savez_compressed(out/'Bodart_frontends.npz',pixel_xy=pixel,world_xy=world,reference_forward=refs[0],reference_next=refs[1],reference_center=(refs[0]+refs[1])/2,**{name:flow*scale for name,flow in flows.items()});print('BODART_FRONTEND',len(grid),flush=True)
