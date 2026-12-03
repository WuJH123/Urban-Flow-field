from .common import *
def run():
 init();items=[]
 for history,root,source in [('H06',V2/'experiments/hydrodynamics/city','CEUS_H06'),('H07',V2/'experiments/hydrodynamics/city','CEUS_H07'),('H08',OLD/'experiments/independent_validation/city','V21_H08'),('H09',OLD/'experiments/independent_validation/city','V21_H09')]:
  candidates=sorted((root/'motion').glob(source+'_FORWARD_*'));folder=next((p for p in candidates if p.name.endswith('_045' if history=='H06' else '_080')),candidates[0]) if history in ['H06','H07'] else candidates[0];items.append(dict(name=history,folder=str(folder),root=str(root),history=source))
 dump(OUT/'configs/frontend_clips.json',items)
 with (OUT/'logs/frontend_worker.log').open('w',encoding='utf8') as f:r=subprocess.run([str(ROOT/'.venv-pilot/Scripts/python.exe'),str(OUT/'src/frontend_worker.py'),str(OUT/'configs/frontend_clips.json')],stdout=f,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError('Frontend worker failed')
 from scripts.city_production_v11 import motion as mo
 rows=[]
 for item in items:
  folder=Path(item['folder']);root=Path(item['root']);r=load(folder/'reference.npz');e=load(folder/'image_estimates.npz');flow=load(OUT/f'experiments/vision/{item["name"]}.npz');mo.OUT=root;scene=mo.Scene(load(root/f'transient/{item["history"]}_dx3_dt1_cfl0.9.npz'));vels={};ref=[];valid=[]
  for mode in ['ORACLE_POSE','ESTIMATED_POSE']:
   for method in ['NCC','Farneback','two_pass_PIV']:
    pred=[]
    for k,i in enumerate(flow['pair_indices']):
     R1,T1,R2,T2=(r['R'][i],r['t'][i],r['R'][i+1],r['t'][i+1]) if mode=='ORACLE_POSE' else (e['estimated_R'][i],e['estimated_t'][i],e['estimated_R'][i+1],e['estimated_t'][i+1]);a,_,ga=scene.intersect(flow['grid'],R1,T1,r['times'][i],nominal=mode!='ORACLE_POSE');b,_,gb=scene.intersect(flow['grid']+flow[method][k],R2,T2,r['times'][i+1],nominal=mode!='ORACLE_POSE');v=(b[:,:2]-a[:,:2])/(r['times'][i+1]-r['times'][i]);v[~(ga&gb)]=np.nan;pred.append(v)
    vels[mode+'_'+method]=np.stack(pred)
  inds=flow['pair_indices'];reference=r['grid_material_velocity'][inds];vr=r['grid_visible_pair'][inds];common=vr.copy()
  for p in vels.values():common&=np.isfinite(p).all(-1)
  for name,p in vels.items():
   native=vr&np.isfinite(p).all(-1);rows.append(dict(history=item['name'],mode=name,n_native=int(native.sum()),coverage=native.sum()/vr.sum(),native_EPE=np.linalg.norm(p-reference,axis=-1)[native].mean() if native.any() else None,common_n=int(common.sum()),common_EPE=np.linalg.norm(p-reference,axis=-1)[common].mean() if common.any() else None,scope='same frames and camera estimates; ORACLE surface only in oracle control; actual rendered imagery, not field dashcam',array_file='experiments/vision/'+item['name']+'_physical.npz'))
  save_sample('vision/'+item['name']+'_physical.npz',reference=reference,reference_valid=vr,common=common,**vels)
 table(OUT/'tables/visual_frontend_comparison.csv',rows);ext=load(OUT/'experiments/vision/Bodart_frontends.npz');rr=[]
 for support in ['forward','next','center']:
  ref=ext['reference_'+support];common=np.isfinite(ref).all(1)
  for name in ['NCC','Farneback','two_pass_PIV']:common&=np.isfinite(ext[name]).all(1)
  for name in ['NCC','Farneback','two_pass_PIV']:
   native=np.isfinite(ext[name]).all(1)&np.isfinite(ref).all(1);rr.append(dict(method=name,reference_time_hypothesis=support,native_n=int(native.sum()),native_EPE=np.linalg.norm(ext[name]-ref,axis=1)[native].mean() if native.any() else None,coverage=native.mean(),common_n=int(common.sum()),common_EPE=np.linalg.norm(ext[name]-ref,axis=1)[common].mean() if common.any() else None,source='Bodart6956608,01_particles fixed512x512 crop frame0->1; not a full-video reproduction',time_index_not_selected_by_error=True))
 table(OUT/'tables/bodart_frontend_comparison.csv',rr);dump(OUT/'validation/frontend_scope.json',dict(OpenPIV='two-pass symmetric deformation, native rejection, axis convention checked on known2px/1px translation',Farneback='mature dense OpenCV baseline; finite outputs not automatically accurate',RAFT='NOT_APPLICABLE: torch and legally verified pretrained weights absent in working environment; no new training or large model download',Bodart='actual fixed crop, source camera matrix, forward/next/center reference hypotheses; no best-error time selection',pose='fixed same estimated camera poses across frontends; H06 phase45 and H07 phase80 chosen by known forcing schedule, not image error; first-phase15 identical initial controls retained separately'))
if __name__=='__main__':run()
