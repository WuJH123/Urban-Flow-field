"""P02/P07: frozen identities, finite model paths, independent holdouts."""
from .common import *
import cv2,tifffile,shutil
from scipy.optimize import least_squares
from .science import assert_controls
def homography(p,w,hold):
    h,_=cv2.findHomography(p[~hold],w[~hold],0)
    pred=cv2.perspectiveTransform(w[None].astype('f8'),np.linalg.inv(h))[0]
    wp=cv2.perspectiveTransform(p[None].astype('f8'),h)[0]
    return h,pred,wp
def run_washtreet():
    folder=OUT/'calibration/washtreet';folder.mkdir(parents=True,exist_ok=True)
    for src,dst in [(ROOT/'pilot_v01/metadata/1_TestsDescription.pdf',folder/'original_TestsDescription.pdf'),(ROOT/'pilot_v01/calibration/washtreet/3.0_Reference_points.csv',folder/'original_survey_reference_points.csv')]:shutil.copy2(src,dst)
    rendered=folder/'original_author_RP_figure_page3.png'
    if not rendered.exists():
        import subprocess
        subprocess.run(['pdftoppm','-f','3','-singlefile','-r','170','-png',str(folder/'original_TestsDescription.pdf'),str(rendered.with_suffix(''))],check=True)
    d=pd.read_csv(OLD/'calibration/washtreet/test4_cam1_candidate_controls.csv');hold=d.heldout.values;p=d[['pixel_col','pixel_row']].values;w=d[['world_X_m','world_Y_m']].values;assert_controls(d.point_id,hold)
    h,pred,wp=homography(p,w,hold);err=np.linalg.norm(pred-p,axis=-1);we=np.linalg.norm(wp-w,axis=-1)
    photo=tifffile.imread(OLD/'sources/washtreet/raw/3.4_NoParticles_30mmh_Cam1.tif');image=cv2.cvtColor(photo,cv2.COLOR_RGB2BGR);r=[]
    for i,row in enumerate(d.itertuples()):
        x,y=map(round,[row.pixel_col,row.pixel_row]);color=(0,0,255) if row.heldout else (0,255,0);cv2.circle(image,(x,y),15,color,3);cv2.putText(image,'RP'+str(row.point_id),(x+15,y-12),cv2.FONT_HERSHEY_SIMPLEX,1,color,2)
        patch=photo[max(0,y-70):y+71,max(0,x-70):x+71];cv2.imencode('.png',cv2.cvtColor(patch,cv2.COLOR_RGB2BGR))[1].tofile(folder/f'RP{row.point_id:02}_crop.png')
        q=cv2.perspectiveTransform(np.array([[[row.pixel_col,row.pixel_row],[row.pixel_col+1,row.pixel_row],[row.pixel_col,row.pixel_row+1]]],float),h)[0];j=np.stack([q[1]-q[0],q[2]-q[0]],-1);sv=np.linalg.svd(j,compute_uv=False)
        r.append(dict(point_id=row.point_id,heldout=row.heldout,reprojection_error_px=err[i],world_error_m=we[i],gsd_min_m_px=sv.min(),gsd_max_m_px=sv.max(),jacobian_det=float(np.linalg.det(j)),identity='UNCONFIRMED_SOURCE_LAYOUT_HYPOTHESIS',center_detection_uncertainty_px=None,water_height_sensitivity='NOT_IDENTIFIABLE_NO_MEASURED_WATER_PLANE',flow_direction_uncertainty_deg=None))
    cv2.imencode('.png',image)[1].tofile(folder/'full_resolution_numbered_controls.png')
    table(OUT/'calibration/washtreet_control_identity_audit.csv',d.assign(identity_verified=False,annotation_task='Confirm RP identity against author numbered diagram, not velocity result'))
    table(OUT/'calibration/washtreet_geometry_uncertainty.csv',r)
    dump(folder/'projective_model.json',dict(homography=h,source_pixel=p,source_world=w,predicted_pixel=pred,heldout=hold,errors_px=err))
    # Same frozen independent controls, bounded radial sensitivity, never certified intrinsics.
    center=np.array([1920.,1080.]);s=1920.;initial,_=cv2.findHomography(w[~hold],(p[~hold]-center)/s,0);initial/=initial[2,2]
    def radial(par):
        hh=np.r_[par[:8],1].reshape(3,3);q=np.c_[w,np.ones(len(w))]@hh.T;q=q[:,:2]/q[:,2,None];rr=(q*q).sum(-1);return q*(1+par[8]*rr+par[9]*rr*rr)[:,None]*s+center
    fit=least_squares(lambda par:(radial(par)[~hold]-p[~hold]).ravel(),np.r_[initial.ravel()[:8],0.,0.],bounds=(np.r_[np.full(8,-np.inf),-.5,-.5],np.r_[np.full(8,np.inf),.5,.5]),max_nfev=2000)
    re=np.linalg.norm(radial(fit.x)-p,axis=-1);dump(folder/'radial_sensitivity.json',dict(parameters=fit.x,errors_px=re,heldout=hold,independent_intrinsics=False))
    table(OUT/'calibration/washtreet_independent_distance_metrics.csv',[dict(status='BLOCKED',independent_distance_m=None,reconstructed_distance_m=None,relative_error=None,threshold=.02,reason='No independently surveyed distance/identity/water-plane holdout; source control separations are not new independent distances')])
    source=ROOT/'pilot_v01/references/washtreet/5_VelocityResults';xx=np.loadtxt(source/'5.0_X(m).csv',delimiter=';').ravel();yy=np.loadtxt(source/'5.0_Y(m).csv',delimiter=';').ravel()
    from openpiv import pyprocess
    gx,gy=pyprocess.get_coordinates((5827,2101),64,32,center_on_field=True)
    scope=dict(W_A=dict(status='V1_AUTHOR_SCALE_INHERITED',scale_m_px=.001,shape=[5827,2101],reference_shape=[181,64],x_registration_max_error_m=float(np.max(abs(xx-(gx[0]+1)*.001))),y_registration_max_error_m=float(np.max(abs(yy-(gy[:,0]+1)*.001))),coordinate_mapping='X=(source_column+1)*.001;Y=(source_row+1)*.001; u column-positive, v row-positive',global_axis_identity='SOURCE_NATIVE_AXES; physical compass directions unverified',water_mask='UNKNOWN',mosaic_seams='unverified; ROI cannot certify all stitched boundaries',certified_raw_geometry=False),W_B=dict(status='FAIL',identity='UNCONFIRMED',water_plane='UNKNOWN',independent_distance='MISSING'),model_C='NOT_APPLICABLE_NO_INDEPENDENT_HEIGHTS',stopping_rule='No further model search; requires external identity/distance/water-plane evidence')
    dump(OUT/'calibration/washtreet_geometry_scope.json',scope)
    report=dict(status='PASS_LIMITED_W_A_FAIL_W_B',controls=len(d),training=int((~hold).sum()),heldout=int(hold.sum()),holdout_rmse_px=float(np.sqrt((err[hold]**2).mean())),holdout_p95_px=float(np.quantile(err[hold],.95)),holdout_max_px=float(err[hold].max()),world_holdout_rmse_m=float(np.sqrt((we[hold]**2).mean())),radial_holdout_rmse_px=float(np.sqrt((re[hold]**2).mean())),threshold_px=2,raw_certified=False,scope=scope)
    dump(OUT/'validation/washtreet_final_calibration_report.json',report);print('WASHTREET_GEOMETRY',report['holdout_rmse_px'],report['radial_holdout_rmse_px'],flush=True)
