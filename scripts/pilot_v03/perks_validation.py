"""P05: fixed support operators from actual independent source workbooks."""
from .common import *
from .piv import pair
from .science import polygon_mask,sensor_operator
from scripts.pilot_v02.xlsx_read import sheets
import cv2,tifffile
def audit_video_times():
    import av
    rows=[]
    for name in ['Tiber','Bradano','Noce']:
        files=list((OUT/'sources/perks/extracted'/('River'+name)).rglob('*.avi'))
        if not files:continue
        p=next((p for p in files if 'Non-stabilised' not in p.parts),files[0])
        with av.open(str(p)) as video:
            stream=video.streams.video[0];frames=[]
            for i,f in enumerate(video.decode(video=0)):
                frames.append(dict(pts=f.pts,time_base=str(f.time_base),time_s=float(f.pts*f.time_base)))
                if i==1:break
            rows.append(dict(case=name,video=p.relative_to(OUT).as_posix(),average_rate=str(stream.average_rate),stream_frames=stream.frames,time_base=str(stream.time_base),container_duration_s=video.duration/1e6,first_decoded_frames=frames,time_basis='source frame README FPS confirmed by video container; hardware absolute clock unknown'))
    dump(OUT/'metadata/perks_video_time_audit.json',rows)
def averaging_sensitivity():
    records=[]
    for name in ['Tiber','Bradano','Noce']:
        z=np.load(OUT/f'references/perks_{name}_visual.npz');op=np.load(OUT/f'references/perks_{name}_operator.npz');masks=[op['mask']] if name=='Tiber' else op['masks']
        for j,mask in enumerate(masks):
            speed=np.linalg.norm(z['velocity'][:,mask],axis=-1);finite=np.isfinite(speed);nn=finite.sum(0);nt=finite.sum(1);node=np.divide(np.where(finite,speed,0).sum(0),nn,out=np.full(speed.shape[1],np.nan),where=nn>0);times=np.divide(np.where(finite,speed,0).sum(1),nt,out=np.full(speed.shape[0],np.nan),where=nt>0)
            for operator,value in [('frozen_valid_time_node_pool',float(speed[finite].mean()) if finite.any() else None),('equal_node_then_time_sensitivity',float(np.nanmean(node)) if np.isfinite(node).any() else None),('equal_time_then_node_sensitivity',float(np.nanmean(times)) if np.isfinite(times).any() else None)]:records.append(dict(case=name,reference_index=j+1,operator=operator,visual_m_s=value,reference_m_s=float(op['reference'][j]),coverage=float(finite.mean()),entire_footprint_unbiased=False,certification_scope='Q_SOURCE_NOMINAL_TIME_DIAGNOSTIC' if name=='Tiber' else 'V1_CONDITIONAL_VISUAL_POINT_COMPARISON',selection='primary pool frozen; all alternatives disclosed, no reference-error selection'))
    table(OUT/'validation/perks_operator_averaging_sensitivity.csv',records)
def read_image(p):
    if p.suffix.lower() in ['.tif','.tiff']:a=tifffile.imread(p)
    else:a=cv2.imdecode(np.fromfile(p,dtype='u1'),cv2.IMREAD_GRAYSCALE)
    if a.ndim==3:a=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
    return a
