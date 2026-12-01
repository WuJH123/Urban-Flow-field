"""P03/P04: bounded development, halo-aware actual two-pass production."""
from .common import *
from .piv import pair
from .science import window_mean
import tifffile,cv2,xarray as xr,concurrent.futures,warnings
HALO=48
def prepare():
    c=cfg();inventory=pd.read_parquet(OLD/'sources/washtreet/frame_inventory.parquet');paths={}
    for test in c['washtreet']['tests']:
        dest=OUT/'cache'/f'washtreet_test{test}_roi_frames.npy';meta=dest.with_suffix('.json');files=inventory[inventory.test==test].sort_values('member');assert len(files)==1500
        if meta.exists():
            prior=json.loads(meta.read_text());
            if prior['source_inventory_sha256']!=sha(OLD/'sources/washtreet/frame_inventory.parquet') or prior['source_roi']!=c['washtreet']['rois'] or prior['halo']!=HALO:raise ValueError('Decoded ROI cache provenance changed; explicit regeneration required')
        if not meta.exists():
            # Decode each source TIFF exactly once for all three halo regions.
            shape=(1500,3,512+2*HALO,768+2*HALO);mm=np.lib.format.open_memmap(dest,mode='w+',dtype='u1',shape=shape)
            for i,row in enumerate(files.itertuples()):
                a=tifffile.imread(ROOT/row.path)
                if a.ndim==3:a=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
                for j,roi in enumerate(c['washtreet']['rois'].values()):
                    l,t,w,h=roi;mm[i,j]=a[t-HALO:t+h+HALO,l-HALO:l+w+HALO]
                if i%250==0:print('DECODE_WASH',test,i,flush=True)
            mm.flush();del mm;dump(meta,dict(shape=shape,source_inventory_sha256=sha(OLD/'sources/washtreet/frame_inventory.parquet'),source_roi=c['washtreet']['rois'],halo=HALO,all_source_frames=True))
        paths[test]=dest
    return paths
