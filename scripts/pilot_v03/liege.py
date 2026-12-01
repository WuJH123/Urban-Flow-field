"""P07 source Fudaa-parameter NCC on a single frozen BU/P1/A1 view."""
from .common import *
from .audit import error
from .science import window_mean
from scripts.pilot_v02.liege import project_camera
from scripts.pilot_v02.xlsx_read import sheets
import cv2,av,xarray as xr
def correlate(a,b,centers):
    result=np.full((len(centers),2),np.nan);quality=np.full(len(centers),np.nan)
    for j,(x,y) in enumerate(centers):
        x=int(x);y=int(y)
        # Official Fudaa interface: S1 down5,S2 up18,S3 left18,S4 right5.
        if x<28 or y<28 or x+15>a.shape[1] or y+15>a.shape[0]:continue
        template=a[y-10:y+10,x-10:x+10];search=b[y-28:y+15,x-28:x+15]
        if template.std()<1e-5 or search.std()<1e-5:continue
        cc=cv2.matchTemplate(search,template,cv2.TM_CCOEFF_NORMED);_,peak,_,loc=cv2.minMaxLoc(cc);cx,cy=loc
        if cx==0 or cy==0 or cx==cc.shape[1]-1 or cy==cc.shape[0]-1:continue
        delta=[]
        for vals in [cc[cy,cx-1:cx+2],cc[cy-1:cy+2,cx]]:
            v=np.log(np.maximum(vals,1e-6));den=2*v[0]-4*v[1]+2*v[2];delta.append((v[0]-v[2])/den if abs(den)>1e-8 else 0.)
        result[j]=[cx+delta[0]-18,cy+delta[1]-18];quality[j]=peak
    return result,quality
