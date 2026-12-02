"""Evidence-based product metadata. No global pixel/coverage vetoes."""
from .common import *
import shutil,re,requests,xml.etree.ElementTree as ET

FIELDS='source_id source_doi source_version license event_id facility_id hydrodynamic_scenario_id acquisition_id camera_id camera_trajectory_id video_id frame_id timestamp_utc timestamp_relative_s event_relative_time_s clock_uncertainty_s time_basis coordinate_system_id pixel_x pixel_y world_x_m world_y_m water_surface_elevation_m camera_pose_reference_type t_start_s t_end_s displacement_x_px displacement_y_px apparent_motion camera_induced_motion material_displacement u_surface_m_s v_surface_m_s u_depth_averaged_m_s v_depth_averaged_m_s water_depth_m water_mask visibility_mask occlusion_mask geometry_valid motion_valid observation_valid temporal_support spatial_support reference_type reference_comparable quality_flag uncertainty_status is_reconstructed certification_level source_class'.split()

def external(offline=False):
    init();root=OUT/'sources/MARV';root.mkdir(exist_ok=True);records=[]
    # The parent and children were genuine ScienceBase API records, not inferred URLs.
    for item in ['62388c03d34e915b67cc4578','62389ff6d34e915b67cc45bc','664f88a2d34e702fe8747fad','6238e7e9d34e915b67cc47da']:
        file=OUT/'sources'/('MARV_sciencebase.json' if item=='62388c03d34e915b67cc4578' else 'MARV_'+item+'.json')
        if not file.exists():
            if offline:raise FileNotFoundError(file)
            r=requests.get(f'https://www.sciencebase.gov/catalog/item/{item}?format=json',timeout=45);r.raise_for_status();dump(file,r.json())
        j=json.loads(file.read_text(encoding='utf8'))
        for f in j.get('files',[]):
            if not f['name'].lower().endswith(('.csv','.xml','.txt')):continue
            p=root/f['name'];url=f['url']
            if not p.exists():
                if offline:continue
                r=requests.get(url,timeout=90);r.raise_for_status();p.write_bytes(r.content)
            checksum=f.get('checksum',{});algo=checksum.get('type','md5').lower();expected=checksum.get('value')
            verified=sha(p,algo)==expected if expected else False
            records.append(dict(name=p.name,bytes=p.stat().st_size,sha256=sha(p),url=url,source_checksum=expected,source_checksum_verified=verified))
    table(OUT/'metadata/MARV_file_inventory.csv',records)
    d=pd.read_csv(root/'EROSmetadata.csv');adcp=pd.read_csv(root/'TananaAdcp.csv');names=d['Image Name'].astype(str);stamp=names.str.extract(r'(\d{8}t\d{6}z)',expand=False)
    report=dict(status='BLOCKED',metadata_image_records=len(d),downloaded_imagery=0,nominal_gsd_m=d['Resolution'].dropna().unique().tolist(),epsg=d.EPSG.dropna().unique().tolist(),image_timestamp_label_duplicates=int(stamp.duplicated().sum()),timestamps_are_not_pairwise_intervals=True,ADCP_records=len(adcp),ADCP_quantity='depth-averaged velocity, explicitly described in original metadata XML',instrument_date='2021-08-18',image_date='2021-08-19',sensor_pairing='NOT_ESTABLISHED: separate dates and surface versus depth average',imagery_access='EROS/EarthExplorer referenced by source; ScienceBase API contains metadata not image pixels',allowed_use='external-source qualification and reference semantics only',no_fabricated_error=True)
    dump(OUT/'reports/MARV_external_validation_report.json',report)
    table(OUT/'metadata/reference_availability_matrix.csv',[
      dict(source='Rive-de-Gier',actual_video=True,time='source PIV interval; project image order',scale='source survey and DLT conditional water plane',reference='B published visual statistics',pairing='same project pair list, absolute video crop UNKNOWN',eligibility='conditional V1/Q; no independent physical accuracy'),
      dict(source='Liege manual',actual_video=True,time='actual video PTS',scale='shared source camera, water z.1m',reference='B human-reviewed material tracks',pairing='21 tracks, two clips, one reviewer',eligibility='limited short-time visual comparison; repeat uncertainty UNKNOWN'),
      dict(source='3D kinematic',actual_video=True,time='generated exact .1s',scale='specified metric scene',reference='rendered 3D motion',pairing='frame/particle IDs',eligibility='controlled camera benchmark; not real dashcam'),
      dict(source='ANUGA coupled',actual_video=True,time='generated exact .4s',scale='specified prototype metric mesh',reference='numerical depth-average + explicit particle advection assumption',pairing='hydro SHA256 and RK2 intervals',eligibility='synthetic visual-hydro benchmark'),
      dict(source='BFHGO3',actual_video=False,time='original hydrographs t(s)',scale='source units l/s, mm, m/s',reference='instruments and published visual series',pairing='different geometry from local prototype',eligibility='context only; no direct experimental model accuracy'),
      dict(source='MARV',actual_video=False,time='second-resolution labels insufficient',scale='.05m nominal orthos; EPSG6335',reference='depth averaged ADCP',pairing='not established',eligibility='BLOCKED for image velocimetry, metadata reusable')])
    return report

