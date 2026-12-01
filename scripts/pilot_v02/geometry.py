"""Geometry audit independent of measured velocities; held-out IDs never fitted."""
from .common import *
import cv2,tifffile
from openpiv import pyprocess

def fit(points,heldout):
 pixel=np.asarray(points)[:,:2].astype(float);world=np.asarray(points)[:,2:].astype(float);heldout=np.asarray(heldout,dtype=bool)
 if (~heldout).sum()<4:raise ValueError('At least four training control points required')
 h,_=cv2.findHomography(pixel[~heldout],world[~heldout],method=0)
 if h is None:raise ValueError('Degenerate control geometry')
 pred=cv2.perspectiveTransform(world[None].astype('f8'),np.linalg.inv(h))[0];error=np.linalg.norm(pred-pixel,axis=1)
 return h,error,float(np.sqrt(np.mean(error[heldout]**2)))

def refine_red(image,seed,radius=48):
 x,y=map(int,seed);left=max(0,x-radius);top=max(0,y-radius);patch=image[top:y+radius+1,left:x+radius+1].astype(float)
 r=patch[...,0];g=patch[...,1];b=patch[...,2];score=r-(g+b)*.5
 # Select only the strongest red connected paint component near the original mark.
 binary=(score>max(np.percentile(score,98.5),22)).astype('uint8');n,labels,stats,centers=cv2.connectedComponentsWithStats(binary,8)
 candidates=[j for j in range(1,n) if 3<=stats[j,4]<=900]
 if not candidates:return np.asarray(seed),False
 selected=min(candidates,key=lambda j:np.linalg.norm(centers[j]-[x-left,y-top])-.12*np.sqrt(stats[j,4]));yy,xx=np.nonzero(labels==selected);weight=np.maximum(score[yy,xx],1)
 return np.array([np.average(xx,weights=weight)+left,np.average(yy,weights=weight)+top]),True