def develop():
    paths=prepare();c=cfg();dest=OUT/'metadata/frozen_velocity_config.yaml'
    if dest.exists():
        frozen=yaml.safe_load(dest.read_text(encoding='utf8'))
        if frozen['algorithm_sha256']!=sha(Path(__file__).with_name('piv.py')):raise ValueError('Frozen algorithm changed; protocol amendment required')
        return frozen
    rows=[];chosen={}
    for test,p in paths.items():
        mm=np.load(p,mmap_mode='r')
        for ia,stride in c['washtreet']['candidates']:
            for region in [0,1]:
                fractions=[];oob=[]
                for idx in c['washtreet']['development_sample_pair_indices']:
                    r=pair(mm[idx,region],mm[idx+stride,region],ia);core=(r['x']>=HALO)&(r['x']<HALO+768)&(r['y']>=HALO)&(r['y']<HALO+512);fractions.append(float(r['valid'][core].mean()));oob.append(float(r['flags']['backward_query_outside'][core].mean()))
                rows.append(dict(test=test,roi=list(c['washtreet']['rois'])[region],initial_ia=ia,final_ia=ia//2,stride=stride,overlap_fraction=.5,development_coverage=float(np.mean(fractions)),boundary_rejection=float(np.mean(oob)),reference_error_used=False))
            print('DEV_PIV',test,ia,stride,rows[-2]['development_coverage'],rows[-1]['development_coverage'],flush=True)
        scores=pd.DataFrame(rows);scores=scores[scores.test==test].groupby(['initial_ia','stride']).development_coverage.mean().reset_index();best=scores.sort_values(['development_coverage','initial_ia','stride'],ascending=[False,True,True]).iloc[0]
        chosen[test]=dict(initial_ia=int(best.initial_ia),stride=int(best.stride),development_coverage=float(best.development_coverage),selection='maximum quality-accepted development coverage; no velocity reference used')
    frozen=dict(version=1,chosen=chosen,development_end_s=10,source_reproduction='SOURCE_INSPIRED_REPRODUCTION',source_preprocessing='Author preprocessed TIFFs inherited; cannot claim re-execution of raw SLB/binarization',overlap=.5,window_deformation='coarse FFT predictor -> symmetric image deformation -> fine residual FFT',postfilter='4sigma; normalized median epsilon=.15 threshold3; SNR1.05; FB1.5px; no final-vector filling',halo_px=HALO,code_sha256=sha(Path(__file__)),algorithm_sha256=sha(Path(__file__).with_name('piv.py')),protocol_sha256=sha(OUT/'metadata/acceptance_protocol_v03.yaml'))
    table(OUT/'validation/piv_development_configurations.csv',rows);dest.write_text(yaml.safe_dump(frozen,allow_unicode=True,sort_keys=False),encoding='utf8');return frozen
def save_sequence(test,region,paths,final):
    c=cfg();name=f'washtreet_test{test}_{region}';folder=OUT/'velocity_fields'/name/'deformation_piv';folder.mkdir(exist_ok=True,parents=True)
    if (folder/'complete.json').exists():return
    selected=final['chosen'][test];ia=selected['initial_ia'];stride=selected['stride'];reg=list(c['washtreet']['rois']).index(region);l,t,w,h=c['washtreet']['rois'][region];mm=np.load(paths[test],mmap_mode='r');shards=OUT/'cache'/name;shards.mkdir(exist_ok=True);n=1500-stride
    for begin in range(0,n,50):
        dest=shards/f'{begin:04}.npz'
        if dest.exists():continue
        records=[];flags={};snr=[];fb=[];nmt=[];valid=[]
        for i in range(begin,min(n,begin+50)):
            r=pair(mm[i,reg],mm[i+stride,reg],ia);ix=(r['x'][0]>=HALO)&(r['x'][0]<HALO+w);iy=(r['y'][:,0]>=HALO)&(r['y'][:,0]<HALO+h);cut=np.ix_(iy,ix);records.append(r['flow'][cut]);snr.append(r['snr'][cut]);fb.append(r['forward_backward_px'][cut]);nmt.append(r['normalized_median'][cut]);valid.append(r['valid'][cut])
            for k,v in r['flags'].items():flags.setdefault(k,[]).append(v[cut])
        x=r['x'][cut]-HALO+l;y=r['y'][cut]-HALO+t;starts=np.arange(begin,min(n,begin+50))/25;ends=starts+stride/25
        np.savez_compressed(dest,flow=np.asarray(records,dtype='f4'),snr=np.asarray(snr,dtype='f4'),fb=np.asarray(fb,dtype='f4'),nmt=np.asarray(nmt,dtype='f4'),valid=valid,pixel_x=x,pixel_y=y,t_start=starts,t_end=ends,**{k:np.asarray(v) for k,v in flags.items()})
        print('MULTIPASS_WASH',name,min(n,begin+50),'/',n,flush=True)
    parts=[dict(np.load(p)) for p in sorted(shards.glob('*.npz'))];keys=[k for k in parts[0] if k not in ['pixel_x','pixel_y']];data={k:np.concatenate([z[k] for z in parts],axis=0) for k in keys};x=parts[0]['pixel_x'];y=parts[0]['pixel_y'];del parts
    raw=data['flow']*.001/(stride/25);velocity=np.where(data['valid'][...,None],raw,np.nan);starts=data['t_start'];ends=data['t_end'];shape=velocity.shape[:-1];dims=('time','row','col');vdims=dims+('component',)
    ds=xr.Dataset(coords=dict(time=(starts+ends)/2,row=np.arange(shape[1]),col=np.arange(shape[2]),component=['u','v']))
    for k,v in dict(velocity=velocity,raw_velocity=raw,displacement=data['flow']).items():ds[k]=(vdims,v.astype('f4'))
    for k in ['snr','fb','nmt','valid',*r['flags']]:ds[k]=(dims,data[k])
    for k,v in dict(in_analysis_domain=np.ones(shape[1:],bool),projection_finite=np.ones(shape[1:],bool),water_mask_verified=np.full(shape[1:],-1,'i1'),geometry_certified=np.zeros(shape[1:],bool)).items():ds[k]=(('row','col'),v)
    ds['motion_valid']=ds.valid;ds['metric_velocity_eligible']=(dims,np.zeros(shape,bool));ds['observation_valid']=(dims,np.full(shape,-1,'i1'));ds['reference_comparable']=(dims,np.full(shape,-1,'i1'));ds['temporal_support_valid']=(dims,np.ones(shape,bool));ds['interpolation_mask']=(dims,np.zeros(shape,bool))
    for k,v in dict(pixel_x=x,pixel_y=y,world_x=(x+1)*.001,world_y=(y+1)*.001).items():ds[k]=(('row','col'),v)
    ds['t_start']=('time',starts);ds['t_end']=('time',ends);ds.attrs=dict(source_id='WASHTREET',source_version='Zenodo3239401',source_doi='10.5281/zenodo.3239401',license='source archive license retained in metadata',facility_id='WASHTREET',experiment_id=f'Test{test}',acquisition_id=f'Test{test}',physical_group_id=f'Test{test}',video_id=f'Test{test}_author_rectified_mosaic',camera_id='author_processed_mosaic',coordinate_system_id='author_X_column_Y_row_onebased',time_basis='source25Hz_relative_frame_time',geometry_certification='W-A_INHERITED_CONDITIONAL; W-B_FAILED',certification_level='V1',observation_type='new_visual_estimate_D',reference_type='B_author_steady_mean_only',pairing_level='S3',uncertainty_status='quality_proxies_not_CI',method='SOURCE_INSPIRED_TWO_PASS_DEFORMATION',initial_ia_px=ia,final_ia_px=ia//2,overlap_fraction=.5,stride=stride,scale_m_px=.001,actual_support_s=float(ends[-1]-starts[0]),not_exact_PIVlab=True,manual_trajectory_validation='BLOCKED',input_inventory_sha256=sha(OLD/'sources/washtreet/frame_inventory.parquet'),parameter_sha256=sha(OUT/'metadata/frozen_velocity_config.yaml'))
    ds.to_zarr(folder/'pairs.zarr',mode='w',zarr_format=2)
    for length in c['windows_s']:
        a=window_mean(starts,ends,velocity,np.arange(0,ends[-1]-1e-8,length),length,.8);ad=xr.Dataset(coords=dict(time=(a['t_start']+a['t_end'])/2,row=ds.row,col=ds.col,component=ds.component))
        for k in ['velocity']:ad[k]=(vdims,a[k].astype('f4'))
        for k in ['support_fraction','valid_duration_s','valid_count']:ad[k]=(dims,a[k].astype('f4'))
        for k in ['t_start','t_end','unique_intervals']:ad[k]=('time',a[k])
        for k in ['pixel_x','pixel_y','world_x','world_y','water_mask_verified','geometry_certified']:ad[k]=ds[k]
        ad.attrs=ds.attrs;ad.attrs['nominal_window_s']=length;ad.attrs['support_algorithm']='unique elementary intervals; overlaps averaged not summed';ad.to_zarr(folder/f'window_{length:g}s.zarr',mode='w',zarr_format=2)
    dump(folder/'complete.json',dict(pairs=n,actual_support_s=float(ends[-1]),valid_fraction=float(data['valid'].mean()),algorithm_sha256=sha(Path(__file__).with_name('piv.py')),parameters=selected))
def run(workers=2):
    final=develop();paths={test:OUT/'cache'/f'washtreet_test{test}_roi_frames.npy' for test in cfg()['washtreet']['tests']}
    jobs=[(test,roi) for test in paths for roi in cfg()['washtreet']['rois']]
    # Processes avoid GIL contention in upstream peak extraction; OS shares memmap pages.
    with concurrent.futures.ProcessPoolExecutor(max_workers=min(workers,6)) as ex:
        futures=[ex.submit(save_sequence,test,roi,paths,final) for test,roi in jobs]
        for f in futures:f.result()
if __name__=='__main__':run()