def literature(offline=False):
    rows=[]
    entries=[
      ('10.57745/EITAMZ','sources/field/README.txt','README methodology; outputs.dir/PIV_param.dat, GRP.dat, list_avg.dat','2024-10-17 real event, two streets, source PIV/distance/control information','source image sequences have short relative support; mean files are visual not instruments'),
      ('10.57745/BFHGO3','sources/experiment.json','actual original CSV headers and units','hydrograph and velocity reference availability, source license/version','no raw video in listed original files; prototype geometry differs'),
      ('10.1029/2022WR032984','literature/experiment_paper.html','sections 2.1–2.4; repository tables independently verified','MURI laboratory layout, published experiment protocol','direct publisher HTTP403; methodological geometry checked through primary published text accessed separately'),
      ('10.5066/P968OENT','sources/MARV/Tanana+NenanaADCPmetadata.xml','abstract and process steps','depth-averaged ADCP on 18 Aug; source image labels on 19 Aug','no established simultaneity or raw sequence dt'),
      ('10.5281/zenodo.5254164','fixed/annotation_workbench/camera.json','original Fudaa report/camera and raw video PTS','human-reviewed tracer speed via source camera and z=.1m','shared geometric uncertainty; no independent instrument'),
      ('ANUGA4.2.0','logs/anuga_official_validation_final.log','upstream validation_tests/analytical_exact/dam_break_dry','actual unchanged upstream assertions passed, all printed velocity errors retained','single solver analytical test, not exact reproduction of urban experiment'),
    ]
    for doi,path,section,evidence,limit in entries:
        p=OUT/path
        if not p.exists() and doi=='10.57745/EITAMZ':p=next((OUT/'sources/field').glob('*README*'))
        rows.append(dict(doi=doi,source=p.relative_to(OUT).as_posix(),section=section,evidence=evidence,limitations=limit,sha256=sha(p) if p.exists() else None,status='ACTUAL_PRIMARY_FILE' if p.exists() else 'MISSING'))
    urls=[('ScientificDataSubmission','https://www.nature.com/sdata/publish/submission-guidelines'),('ScientificDataPolicy','https://www.nature.com/sdata/policies/data-policies'),('ScientificDataReview','https://www.nature.com/sdata/policies/for-referees'),('ANUGAValidation','https://anuga.readthedocs.io/en/stable/reference/validation.html')]
    for key,url in urls:
        p=OUT/'literature'/(key+'.html');status=None
        if not offline:
            try:r=requests.get(url,timeout=25);status=r.status_code;p.write_text(r.text,encoding='utf8')
            except requests.RequestException:status='NETWORK_FAILURE'
        rows.append(dict(doi='NA',source=url,section='Technical Validation; data availability; review guidance' if key.startswith('Scientific') else 'validation test suite',evidence='Technical quality and reusable accessible data; no universal 2px/coverage rule' if key.startswith('Scientific') else 'solver validation distinct from unit tests',limitations='No publication acceptance inferred from local numerical thresholds',sha256=sha(p) if p.exists() else None,status=status if status else 'CACHED' if p.exists() else 'ACCESS_BLOCKED'))
    table(OUT/'literature/primary_evidence_registry.csv',rows)
    competitors=[
      ('Naves','10.1038/s41597-020-0384-z','urban shallow-water source data and calibrated image scale','Our derived support/QC and task interface; not original experiment'),
      ('Naves2021','10.5194/hess-25-885-2021','short-window shallow-water image velocimetry already studied','No claim of first one-second velocity'),
      ('Liege','10.1038/s41597-022-01282-w','urban block experiments and visual mean fields','Our limited manual tracks and common benchmark interface'),
      ('Bodart','10.1029/2022WR032251','synthetic image velocimetry reference already exists','Our 3D moving cameras and transient model coupling; independent hydraulics count explicit'),
      ('Perks','10.5194/essd-12-1545-2020','multi-region image velocimetry collection','No claim of first multi-source visual flow collection'),
      ('Rive-de-Gier','10.57745/EITAMZ','real urban flood videos, survey, Fudaa project and per-pair velocities','New processing/quality and benchmark links; per-pair velocities already public'),
      ('MURI','10.57745/BFHGO3','transient instrument and image velocity hydrographs','Our prototype is numerical, not calibrated physical experiment reproduction'),
      ('MARV','10.5066/P968OENT','aircraft orthophoto metadata and ADCP references','Our external qualification records failure of direct pairing')]
    table(OUT/'literature/competitor_dataset_matrix.csv',[dict(source=a,doi=b,existing=c,actual_increment=d,claim_scope='comparison of actual product dimensions, not exhaustive novelty search') for a,b,c,d in competitors])
    from .comparison import run as compare
    compare()

