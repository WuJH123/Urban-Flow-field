"""One actual BU/P1 street view, source Z=.1m, frozen 3-D GRP holdouts."""
from .common import *
from .xlsx_read import sheets
from .production import _run_stream
from .numerics import metrics
import cv2,av,xarray as xr
from scipy.interpolate import LinearNDInterpolator

def camera_dlt(xyz,pixel):
 xyz=np.asarray(xyz);pixel=np.asarray(pixel);center=xyz.mean(0);scale=np.std(xyz,axis=0);scale[scale<1e-10]=1.;x=(xyz-center)/scale;pcenter=pixel.mean(0);pscale=np.std(pixel,axis=0);u=(pixel-pcenter)/pscale;xh=np.c_[x,np.ones(len(x))];a=[]
 for q,(c,r) in zip(xh,u):a.append(np.r_[q,np.zeros(4),-c*q]);a.append(np.r_[np.zeros(4),q,-r*q])
 a=np.asarray(a)
 if np.linalg.matrix_rank(a)<11:raise ValueError('3-D GRP geometry is rank-deficient')
 _,_,v=np.linalg.svd(a);p=v[-1].reshape(3,4);t=np.eye(4);t[:3,:3]=np.diag(1/scale);t[:3,3]=-center/scale;s=np.array([[pscale[0],0,pcenter[0]],[0,pscale[1],pcenter[1]],[0,0,1.]]);p=s@p@t;return p/p[-1,-1]

def project_camera(xyz,p):
 q=np.c_[np.asarray(xyz),np.ones(len(xyz))]@p.T;return q[:,:2]/q[:,2,None]