def run_liege_geometry():
    from scripts.pilot_v02.liege import camera_dlt,project_camera
    p=OLD/'sources/liege/LSPIV_VideoData_BU/LSPIV_VideoData_BU/P1/BU_P1_GRP.dat';a=np.loadtxt(p,skiprows=3);xyz=a[:,:3];pix=a[:,3:5];hold=np.arange(len(a))%5==0;camera=camera_dlt(xyz[~hold],pix[~hold]);pred=project_camera(xyz,camera);err=np.linalg.norm(pred-pix,axis=-1)
    folder=OUT/'calibration/liege';folder.mkdir(exist_ok=True,parents=True);shutil.copy2(p,folder/p.name)
    table(folder/'grp_reprojection.csv',pd.DataFrame(dict(X=xyz[:,0],Y=xyz[:,1],Z=xyz[:,2],pixel_x=pix[:,0],pixel_y=pix[:,1],holdout=hold,error_px=err)))
    rows=[]
    for z in np.unique(xyz[:,2]):rows.append(dict(z_m=z,training=int(((xyz[:,2]==z)&~hold).sum()),holdout=int(((xyz[:,2]==z)&hold).sum())))
    table(folder/'control_height_distribution.csv',rows)
    dump(folder/'camera.json',dict(camera=camera,holdout=hold,source_coordinates=xyz,pixel=pix,errors_px=err,condition_number_homogeneous_coordinates=float(np.linalg.cond(np.c_[xyz[~hold],np.ones((~hold).sum())])),rank_world=int(np.linalg.matrix_rank(xyz-xyz.mean(0))),water_z_m=.1,source='Fudaa report F5',independent_lens_calibration=False))
    # Source report and actual original result retained, not historical report summaries.
    base=p.parent/'P1_A1'
    from scripts.pilot_v02.xlsx_read import sheets
    source=sheets(base/'Test_BU_P1_A1_Rapport.xlsx');dump(OUT/'references/liege_source_processing_parameters.json',source)
    for q in base.glob('*.xlsx'):shutil.copy2(q,OUT/'references'/q.name)
    report=dict(status='PASS_LIMITED',holdout_rmse_px=float(np.sqrt((err[hold]**2).mean())),p95_px=float(np.quantile(err[hold],.95)),max_px=float(err[hold].max()),threshold_px=2,geometry_certified=False,source_pixel_origin='top-left verified by visible surveyed yellow targets, contrary to prose PDF',axis_mapping='paperX=FudaaY,paperY=FudaaX',water_z_m=.1,model_scale='laboratory model metres; no prototype rescaling',distance_validation='no new independent distance',lens='not independently calibrated',reference='B same-view visual mean, not instrument',stopping_rule='No velocity-tuned camera fit')
    target=OUT/'validation/liege_final_validation_report.json'
    previous=json.loads(target.read_text(encoding='utf8')) if target.exists() else {}
    dump(target,{**previous,**report});print('LIEGE_GEOMETRY',report['holdout_rmse_px'],flush=True)
def run():run_washtreet();run_liege_geometry()
if __name__=='__main__':run()