def normalize():
    init();rows=[]
    d=pd.read_parquet(OUT/'field/field_observation_points.parquet')
    for r in d.to_dict('records'):
        rows.append({**r,'source_class':'REAL_FIELD','source_doi':'10.57745/EITAMZ','source_version':'1.0','license':'Etalab-2.0','event_id':'RiveDeGier_20241017','acquisition_id':r['project'],'video_id':r['project'],'timestamp_relative_s':(r['t_start_s']+r['t_end_s'])/2,'time_basis':'source project interval, absolute video crop unknown','coordinate_system_id':'source_street_survey','motion_valid':True,'observation_valid':True,'geometry_valid':None,'water_mask':None,'temporal_support':r['t_end_s']-r['t_start_s'],'spatial_support':'source IA and calculation grid; method difference documented','reference_type':'PUBLISHED_IMAGE_VELOCIMETRY','reference_comparable':None,'quality_flag':'CONDITIONAL_GEOMETRY_AND_METHOD_MISMATCH','uncertainty_status':'NOT_CALIBRATED','is_reconstructed':False})
    for p in sorted((OUT/'field').glob('*/inherited_source_vector_audit.npz')):
        with np.load(p) as a:z={k:a[k] for k in a.files}
        for i,k in zip(*np.where(z['valid'])):
            rows.append(dict(source_id='Rive_de_Gier_author_inherited',source_class='REAL_FIELD',source_doi='10.57745/EITAMZ',source_version='1.0',license='Etalab-2.0',event_id='RiveDeGier_20241017',acquisition_id=p.parent.name,video_id=p.parent.name,time_basis='source project interval; original video crop unanchored',coordinate_system_id='source_street_survey',t_start_s=z['t_start'][i],t_end_s=z['t_end'][i],timestamp_relative_s=(z['t_start'][i]+z['t_end'][i])/2,world_x_m=z['world_xy'][k,0],world_y_m=z['world_xy'][k,1],displacement_x_px=z['raw_displacement_xy_px'][i,k,0],displacement_y_px=z['raw_displacement_xy_px'][i,k,1],u_surface_m_s=z['velocity'][i,k,0],v_surface_m_s=z['velocity'][i,k,1],motion_valid=True,observation_valid=True,temporal_support=float(z['dt_s']),spatial_support='source IA and author filtered grid',reference_type='PUBLISHED_IMAGE_VELOCIMETRY',reference_comparable=True,quality_flag='AUTHOR_CALIBRATION_INHERITANCE; SOURCE_ZERO_AMBIGUOUS',uncertainty_status='SOURCE_GEOMETRY_AND_FILTERING_NOT_INDEPENDENTLY_CALIBRATED',certification_level='V1',is_reconstructed=False))
    for r in pd.read_parquet(OUT/'fixed/trajectory_piv_comparison.parquet').to_dict('records'):
        rows.append(dict(source_id='Liege_human',source_class='REAL_LAB',source_doi='10.5281/zenodo.5254164',source_version='source BU/P1',license='CC-BY-4.0 (source license retained)',facility_id='Liege',acquisition_id='BU_P1',video_id='BU_P1_P2490406',frame_id=r['task_id'],t_start_s=r['t_start_s'],t_end_s=r['t_end_s'],timestamp_relative_s=(r['t_start_s']+r['t_end_s'])/2,time_basis='raw video PTS',coordinate_system_id='paperXY = FudaaYX',pixel_x=r['pixel_x0'],pixel_y=r['pixel_y0'],world_x_m=r['world_x0_m'],world_y_m=r['world_y0_m'],water_surface_elevation_m=.1,u_surface_m_s=r['reference_u_m_s'],v_surface_m_s=r['reference_v_m_s'],water_mask=True,motion_valid=True,observation_valid=True,temporal_support=r['t_end_s']-r['t_start_s'],spatial_support='reviewed tracer segment, not PIV area average',reference_type='HUMAN_REVIEWED_TRACK',reference_comparable=r['matched'],quality_flag='ONE_REVIEWER_SHARED_GEOMETRY',uncertainty_status='UNKNOWN_NO_REPEAT',certification_level='V1',is_reconstructed=False))
    for case in sorted((OUT/'motion').glob('M*/reference.npz')):
        with np.load(case) as source:z={k:source[k] for k in source.files}
        sample=np.flatnonzero(z['pair_valid'].any(0))[::30]
        for i,j in zip(*np.where(z['pair_valid'][:,sample])):
            k=sample[j];a,b=z['times'][i:i+2];p=z['particle_xyz'][i,k];uv=z['particle_uv'][i,k];v=z['material_velocity'][i,k];rows.append(dict(source_id=case.parent.name,source_class='SYNTHETIC_KINEMATIC',source_version='local1',license='CC-BY-4.0 new synthetic data',hydrodynamic_scenario_id='CONSTANT_KINEMATIC_NOT_HYDRO',acquisition_id=case.parent.name,camera_trajectory_id=case.parent.name,video_id=case.parent.name,frame_id=int(i),t_start_s=a,t_end_s=b,timestamp_relative_s=a,time_basis='exact render time',coordinate_system_id='prototype_metric_XY',pixel_x=uv[0],pixel_y=uv[1],world_x_m=p[0],world_y_m=p[1],water_surface_elevation_m=p[2],camera_pose_reference_type='KNOWN_RENDER_POSE',apparent_motion=z['apparent_displacement'][i,k].tolist(),material_displacement=(v*(b-a)).tolist(),u_surface_m_s=v[0],v_surface_m_s=v[1],water_mask=True,visibility_mask=True,occlusion_mask=False,geometry_valid=True,motion_valid=True,observation_valid=True,temporal_support=b-a,spatial_support='material particle segment',reference_type='RENDERED_MOTION_REFERENCE',reference_comparable=True,quality_flag='EXACT_GENERATIVE_SCENE_ONLY',uncertainty_status='RENDER_PARAMETERS_KNOWN_NOT_REAL_WORLD',certification_level='V2',is_reconstructed=False))
    data=pd.DataFrame(rows)
    for name in FIELDS:
        if name not in data:data[name]=None
    data['frame_id']=data['frame_id'].astype('string')
    table(OUT/'metadata/standardized_observations.parquet',data[FIELDS])
    fields={name:dict(definition=name.replace('_',' '),missing='null/NaN; never zero-filled unknown',unit='m/s' if name.endswith('_m_s') else 'm' if name.endswith('_m') else 's' if name.endswith('_s') else 'px' if name.endswith('_px') else 'category, boolean, or support object') for name in FIELDS}
    fields.update(geometry_valid=dict(definition='certified within stated model; null if only conditional source projection',missing='unknown != analysis ROI'),u_surface_m_s=dict(definition='material surface velocity estimate or explicit synthetic generative velocity; never unlabelled depth-average conversion',unit='m/s'),temporal_support=dict(definition='actual observation duration for individual records; window support separately stored',unit='s'),water_mask=dict(definition='true only for reviewed tracer or known synthetic surface; unknown real-field topology remains null'))
    fields.update(apparent_motion=dict(definition='two-component image displacement between the actual camera frames',unit='px'),camera_induced_motion=dict(definition='static-particle camera-motion counterfactual in native reference arrays; not additively decomposed under perspective',unit='px'),material_displacement=dict(definition='3D metric particle displacement in normalized synthetic records; native fixed-view counterfactual separately named material_displacement_px',unit='m'),clock_uncertainty_s=dict(definition='unknown absolute-clock uncertainty remains null, not zero',unit='s'),reference_comparable=dict(definition='comparable only for stated operator/time/space support, not a global truth flag',missing='null if unresolved'))
    dictionary=dict(version='local1',fields=fields,source_classes=['REAL_FIELD','REAL_LAB','SYNTHETIC_KINEMATIC','NUMERICAL_HYDRO','SYNTHETIC_HYDRO_RENDER','RECONSTRUCTED'],certification=dict(V0='pixel motion',V1='conditional metric estimate',V2='quality-supported within explicitly stated real or synthetic scope',V3='independent instrument supported extent only',R='reconstructed',Q='quality or failure'),normalized_table_scope='all accepted new field observations + 105 human reference intervals + deterministic every30th eligible synthetic particle; complete arrays remain native, not duplicated',uncertainty='unknown components remain UNKNOWN; sensitivities are not calibrated 95% intervals')
    dictionary['native_mappings']={'field_velocity_xy':'u_surface_m_s, v_surface_m_s; conditional source plane or author inheritance, distinct method attributes','hydro_u_bar_v_bar':'u_depth_averaged_m_s, v_depth_averaged_m_s; not measured surface velocities','hydro_h':'water_depth_m; numerical h>.001 wet rule','motion_apparent_displacement':'actual apparent image displacement in px','motion_material_velocity':'3D generative particle material velocity in m/s','reconstruction_prediction':'interval-mean model-reference velocity estimate; is_reconstructed=true, evidence R','reconstruction_known_water_domain_mask':'provided numerical main wet domain; not predicted urban topology'}
    (OUT/'metadata/data_dictionary.yaml').write_text(yaml.safe_dump(dictionary,allow_unicode=True,sort_keys=False),encoding='utf8')
    table(OUT/'metadata/algorithm_task_registry.csv',[
      dict(task='A_material_motion',inputs='motion/*/video.mp4',targets='motion/*/reference.npz: material_velocity and apparent_displacement',masks='pair_valid',allowed_geometry='known initial static metric map for current baseline',leakage='reference poses/particle tracks forbidden as estimator inputs; evaluator only'),
      dict(task='B_metric_velocity',inputs='video + initial_static_map + camera_intrinsics',targets='material_velocity; field source reference is only visual B',masks='pair_valid or accepted native motion',allowed_geometry='metric initial map and nominal/known water plane explicitly distinguished',leakage='ORACLE_POSE is evaluation upper-bound control only'),
      dict(task='C_async_reconstruction',inputs='reconstruction/*_inputs.npz; observed values/masks/background/known water-domain',targets='separate *_reference.npz',masks='test_mask; input masks disjoint',allowed_geometry='provided main wet component; no joint wet-domain inference',leakage='CAUSAL available_at<=evaluation t_end; no hidden target values passed to predictor')])
    # Copy tiny pinned source license evidence, not full raw video metadata with contacts.
    p=ROOT/'pilot_v02/metadata/source_records/record_5254164.json'
    if p.exists():
        source=json.loads(p.read_text(encoding='utf8'));dump(OUT/'metadata/Liege_source_license.json',dict(doi='10.5281/zenodo.5254164',license=source.get('metadata',{}).get('license'),source_record_sha256=sha(p)))