def run():
    folder=OUT/'velocity_fields/liege_BU_P1_A1/fudaa_source_ncc';folder.mkdir(parents=True,exist_ok=True)
    if (folder/'complete.json').exists():
        marker=json.loads((folder/'complete.json').read_text(encoding='utf8'))
        if marker.get('input_camera_sha256')!=sha(OUT/'calibration/liege/camera.json'):raise ValueError('Camera cache changed; isolate and regenerate Liège product')
        return
    base=OLD/'sources/liege/LSPIV_VideoData_BU/LSPIV_VideoData_BU/P1';camera=np.array(json.loads((OUT/'calibration/liege/camera.json').read_text())['camera']);report=sheets(base/'P1_A1/Test_BU_P1_A1.xlsx');records=[]
    for rows in report.values():
        for row in rows:
            d={''.join(c for c in k if c.isalpha()):v for k,v in row.items()}
            if all(isinstance(d.get(k),(int,float)) for k in ['B','C','E','F']):records.append([d['C'],d['B'],d['F'],d['E']])
    source=np.asarray(records);xy=source[:,:2];centers=np.rint(np.c_[(xy[:,1]-.52)/.001,(1.25-xy[:,0])/.001]).astype(int)
    grid=np.loadtxt(base/'P1_A1/grid.dat');assert np.allclose(.57+grid[:,0]*.001,xy[:,1]) and np.allclose(.05+grid[:,1]*.001,xy[:,0])
    import shutil
    shutil.copy2(base/'P1_A1/grid.dat',OUT/'references/liege_original_grid.dat')
    # Extra computational halo retains original source reference grid at borders.
    fx,fy=np.meshgrid(.52+np.arange(360)*.001,1.25-np.arange(1250)*.001);maps=project_camera(np.c_[fx.ravel(),fy.ravel(),np.full(fx.size,.1)],camera).reshape(1250,360,2).astype('f4');cache=OUT/'cache/liege_rectified_source_grid.npy';meta=cache.with_suffix('.json')
    if not meta.exists():
        mm=np.lib.format.open_memmap(cache,mode='w+',dtype='u1',shape=(1375,1250,360));times=[];sourceids=[];n=0
        with av.open(str(base/'BU_P1_P2490406.MOV')) as video:
            for i,f in enumerate(video.decode(video=0)):
                t=float(f.pts*f.time_base)
                if t<8:continue
                if t>=63:break
                a=f.to_ndarray(format='gray');mm[n]=cv2.remap(a,maps[...,0],maps[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT);times.append(t-8);sourceids.append(i);n+=1
        if n!=1375:raise ValueError('Source frame interval mismatch')
        mm.flush();del mm;dump(meta,dict(times=times,source_frame_ids=sourceids,source_sha256=sha(base/'BU_P1_P2490406.MOV'),camera_sha256=sha(OUT/'calibration/liege/camera.json')))
    times=np.array(json.loads(meta.read_text())['times']);mm=np.load(cache,mmap_mode='r');parts=OUT/'cache/liege_ncc';parts.mkdir(exist_ok=True)
    for begin in range(0,1374,50):
        dest=parts/f'{begin:04}.npz'
        if dest.exists():continue
        dis=[];qs=[]
        for i in range(begin,min(begin+50,1374)):
            d,q=correlate(mm[i],mm[i+1],centers);dis.append(d);qs.append(q)
        np.savez_compressed(dest,displacement=np.array(dis,dtype='f4'),correlation=np.array(qs,dtype='f4'));print('LIEGE_SOURCE_NCC',min(begin+50,1374),flush=True)
    parts=[dict(np.load(p)) for p in sorted(parts.glob('*.npz'))];disp=np.concatenate([p['displacement'] for p in parts]);q=np.concatenate([p['correlation'] for p in parts]);dt=np.diff(times);raw=np.stack([-disp[...,1],disp[...,0]],-1)*.001/dt[:,None,None];speed=np.linalg.norm(raw,axis=-1);valid=(q>=.6)&(q<=.98)&(speed<=.45)&(raw>=-.1).all(-1)&(raw<=.45).all(-1);velocity=np.where(valid[...,None],raw,np.nan)
    np.savez_compressed(folder/'pairs.npz',velocity=velocity.astype('f4'),raw_velocity=raw.astype('f4'),displacement=disp,correlation=q,motion_valid=valid,world_xy=xy,pixel_xy=project_camera(np.c_[xy[:,1],xy[:,0],np.full(len(xy),.1)],camera),source_reference_mean=source[:,2:],t_start=times[:-1],t_end=times[1:])
    rows=[]
    for length in cfg()['windows_s']:
        a=window_mean(times[:-1],times[1:],velocity,np.arange(0,times[-1]-1e-8,length),length,.8);np.savez_compressed(folder/f'window_{length:g}s.npz',**a,world_xy=xy,reference_mean=source[:,2:]);rows.append(dict(window_s=length,fields=len(a['t_start']),coverage=float(np.isfinite(a['velocity']).all(-1).mean()),actual_support_s=float(times[-1]),certification='V1_GEOMETRY_HOLDOUT_FAILED'))
        if length==60:
            comparison=error(a['velocity'][0],source[:,2:]);np.savez_compressed(OUT/'references/liege_v03_mean_comparison.npz',prediction=a['velocity'][0],reference=source[:,2:],valid=np.isfinite(a['velocity'][0]).all(-1),world_xy=xy);table(OUT/'validation/liege_mean_reference_comparison.csv',[dict(method='Fudaa_source_parameter_NCC_approximation',**comparison)])
    table(OUT/'validation/liege_time_windows.csv',rows)
    p=OUT/'validation/liege_final_validation_report.json';r=json.loads(p.read_text());r.update(actual_frames=1375,pairs=1374,actual_support_s=float(times[-1]),mean_comparison=comparison,method='SOURCE_INSPIRED_NCC_IA20_SAleft18_right5_top18_bottom5_corr06to098',source_differences='new 3D DLT raster not Fudaa engine; Gaussian peak fit and halo implementation explicit',search_direction_evidence='Official Fudaa manual image63: S1down,S2up,S3left,S4right; v1.1 correction preserves superseded results',full_reference_grid_points=len(xy),geometry_pass=False);dump(p,r);dump(folder/'complete.json',dict(status='COMPUTED_V1',mean=comparison,input_camera_sha256=sha(OUT/'calibration/liege/camera.json'),producer_sha256=sha(Path(__file__))))
if __name__=='__main__':run()
