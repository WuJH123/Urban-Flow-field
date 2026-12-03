"""New forcing holdouts on the frozen geographic mesh; not historical flood reconstruction."""
from .common import *
import shutil

def prepare():
    p=OUT/'experiments/hydrodynamics/city';p.mkdir(parents=True,exist_ok=True)
    for folder,files in {'spatial':['model_domain.json','terrain_samples.npz','model_buildings.npz'],'transient':['domain_geometry.json']}.items():
        (p/folder).mkdir(exist_ok=True)
        for f in files:
            if not (p/folder/f).exists():shutil.copy2(V11/folder/f,p/folder/f)
    (p/'motion').mkdir(exist_ok=True)
    worker=ROOT/'scripts/city_production_v11/hydro_worker.py';s=worker.read_text(encoding='utf8')
    s=s[:s.index("if __name__=='__main__':")]
    old="if base=='C_H02':return .08"
    new="if base=='CEUS_H06':return .035+.26*max(0,1-abs(t-55)/40)+.16*max(0,1-abs(t-125)/28)\n            if base=='CEUS_H07':return .035+.34*max(0,1-abs(t-95)/20)\n            "+old
    assert old in s;s=s.replace(old,new)
    s+="\nif __name__=='__main__':\n    for case in ['CEUS_H06','CEUS_H06_BG','CEUS_H07','CEUS_H07_BG']:run(case)\n"
    (OUT/'src/city_holdout_worker.py').write_text(s,encoding='utf8')
    dump(OUT/'configs/new_hydraulic_holdouts.json',dict(frozen_before_run=True,source_worker_sha256=sha(worker),derived_worker_sha256=sha(OUT/'src/city_holdout_worker.py'),model='actual IGN terrain/footprints, synthetic stage forcing',new_cases=['CEUS_H06 double pulse','CEUS_H07 narrow pulse'],background='forcing amplitude0.8, friction0.04 vs0.03',not_real_event_reconstruction=True))
    return p

def run():
    p=prepare();env=os.environ.copy();env['HYDROFLOW_CITY_OUTPUT']=str(p)
    python=ROOT/'.venv-hydro-v1/Scripts/python.exe'
    with (OUT/'logs/new_hydraulic_holdouts.log').open('w',encoding='utf8') as f:
        r=subprocess.run([str(python),str(OUT/'src/city_holdout_worker.py')],env=env,stdout=f,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError('Hydraulic worker failed; see log')
    rows=[]
    for f in (p/'transient').glob('*.npz'):
        z=load(f);m=z['mass_balance'];rows.append(dict(file=str(f.relative_to(ROOT)),case=f.name.split('_dx')[0],cells=len(z['xy']),duration_s=z['times'][-1],runtime_s=float(z['runtime_s']),maximum_mass_residual_m3=np.max(abs(m[:,3])),maximum_velocity_m_s=m[:,5].max(),minimum_raw_depth_m=m[:,4].min(),sha256=sha(f),status='NUMERICAL_REFERENCE_ONLY'))
    table(OUT/'tables/new_hydraulic_holdout_audit.csv',rows)
    print('HYDRO_NEW',len(rows),flush=True)

def render():
    from scripts.city_production_v11 import motion as mo
    p=OUT/'experiments/hydrodynamics/city';mo.OUT=p
    old=mo.config();old['motion']['frames_per_clip']=9;old['motion']['fps']=4
    mo.config=lambda:old
    rows=[];obs=[]
    # Camera focus uses background velocity only. No target-speed path selection.
    for case in ['CEUS_H06','CEUS_H07']:
        h=load(p/'transient'/f'{case}_dx3_dt1_cfl0.9.npz');bg=load(p/'transient'/f'{case}_BG_dx3_dt1_cfl0.9.npz');scene=mo.Scene(h)
        for phase in [15,45,80,135]:
            v=bg['values'][phase];score=np.where(v[:,0]>.002,np.linalg.norm(v[:,2:4],axis=1),-1);focus=bg['xy'][np.argmax(score)]
            for path in ['FIXED','FORWARD','TURN','REVISIT']:
                folder=p/'motion'/f'{case}_{path}_{phase:03}'
                if not (folder/'image_estimates.npz').exists():mo.make_clip(scene,case,path,phase,focus);mo.estimate(folder)
                rr,oo=mo.evaluate(folder,scene,folder.name)
                for a in rr:a.update(case=case,path=path,phase_s=phase)
                for a in oo:a.update(hydraulic_scenario_id=case,camera_path_id=path)
                rows.extend(rr);obs.extend(oo);print('NEW_CLIP',folder.name,flush=True)
    table(OUT/'tables/new_mobile_image_metrics.csv',rows);table(OUT/'data_processed/new_mobile_observations.parquet',obs)
    dump(OUT/'validation/mobile_generation_scope.json',dict(mode='MAP_ASSISTED_SYNTHETIC_PROXY',camera_focus='background-speed-based, not target velocity',surface_depth='unit relation is an explicit synthetic rendering control only',initial_water_segmentation='rendered initial segmentation; not field-trained or independently inferred',future_pose='reference only in ORACLE evaluation',source_estimator='reused frozen v1.1 NCC/KLT/PnP, no test tuning',real_mobile_truth=False))

if __name__=='__main__':run();render()