def run():
    audit_video_times()
    base=OUT/'sources/perks/extracted';registry=[];pairings=[];all_results=[];operators={}
    for name,fps,scale in [('Tiber',6.95,.016),('Bradano',24,.009),('Noce',12,.009)]:
        source=base/('River'+name);root=source/'Stabilised' if name=='Bradano' else source;files=sorted((root/'Frames').glob('*'));files=[p for p in files if p.suffix.lower() in ['.tif','.jpg','.png']]
        if not files:
            table(OUT/f'validation/perks_{name.lower()}_validation.csv',[dict(case=name,status='BLOCKED_NO_IMAGES')]);continue
        xlsx=next((source/'Reference').glob('*.xlsx'));ss=sheets(xlsx);dump(OUT/'references'/('perks_'+name+'_source_cells.json'),ss);cells={k:v for rows in ss.values() for row in rows for k,v in row.items()}
        if name=='Tiber':
            polygon=np.array([[cells['J'+str(i)],cells['K'+str(i)]] for i in range(16,20)]);points=None;reference=np.array([float(cells['B10'])]);left,top=471,15;width,height=288,304
            operators[name]=dict(quantity='surface_speed',spatial_operator='equal-area valid native grid-node mean of speed in source polygon',polygon_px=polygon,radar_mean_m_s=reference[0],direction='source reports speed magnitude; radar orientation correction not independently documented',instrument_error_m_s=None,time_pairing='at time of acquisition; integrated reference interval not explicitly timestamped',pairing_level='S3_STEADY_ACQUISITION_MEAN',approximate_footprint=True)
        else:
            records=[]
            for rows in ss.values():
                for row in rows:
                    bycol={''.join(c for c in k if c.isalpha()):v for k,v in row.items()}
                    if isinstance(bycol.get('A'),str) and bycol['A'].startswith('Vert'):records.append([bycol['B'],bycol['C'],bycol['D']])
            points=np.asarray(records)[:,:2];reference=np.asarray(records)[:,2];polygon=None;left=max(0,int(points[:,0].min())-96);top=max(0,int(points[:,1].min())-96);width=int(points[:,0].max()-left)+96;height=192
            operators[name]=dict(quantity='surface_speed',point_pixels=points,reference_m_s=reference,primary_radius_px=32,sensitivity_radius_px=[16,32,64],support='instrument footprint unspecified; pre-frozen fixed disks, never best-neighbor search',time_pairing='same experiment mean; no hardware timestamped synchronization',instrument_error_m_s=None,pairing_level='S3_STEADY_ACQUISITION_MEAN',external_unseen=name=='Noce')
        target=OUT/'references'/('perks_'+name+'_visual.npz');rdir=OUT/'cache'/('perks_'+name);rdir.mkdir(exist_ok=True)
        if not target.exists():
            previous=read_image(files[0])[top:top+height,left:left+width];flows=[];valids=[];qualities=[];oobs=[]
            for i,p in enumerate(files[1:]):
                cache=rdir/f'{i:04}.npz'
                current=read_image(p)[top:top+height,left:left+width]
                if cache.exists():r=dict(np.load(cache));f=r['flow'];v=r['valid'];q=r['snr'];outside=r['outside'];x=r['x'];y=r['y']
                else:
                    r=pair(previous,current,64);f=r['flow'];v=r['valid'];q=r['snr'];outside=r['flags']['backward_query_outside'];x=r['x']+left;y=r['y']+top;np.savez_compressed(cache,flow=f,valid=v,snr=q,outside=outside,x=x,y=y)
                previous=current;flows.append(f*scale*fps);valids.append(v);qualities.append(q);oobs.append(outside)
                if i%100==0:print('PERKS_MEASURE',name,i,'/',len(files)-1,flush=True)
            np.savez_compressed(target,velocity=np.where(np.asarray(valids)[...,None],flows,np.nan).astype('f4'),raw_velocity=np.asarray(flows,dtype='f4'),motion_valid=valids,snr=qualities,backward_query_outside=oobs,pixel_xy=np.stack([x,y],-1),t_start=np.arange(len(files)-1)/fps,t_end=np.arange(1,len(files))/fps,scale_m_px=scale,fps=fps,source_reference=reference,source_points=points if points is not None else np.empty((0,2)),source_polygon=polygon if polygon is not None else np.empty((0,2)))
        z=np.load(target);v=z['velocity'];xy=z['pixel_xy'];results=[];primary=[]
        if name=='Tiber':
            mask=polygon_mask(xy,polygon);speed=sensor_operator(v,mask);cov=float(np.isfinite(v[:,mask]).all(-1).mean());results.append(dict(case=name,reference_id='SVR_mean',reference_m_s=reference[0],visual_m_s=speed,absolute_error_m_s=abs(speed-reference[0]),relative_error_percent=abs(speed-reference[0])/reference[0]*100,coverage=cov,support_nodes=int(mask.sum()),radius_px=None,primary=True,reference_type='A_RADAR_SURFACE_REGIONAL_MEAN',status='COMPUTED_LIMITED_INTEGRATED_MEAN',instrument_precision_known=False));primary=results
            np.savez_compressed(OUT/'references/perks_Tiber_operator.npz',mask=mask,reference=reference,source_polygon=polygon)
        else:
            masks=[]
            for j,(point,rv) in enumerate(zip(points,reference)):
                for radius in [16,32,64]:
                    mask=np.linalg.norm(xy-point,axis=-1)<=radius;speed=sensor_operator(v,mask);coverage=float(np.isfinite(v[:,mask]).all(-1).mean()) if mask.any() else 0
                    record=dict(case=name,reference_id=f'Vert{j+1}',pixel_x=point[0],pixel_y=point[1],reference_m_s=rv,visual_m_s=speed,absolute_error_m_s=abs(speed-rv) if np.isfinite(speed) else None,relative_error_percent=abs(speed-rv)/rv*100 if np.isfinite(speed) else None,coverage=coverage,support_nodes=int(mask.sum()),radius_px=radius,primary=radius==32,reference_type='A_CURRENT_METER_SOURCE_SURFACE_POINT',status='COMPUTED_LIMITED_POINT_SUPPORT' if np.isfinite(speed) else 'REJECTED_NO_VISUAL_SUPPORT',instrument_precision_known=False);results.append(record)
                    if radius==32:primary.append(record);masks.append(mask)
            np.savez_compressed(OUT/f'references/perks_{name}_operator.npz',masks=masks,reference=reference,points=points,primary_radius_px=32)
        table(OUT/f'validation/perks_{name.lower()}_validation.csv',results);all_results.extend(primary)
        cv2.imencode('.png',read_image(files[0]))[1].tofile(OUT/'references'/f'perks_{name}_first_frame.png')
        registry.append(dict(case=name,source_version=2,doi='10.4121/uuid:014d56f7-06dd-49ad-a48c-2282ab10428e',license='CC0',frames=len(files),fps=fps,scale_m_px=scale,support_s=(len(files)-1)/fps,source_readme_sha256=sha(source/'Readme.txt'),source_reference_sha256=sha(xlsx),camera_status='source stabilized/orthogonal inherited; no independent camera survey',reference_quantity='source describes surface velocity; raw instrument geometry/accuracy/time series unavailable'))
        for row in primary:pairings.append(dict(case=name,reference_id=row['reference_id'],reference_type=row['reference_type'],pairing_level='S3',visual_product=target.relative_to(OUT).as_posix(),source_xlsx=xlsx.relative_to(OUT).as_posix(),synchronous_instantaneous=False,spatial_scope='source polygon' if name=='Tiber' else 'source point + frozen32px disk'))
        print('PERKS_RESULT',name,primary,flush=True)
    table(OUT/'sources/perks_source_registry.csv',registry);table(OUT/'references/perks_reference_pairing.parquet',pairings);dump(OUT/'references/perks_sensor_observation_operator.json',operators)
    averaging_sensitivity()
    comparable=[r for r in all_results if r.get('visual_m_s') is not None and np.isfinite(r.get('visual_m_s',np.nan))]
    dump(OUT/'validation/independent_real_reference_report.json',dict(status='PASS_LIMITED_COMPUTATION; BLOCKED_PSAT_ACCURACY',independent_acquisitions=len(set(r['case'] for r in comparable)),actual_comparisons=comparable,scope='natural river regional/point surface-speed diagnostic comparisons; no demonstrated hardware synchrony or city truth',accuracy_gate='BLOCKED_PRE_FROZEN_FULL_REFERENCE_ERROR_BUDGET_UNRESOLVED',tiber_primary_conflict='Detert2021 DOI10.1029/2020WR027833 sections4.1-4.3 identifies scaling, variable acquisition intervals and radar footprint limitations; original Perks polygon retained as supplied, not independently certified',new_velocity_scale_fitted_to_sensor=False,source_algorithm_parameters_frozen_before_reference_errors=True,raw_instrument_direction_and_support_limitations=True,certification='V1 visual fields; A source references but no accepted V3 product',leitao_usgs='Stopped: no new scale, clock or footprint evidence'))
if __name__=='__main__':run()