def quality():
    rows=[];budgets=[]
    for project in pd.read_parquet(OUT/'field/field_event_registry.parquet').project:
        z=np.load(OUT/'field'/project/'field_reference_arrays.npz');good=np.isfinite(z['prediction_source_statistic']).all(-1)&z['reference_valid'];delta=z['prediction_source_statistic'][good]-z['reference_mean'][good]
        for threshold in np.quantile(np.linalg.norm(delta,axis=1),[0,.25,.5,.75,1]) if good.any() else []:
            # This is an error CDF, not a deployable quality threshold selected using test truth.
            rows.append(dict(source=project,curve='error_distribution_not_selectable_QC',threshold=threshold,fraction=float((np.linalg.norm(delta,axis=1)<=threshold).mean()),epe_m_s=float(np.linalg.norm(delta,axis=1).mean()),evidence='B_VISUAL'))
        budgets.append(dict(product=project,geometry='source DLT residual and heldout error retained; no validated parameter covariance',scale='source GSD inheritance',timing='source project dt; original video crop not anchored',motion='NCC/source method mismatch; background registration diagnostic',combined_velocity_uncertainty_m_s=None,status='UNKNOWN_NOT_CALIBRATED'))
    for case in sorted((OUT/'motion').glob('M*/evaluation_arrays_klt.npz')):
        z=np.load(case);good=z['reference_valid']&np.isfinite(z['AUTO_MAP_POSE']).all(-1);error=np.linalg.norm(z['AUTO_MAP_POSE']-z['reference_velocity'],axis=-1);proxy=np.linalg.norm(z['pixel_prediction']-z['apparent_reference'],axis=-1)
        # Oracle displacement error used solely to describe controlled risk, not claimed real-domain quality score.
        for q in [.1,.25,.5,.75,1.]:
            limit=float(np.quantile(proxy[good],q));selected=good&(proxy<=limit);rows.append(dict(source=case.parent.name,curve='synthetic_oracle_pixel_error_risk',threshold=limit,fraction=float(selected.sum()/max(good.sum(),1)),epe_m_s=float(error[selected].mean()),evidence='rendered exact; proxy not available at real inference'))
    table(OUT/'quality/risk_coverage_curves.csv',rows);table(OUT/'quality/uncertainty_budget.csv',budgets)
    dump(OUT/'quality/quality_scope.json',dict(no_probability_calibration=True,synthetic_oracle_risk_not_deployable_quality_score=True,field_water_topology='UNKNOWN; analysis grid not verified road-water topology',reconstruction_topology='provided numerical wet domain and explicit static building, no real field topology claim',manual='one reviewer; annotation covariance unknown',temporal='accepted intervals only, no universal support deletion or guaranteed unbiased full-window mean'))

