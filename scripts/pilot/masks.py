from .pipeline import *

def annotate_masks(cfg):
    registry=[]
    for case in cfg['bodart']['cases']:
        source=OUT/'masks'/(case+'_source.png');im=cv2.imdecode(np.fromfile(source,np.uint8),cv2.IMREAD_GRAYSCALE);h,w=im.shape
        k,_,_,_=camera(case);x0,x1,y0,y1=cfg['bodart']['world_roi']
        poly=project(np.array([[x0,y0,0],[x1,y0,0],[x1,y1,0],[x0,y1,0.]]),k,w,h).round().astype('i4')
        water=np.full((h,w),255,np.uint8);cv2.fillPoly(water,[poly],1)
        static=np.full_like(water,255)
        if case.startswith('01'):static[:round(h*.04)]=1
        for name,array in [('water_mask',water),('static_background_mask',static),('tracer_mask',np.full_like(water,255)),('occlusion_mask',np.full_like(water,255)),('reflection_mask',np.full_like(water,255))]:
            cv2.imencode('.png',array)[1].tofile(OUT/'masks'/(case+'_'+name+'.png'))
        ds=xr.open_zarr(case_folder(case,'openpiv')/'pairs.zarr')
        np.savez_compressed(OUT/'masks'/(case+'_native_support.npz'),velocity_valid_mask=ds.valid.values,reference_valid_mask=ds.reference_valid_mask.values)
        registry.append(dict(sequence=case,pixel_mask_shape=[h,w],native_vector_mask_shape=list(ds.valid.shape),label_values={'0':'reviewed absence','1':'candidate presence','255':'unknown_or_not_reviewed'},water_roi='source-supported interior rectangle, analyst visually inspected ideal case; pending independent review',background_roi='upper 4 percent source bank strip' if case.startswith('01') else 'unknown',tracer_mask_status='UNKNOWN, correlation texture is not tracer segmentation',reflection_occlusion_status='UNKNOWN; not assumed absent',perspective_plane_status='assumed_z0_not_certified' if case.startswith('02') else 'XY independent of height'))
    dump(OUT/'masks/mask_registry.json',registry)
    residuals=[]
    for case in ['01_particles','01_mesh']:
        prev=None;prev_idx=None
        for r,image in decode_frames(ARTICLE/(case+'.mp4')):
            i=r['decoded_index']
            if i>61:break
            bank=cv2.resize(image[:round(image.shape[0]*.04)],None,fx=.5,fy=.5)
            if i in [1,21,41,61] and prev is not None:
                x,y,u,v,q=motion(prev,bank,'farneback',32,16)
                residuals.append(dict(sequence=case,frame_start=prev_idx,frame_end=i,median_displacement_px=float(np.median(np.hypot(u,v))*2),p95_displacement_px=float(np.percentile(np.hypot(u,v),95)*2),roi='source top4percent static bank candidate',units='source pixels'))
            prev=bank;prev_idx=i
    save_table(Path('validation/static_background_residuals.csv'),residuals)