def run(cfg,resume=True):
 base=OUT/'sources/liege/LSPIV_VideoData_BU/LSPIV_VideoData_BU/P1';folder=OUT/'references/liege';folder.mkdir(parents=True,exist_ok=True);video=base/'BU_P1_P2490406.MOV';grp=base/'BU_P1_GRP.dat';reportfile=OUT/'validation/cross_facility_validation_report.json'
 if not video.exists() or not grp.exists():dump(reportfile,dict(status='BLOCKED_RAW_ARCHIVE_NOT_AVAILABLE',actual_small_archives_downloaded=True,raw_source='LSPIV_VideoData_BU.rar'));return
 key=signature(cfg,[video,grp,Path(__file__)]);marker=OUT/'metadata/liege_BU_P1_A1.json'
 if resume and marker.exists() and json.loads(marker.read_text(encoding='utf8')).get('signature')==key:return
 points=np.loadtxt(grp,skiprows=3);xyz=points[:,:3]
 # The PDF's bottom-origin statement conflicts with actual BU/P1 pixel values.
 # Resolve using visible surveyed yellow targets, before comparing any velocity.
 from scipy.spatial import cKDTree
 with av.open(str(video)) as v:source_image=next(v.decode(video=0)).to_ndarray(format='bgr24')
 hsv=cv2.cvtColor(source_image,cv2.COLOR_BGR2HSV);yellow=(hsv[...,0]>=20)&(hsv[...,0]<=40)&(hsv[...,1]>150)&(hsv[...,2]>180);rr,cc=np.nonzero(yellow);tree=cKDTree(np.c_[cc,rr]);top_pixels=points[:,3:5];bottom_pixels=np.c_[points[:,3],1079-points[:,4]];top_distance=tree.query(top_pixels)[0];bottom_distance=tree.query(bottom_pixels)[0]
 dump(OUT/'calibration/liege_pixel_origin_evidence.json',dict(source_document_claim='bottom-left origin',actual_selected_convention='top-left i=column,j=row',selection_basis='visual target overlay and frozen yellow-marker proximity, NOT velocity error',yellow_rule='HSV H[20,40],S>150,V>180',top_median_nearest_marker_px=float(np.median(top_distance)),bottom_median_nearest_marker_px=float(np.median(bottom_distance)),top_within_8px=int((top_distance<8).sum()),bottom_within_8px=int((bottom_distance<8).sum()),velocity_not_used_for_selection=True,source_video_sha256=sha(video)))
 if np.median(top_distance)>=np.median(bottom_distance):raise ValueError('Image-target evidence does not support the frozen top-left convention')
 pixel=top_pixels;heldout=np.arange(len(points))%5==0;p=camera_dlt(xyz[~heldout],pixel[~heldout]);prediction=project_camera(xyz,p);err=np.linalg.norm(prediction-pixel,axis=-1);rmse=float(np.sqrt(np.mean(err[heldout]**2)));df=pd.DataFrame(dict(X_fudaa=xyz[:,0],Y_fudaa=xyz[:,1],Z=xyz[:,2],pixel_column=pixel[:,0],pixel_row=pixel[:,1],heldout=heldout,reprojection_error_px=err));table(OUT/'calibration/liege_BU_P1_GRP.csv',df)
 dump(OUT/'calibration/liege_camera_projection.json',dict(projection_matrix=p,pixel_origin='top_left_verified_by_visible_GRP',heldout_rmse_px=rmse,training_indices=np.flatnonzero(~heldout),heldout_indices=np.flatnonzero(heldout)))
 source_report=base/'P1_A1/Test_BU_P1_A1_Rapport.xlsx';values=sheets(source_report);dump(folder/'source_processing_parameters.json',values);source_result=base/'P1_A1/Test_BU_P1_A1.xlsx';source=sheets(source_result);records=next(iter(source.values()));data=[]
 for row in records[1:]:
  bycol={''.join(c for c in k if c.isalpha()):v for k,v in row.items()}
  if all(isinstance(bycol.get(c),(int,float)) for c in ['B','C','E','F']):data.append([bycol['C'],bycol['B'],bycol['F'],bycol['E']])
 native_ref=np.asarray(data);table(folder/'author_P1_A1_mean.csv',pd.DataFrame(native_ref,columns=['paper_X_m','paper_Y_m','paper_u_m_s','paper_v_m_s']))
 # Water surface altitude comes from source report F5; no fitting against velocities.
 first_sheet=next(iter(values.values()));cells={k:v for row in first_sheet for k,v in row.items()};water_z=float(str(cells['F5']).split()[0]);assert abs(water_z-.1)<1e-8
 gx=.57+np.arange(240)*.001;gy=1.2-np.arange(1120)*.001;fx,fy=np.meshgrid(gx,gy);maps=project_camera(np.c_[fx.ravel(),fy.ravel(),np.full(fx.size,water_z)],p).reshape(1120,240,2).astype('f4');timeline=[]
 def frames():
  n=0
  with av.open(str(video)) as v:
   for source_index,f in enumerate(v.decode(video=0)):
    t=float(f.pts*f.time_base)
    if t<8:continue
    if t>=63:break
    a=f.to_ndarray(format='gray');timeline.append(dict(source_frame=source_index,pts=f.pts,time_base=str(f.time_base),source_time_s=t,local_time_s=t-8,decoded_image_sha256=hashlib.sha256(a.tobytes()).hexdigest()));image=cv2.remap(a,maps[...,0],maps[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0);yield n,t-8,image;n+=1
 def world_fn(pixels,flow):
  if flow is None:return np.stack([1.2-pixels[...,1]*.001,.57+pixels[...,0]*.001],-1)
  return np.stack([-flow[...,1]*.001,flow[...,0]*.001],-1)
 def source_pixels(world):return project_camera(np.c_[world[...,1].ravel(),world[...,0].ravel(),np.full(world.shape[0]*world.shape[1],water_z)],p).reshape(world.shape)
 world_fn.source_pixels=source_pixels
 _run_stream(cfg,'liege_BU_P1_A1',frames(),40,world_fn,roi_fn=lambda a:(a[...,1]>=.6)&(a[...,1]<=.8),attrs=dict(source_doi='10.5281/zenodo.5254164',source=video.relative_to(ROOT).as_posix(),source_sha256=sha(video),geometry_status='SOURCE_3D_GRP_DLT_WITH_FROZEN_HOLDOUT',geometry_holdout_rmse_px=rmse,water_elevation_m=water_z,water_elevation_source='source Fudaa report F5, not velocity fit',source_video_start_s=8,source_video_end_s=63,scale_m_per_pixel=.001,coordinate_mapping='paper_X=Fudaa_Y;paper_Y=Fudaa_X;actual_source_i_column_j_top_row_document_conflict_verified_on_markers',native_window_px=40,overlap_px=0,method_difference='single-pass40,nooverlap; source IA20 asymmetric search and corr[.6,.98]',domain_mask='source street walls at Fudaa X=.6,.8; one P1_A1 subsection, no full-district connectivity claim'),evidence='B_AUTHOR_MEAN_ONLY',pairing='S2')
 table(folder/'decode_timeline.parquet',timeline);results=[]
 for method in ['openpiv','farneback']:
  ds=xr.open_zarr(OUT/'velocity_fields/liege_BU_P1_A1'/method/'window_60s.zarr').load();world=np.stack([ds.world_x.values,ds.world_y.values],-1);reference=LinearNDInterpolator(native_ref[:,:2],native_ref[:,2:])(world);estimate=ds.velocity.values[0];m=metrics(estimate,reference);m.update(method=method,reference_class='B_AUTHOR_VISUAL_MEAN',pairing='S2',source_applied_s=55,new_pair_support_s=float(ds.t_end.values[-1]),geometry_holdout_rmse_px=rmse);results.append(m);np.savez_compressed(folder/(method+'_mean_comparison.npz'),prediction=estimate,reference=reference,valid=np.isfinite(estimate).all(-1)&np.isfinite(reference).all(-1),world_xy=world)
 table(OUT/'validation/liege_mean_comparison.csv',results);status=dict(status='COMPUTED_CONDITIONAL_SINGLE_SUBVIEW',facility='University of Liege',configuration='BU',view='P1',subsection='A1',raw_archive='LSPIV_VideoData_BU.rar; source MD5 verified',source_frames=len(timeline),source_interval_s=[8,63],water_z_m=water_z,water_z_source='author processing report F5',grp_total=len(points),grp_training=int((~heldout).sum()),grp_heldout=int(heldout.sum()),grp_heldout_rmse_px=rmse,geometry_passes_internal_2px_gate=rmse<=2,mean_comparison=results,source_axes_swap_explicit=True,topology='single source wall-bounded street subsection; no cross-wall interpolation, full district topology not verified',synchronous_mosaic=False,independent_instrument_surface_reference=False,limitations=['same published visual mean is not independent instrument truth','source and new PIV settings and support differ','single view, not cross-city learning generalization','DLT lens distortion not independently calibrated'])
 dump(reportfile,status);dump(marker,dict(signature=key,status=status['status']))

if __name__=='__main__':run(yaml.safe_load((ROOT/'configs/pilot_v02.yaml').read_text(encoding='utf8')))
