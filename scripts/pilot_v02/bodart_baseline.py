"""Source-prescribed Case 1 IA60 asymmetric search using normalized correlation.

Grid sampling differs from author grid; Eulerian time convention is not silently certified.
"""
from .common import *
from .numerics import metrics
from scripts.pilot.pipeline import camera
from scripts.pilot.core import project,unproject
import cv2,av
from scipy.interpolate import RegularGridInterpolator
cv2.setNumThreads(1)

def correlate(a,b,centers):
 flow=[];quality=[]
 for x,y in centers.astype(int):
  template=a[y-30:y+30,x-30:x+30];search=b[y-40:y+40,x-30:x+55]
  if template.shape!=(60,60) or search.shape!=(80,85):flow.append([np.nan,np.nan]);quality.append(np.nan);continue
  cc=cv2.matchTemplate(search,template,cv2.TM_CCOEFF_NORMED);row,col=np.unravel_index(np.argmax(cc),cc.shape);peak=float(cc[row,col]);delta=[]
  for i,axis in [(col,1),(row,0)]:
   if i==0 or i==cc.shape[axis]-1:delta.append(0.);continue
   aa=cc[row,col-1] if axis==1 else cc[row-1,col];bb=cc[row,col+1] if axis==1 else cc[row+1,col];l,c,r=np.log(np.maximum([aa,peak,bb],1e-8));den=2*l-4*c+2*r;delta.append(float((l-r)/den) if abs(den)>1e-12 else 0.)
  flow.append([col+delta[0],row-10+delta[1]]);quality.append(peak)
 return np.asarray(flow),np.asarray(quality)

def run(cfg,resume=True):
 ref=np.load(V01/'references/bodart_unique.npz');xy=ref['xy'];vel=ref['velocity'];xx=np.unique(xy[:,0]);yy=np.unique(xy[:,1]);order=np.lexsort((xy[:,1],xy[:,0]));fields=vel[:,order].reshape(len(vel),len(xx),len(yy),2);folder=OUT/'references/bodart_source_baseline';folder.mkdir(exist_ok=True,parents=True);rows=[]
 for case in cfg['bodart']['orthographic']:
  key=signature(cfg,[ARTICLE/(case+'.mp4'),Path(__file__)]);target=folder/(case+'.npz');marker=folder/(case+'.json')
  if resume and target.exists() and marker.exists() and json.loads(marker.read_text(encoding='utf8')).get('signature')==key:rows.extend(json.loads(marker.read_text(encoding='utf8'))['metrics']);continue
  k,w,h,_=camera(case)
  # Source Case1 uses30x25 points. Exact author grid coordinates are unavailable;
  # evaluate the full supplied reference domain with a predeclared .01m border.
  wx,wy=np.meshgrid(np.linspace(xx.min()+.01,xx.max()-.01,30),np.linspace(yy.min()+.01,yy.max()-.01,25));centers=np.rint(project(np.c_[wx.ravel(),wy.ravel(),np.zeros(wx.size)],k,w,h)).astype(int);world=unproject(centers,k,w,h,0);raw=[];qs=[];refs=[];nextrefs=[];starts=[];ends=[];previous=None
  with av.open(str(ARTICLE/(case+'.mp4'))) as video:
   for i,f in enumerate(video.decode(video=0)):
    im=f.to_ndarray(format='gray');t=float(f.pts*f.time_base)
    if previous is not None:
     pt,a=previous;flow,q=correlate(a,im,centers);velocity=(unproject(centers+flow,k,w,h,0)-world)/(t-pt);raw.append(velocity);qs.append(q);starts.append(pt);ends.append(t);refs.append(RegularGridInterpolator((xx,yy),fields[i-1],bounds_error=False,fill_value=np.nan)(world));nextrefs.append(RegularGridInterpolator((xx,yy),fields[i],bounds_error=False,fill_value=np.nan)(world) if i<len(fields) else np.full_like(world,np.nan))
    previous=(t,im)
    if i%50==0:print('SOURCE_NCC',case,i,flush=True)
  raw=np.asarray(raw);reference=np.asarray(refs);nextref=np.asarray(nextrefs);q=np.asarray(qs);valid=(q>.85)&np.isfinite(raw).all(-1);starts=np.asarray(starts);ends=np.asarray(ends);scale=1/(w/2*k[0,0])
  np.savez_compressed(target,prediction=raw,reference=reference,next_reference=nextref,valid=valid,normalized_peak=q,xy=world,pixel_xy=centers,t_start=starts,t_end=ends,scale_m_per_pixel=scale)
  result=[]
  for scope,mask in [('development',starts<2),('held_out_test',starts>=2),('all',np.ones(len(starts),bool))]:
   for alignment,rv in [('forward_i',reference),('center_average_i_i_plus_1',.5*(reference+nextref)),('next_i_plus_1',nextref)]:
    m=metrics(raw[mask],rv[mask],valid[mask]);error=np.linalg.norm(raw[mask]-rv[mask],axis=-1);eligible=valid[mask]&np.isfinite(error);m.update(case=case,method='normalized_cross_correlation_source_Case1_IA60_SAx0to25_SAyMinus10to10_corr085',scope=scope,reference_alignment=alignment,epe_under_1px=float((error[eligible]*(ends-starts)[mask,None].repeat(len(world),axis=1)[eligible]/scale<1).mean()) if eligible.any() else None,grid_points=len(world),grid_spacing_px='30x25_full_reference_domain_.01m_border',source_author_grid_not_identical=True,reference_class='C',pairing='S2_CONDITIONAL_TIME_CONVENTION');result.append(m)
  rows.extend(result);dump(marker,dict(signature=key,metrics=result,source_parameters='Bodart2022 Case1 IA60, asymmetric x[0,25],y[-10,10],corr>.85; Gaussian subpixel;30fps;30x25grid count',remaining_differences='Exact author grid coordinates unavailable; declared full reference domain used. Boundary peak treatment differs, reference v3 field_i convention unconfirmed; not exact reproduction of published implementation.',method_audit='Case1 threshold .85 from section3.2; .4 and speed[.2,2] belong to Case2 and are not used for this baseline.'))
 table(OUT/'validation/bodart_source_parameter_baseline.csv',rows)

if __name__=='__main__':run(yaml.safe_load((ROOT/'configs/pilot_v02.yaml').read_text(encoding='utf8')))
