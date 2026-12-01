"""Frozen photo-space RP identity hypotheses from the source numbered layout.

These are reviewable hypotheses, never selected by velocity errors.
"""
from .common import *
from .geometry import refine_red,fit
import tifffile,cv2

def run():
 folder=OUT/'calibration/washtreet';photo=tifffile.imread(OUT/'sources/washtreet/raw/3.4_NoParticles_30mmh_Cam1.tif')
 survey=pd.read_csv(V01/'calibration/washtreet/3.0_Reference_points.csv',sep=';');survey['id']=survey.Reference_point.str.replace('RP','').astype(int);survey=survey.set_index('id')
 groups=[(list(range(10,4,-1)),[(124,296),(335,295),(544,296),(743,296),(941,296),(1121,296)]),(list(range(21,15,-1)),[(169,467),(357,465),(542,464),(719,461),(893,461),(1054,458)]),(list(range(33,25,-1)),[(44,601),(206,601),(375,601),(542,600),(700,596),(857,594),(1000,587),(1153,584)]),(list(range(45,38,-1)),[(89,710),(240,710),(391,707),(540,706),(683,704),(821,699),(958,695)])]
 rows=[]
 for ids,seeds in groups:
  for point,seed in zip(ids,seeds):
   xy,found=refine_red(photo,np.array(seed)*[3.2,2.7],radius=45);rows.append(dict(point_id=point,pixel_col=xy[0],pixel_row=xy[1],world_X_m=survey.loc[point,'X(mm)']/1000,world_Y_m=survey.loc[point,'Y(mm)']/1000,heldout=len(rows)%5==0,red_component_found=found,identity_status='NUMBERED_LAYOUT_AND_DRAIN_ORIENTATION_HYPOTHESIS_PENDING_INDEPENDENT_REVIEW'))
 df=pd.DataFrame(rows);h,e,rmse=fit(df[['pixel_col','pixel_row','world_X_m','world_Y_m']].values,df.heldout.values);df['reprojection_error_px']=e;table(folder/'test4_cam1_candidate_controls.csv',df)
 preview=cv2.cvtColor(photo,cv2.COLOR_RGB2BGR)
 for row in df.itertuples():
  p=(round(row.pixel_col),round(row.pixel_row));c=(0,100,255) if row.heldout else (0,255,0);cv2.circle(preview,p,18,c,3);cv2.putText(preview,'RP'+str(row.point_id),(p[0]+20,p[1]-10),cv2.FONT_HERSHEY_SIMPLEX,1,c,2)
 cv2.imencode('.png',cv2.resize(preview,(1536,864)))[1].tofile(folder/'test4_cam1_numbered_controls_for_review.png')
 dump(folder/'test4_cam1_control_hypothesis.json',dict(status='PASS_NUMERIC_PENDING_IDENTITY_REVIEW' if rmse<=2 else 'FAIL_GEOMETRY_HOLDOUT',controls=len(df),training=int((~df.heldout).sum()),heldout=int(df.heldout.sum()),heldout_reprojection_rmse_px=rmse,threshold_px=2,homography_photo_to_world=h,heldout_ids=df.loc[df.heldout,'point_id'].tolist(),identity_evidence='Photo curb is at top while author numbered composite curb is at bottom; source RP order increases right to left; visible drain used as orientation anchor, no velocity fitting.',review_required=True,independent_distance_check_status='NOT_AVAILABLE_ADDITIONAL_SURVEY_HOLDOUT_REQUIRED',water_plane_status='SURVEY_SURFACE_TO_WATER_OFFSET_NOT_INDEPENDENTLY_MEASURED'))
 print('CAM1_HOLDOUT_RMSE_PX',rmse,flush=True)

if __name__=='__main__':run()