def run(cfg):
 folder=OUT/'calibration/washtreet';folder.mkdir(parents=True,exist_ok=True)
 prior=pd.read_csv(V01/'calibration/washtreet/candidate_survey_control_points.csv');photo=tifffile.imread(V01/'calibration/washtreet/3.3_Particles_80mmh_Cam2.tif');refined=[]
 for row in prior.itertuples():
  xy,found=refine_red(photo,[row.pixel_col,row.pixel_row]);refined.append(dict(point_id=row.point_id,pixel_col=xy[0],pixel_row=xy[1],world_X_m=row.world_X_m,world_Y_m=row.world_Y_m,heldout=row.heldout,red_refinement_found=found,identity_status='SOURCE_FIGURE_GRID_INFERENCE_NOT_MANUALLY_CERTIFIED'))
 df=pd.DataFrame(refined);h,err,rmse=fit(df[['pixel_col','pixel_row','world_X_m','world_Y_m']].values,df.heldout.values);df['heldout_reprojection_error_px']=err;table(folder/'refined_cam2_controls.csv',df)
 # A reviewable image, with IDs and held-out color, accompanies the editable CSV.
 preview=cv2.cvtColor(photo,cv2.COLOR_RGB2BGR)
 for row in df.itertuples():
  xy=(round(row.pixel_col),round(row.pixel_row));color=(0,80,255) if row.heldout else (0,255,0);cv2.circle(preview,xy,18,color,3);cv2.putText(preview,'RP'+str(row.point_id), (xy[0]+22,xy[1]-10),cv2.FONT_HERSHEY_SIMPLEX,1,color,2)
 cv2.imencode('.png',cv2.resize(preview,(1402,934)))[1].tofile(folder/'cam2_numbered_controls_for_review.png')
 dump(folder/'cam2_refinement_audit.json',dict(status='DIAGNOSTIC_TEST3_NOT_TEST4_CERTIFICATION',old_holdout_rmse_px=29.568578072996623,new_holdout_rmse_px=rmse,threshold_px=2,passes_numeric_threshold=rmse<=2,control_identities_independently_reviewed=False,homography=h,heldout_ids=df.loc[df.heldout,'point_id'].tolist(),caveat='Candidate red-paint center refinement uses frozen v0.1 heldout IDs and no velocity matching; correct identities, lens distortion and water-plane interpretation remain unverified. Test3 cannot certify Test4.'))
 xx=np.loadtxt(V01/'references/washtreet/5_VelocityResults/5.0_X(m).csv',delimiter=';').ravel();yy=np.loadtxt(V01/'references/washtreet/5_VelocityResults/5.0_Y(m).csv',delimiter=';').ravel();gx,gy=pyprocess.get_coordinates((5827,2101),64,32,center_on_field=True)
 dump(folder/'author_processed_grid_registration.json',dict(status='DIMENSION_AND_GRID_SPACING_VERIFIED_GLOBAL_AXIS_IDENTITY_PROVISIONAL',source_shape=[5827,2101],reference_original_shape=[64,181],reference_image_shape=[181,64],reference_transpose_required=True,scale_m_per_pixel=.001,scale_source='Naves2021 methods, author rectified frame archive, not fitted against velocity',x_max_residual_m=float(np.max(abs(xx-(gx[0]+1)*.001))),y_max_residual_m=float(np.max(abs(yy-(gy[:,0]+1)*.001))),mapping='X=(column+1)*0.001;Y=(row+1)*0.001',one_based_pixel_offset=True,orientation='TOPLEFT actual TIFF arrays; OpenCV orientation checked',axis_evidence='Source RP labeled composite shows X away from curb and Y along road to left. Background-subtracted TIFF does not independently expose all curb/GRP landmarks; mapping remains conditional.',raw_calibration_certified=False))
 raw=OUT/'sources/washtreet/raw';candidates=list(raw.glob('*.MP4'));calib=list(raw.glob('3.4*.tif'));report=dict(status='BLOCKED_RAW_CONTROL_IDENTITIES_AND_HOLDOUT',dynamic_source=[str(p.relative_to(ROOT)) for p in candidates],same_condition_calibration=[str(p.relative_to(ROOT)) for p in calib],requirement='Test4 Cam1 calibration and dynamic-video registration plus independent surveyed holdouts; no inheritance of Test3 homography',processed_route='Author pre-rectified 1mm/px, conditional source geometry with explicit limitations; no raw geometry pass')
 if candidates and calib:
  import av
  image=tifffile.imread(calib[0]);image=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY) if image.ndim==3 else image
  with av.open(str(candidates[0])) as video:frame=next(video.decode(video=0));a=frame.to_ndarray(format='gray');report['dynamic_first_frame_pts']=frame.pts;report['dynamic_time_base']=str(frame.time_base);report['dynamic_shape']=list(a.shape)
  cv2.imencode('.png',cv2.resize(a,(1152,648)))[1].tofile(folder/'test4_cam1_dynamic_first_frame.png')
  sift=cv2.SIFT_create(nfeatures=4000);k1,d1=sift.detectAndCompute(image,None);k2,d2=sift.detectAndCompute(a,None)
  if d1 is not None and d2 is not None:
   pairs=cv2.BFMatcher().knnMatch(d1,d2,k=2);good=[m for m,n in pairs if m.distance<.7*n.distance]
   if len(good)>=12:
    src=np.float32([k1[m.queryIdx].pt for m in good]);dst=np.float32([k2[m.trainIdx].pt for m in good]);hold=np.arange(len(good))%5==0;hom,inliers=cv2.findHomography(src[~hold],dst[~hold],cv2.RANSAC,3);pred=cv2.perspectiveTransform(src[hold,None,:],hom)[:,0];report.update(photo_to_video_homography=hom,feature_matches=len(good),independent_feature_holdout_median_px=float(np.median(np.linalg.norm(pred-dst[hold],axis=1))),note='Feature transfer is not survey-scale validation.')
 dump(folder/'test4_raw_geometry_audit.json',report)
 return report