def certify():
    rows=[];whitelist=[];blacklist=[]
    def add(product,source,level,allowed,excluded,evidence):
        row=dict(product=product,source_class=source,certification_level=level,authorized_scope=allowed,excluded_scope=excluded,evidence=evidence);rows.append(row);whitelist.append(row)
    add('controlled_3D_motion_reference','SYNTHETIC_KINEMATIC','V2','known render geometry/time, actual material/visible motion; evaluate both successful and failed compensators','no real moving urban camera accuracy or dashcam generalization','motion/M*/reference.npz; metrics_klt.csv')
    add('ANUGA_numerical_reference','NUMERICAL_HYDRO','V2','prototype numerical velocity/depth and sensitivity with explicit solver/time/mesh','not experimentally calibrated MURI reproduction; surface!=depth average in real water','transient/hydro_reference.zarr; hydro_convergence_metrics.csv')
    add('RK2_visual_hydro_pairing','SYNTHETIC_HYDRO_RENDER','V2','one S02 transient model, three camera paths, exact pairing and explicit surface=depth-average advection hypothesis','three cameras are not three independent hydraulic scenarios','transient/coupled_rk2/*/reference.npz')
    add('async_reconstruction','RECONSTRUCTED','R','separate A ideal and B image inputs; CAUSAL/OFFLINE; known wet domain; heldout evaluation','no positive visual-model gain claim where measurements worsen background; no real city truth','reconstruction/*_inputs.npz; *_reference.npz; reconstruction_predictions.zarr')
    add('human_tracer_visual_reference','REAL_LAB','V1','21 reviewed tracers in two Liege clips; shared source geometry; local visual comparison','no independent repeat uncertainty or instrument V3; not representative all optical conditions','fixed/reviewed_tracks.parquet; trajectory_piv_comparison.parquet')
    add('Rive_de_Gier_diagnostics','REAL_FIELD','Q','real event source-linked pixel/conditional velocity diagnostics and source comparison; preserve all rejects','no high-accuracy physical field claim, no precise global event clock, no simultaneous mosaic','field/field_native_velocity.zarr; field_reference_comparison.parquet')
    if (OUT/'field/source_inheritance_metrics.csv').exists():
        add('Rive_de_Gier_author_inherited','REAL_FIELD','V1','only projects listed in source_inheritance_metrics.csv: source-calibrated per-pair vectors with independently checked raw-displacement/unit conversion','not new measurement or independent physical accuracy; exclude projects in source_inheritance_failures.json','field/source_inherited_velocity.zarr; */inherited_source_vector_audit.npz')
    for r in pd.read_parquet(OUT/'field/field_event_registry.parquet').to_dict('records'):
        blacklist.append(dict(product=r['project']+'_certified_metric_velocity',reason='new source-inspired method does not establish physical accuracy; source geometry and mean support remain conditional',measured_epe_m_s=r['mean_reference_epe_m_s'],evidence='field/'+r['project']+'/field_reference_arrays.npz',required='independent source geometry/time-chain checks and material-motion validation appropriate to intended use; no sensor-fitted scale'))
    blacklist.extend([dict(product='MARV_image_sensor_accuracy',reason='image pixels/actual dt not acquired; ADCP different day and depth average',required='actual image access, timing, matched operator and support'),dict(product='real_mobile_urban_camera',reason='not present in downloaded data',required='public independently referenced moving urban camera record'),dict(product='old_non_RK2_coupled',reason='wrong nonautonomous time evaluation in original diagnostic generation',required='use corrected coupled_rk2 only'),dict(product='V3_city_instantaneous_truth',reason='no sufficiently supported independent dense physical reference',required='independent time/space matched reference; do not inflate single point evidence')])
    table(OUT/'metadata/product_level_certification.csv',rows);table(OUT/'reports/production_whitelist.csv',whitelist);table(OUT/'reports/production_blacklist.csv',blacklist)
    novelty=[dict(contribution='C1',status='SUPPORTED_LIMITED',actual='6 real flood video/project pairs and conditional short source-image products; 21 human lab trajectories',evidence='field/field_native_velocity.zarr; fixed/reviewed_tracks.parquet',limit='field metric accuracy not established; source already supplies per-pair vectors'),dict(contribution='C2',status='SUPPORTED_LIMITED',actual='8 genuine 3D kinematic camera cases and explicit still-water/future-pose/scale controls',evidence='motion/M*/reference.npz; metrics_klt.csv',limit='known initial metric static map; no actual moving city camera'),dict(contribution='C3',status='SUPPORTED_LIMITED',actual='3 transient hydraulic cases plus one equilibrium test and one background; S02 paired with 3 paths',evidence='transient/hydro_reference.zarr; coupled_rk2/*/reference.npz',limit='surface relation imposed; mesh sensitivity .0885m/s, experiment geometry different'),dict(contribution='C4',status='SUPPORTED_LIMITED',actual='168 actual path/random/depth-obscuration reconstruction trials, separate A/B and causal/offline',evidence='reconstruction/reconstruction_predictions.zarr; *_inputs.npz; *_reference.npz',limit='one reference hydraulic scenario; B observations do not improve model background in current results')]
    table(OUT/'reports/scientific_novelty_evidence.csv',novelty)

def run(offline=False):
    external(offline);literature(offline);normalize();quality();certify()

if __name__=='__main__':run('--offline' in sys.argv)
