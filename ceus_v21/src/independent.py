from .common import *
import shutil
from scipy.spatial import cKDTree
from .city_response import evaluate
from .attribution import solve_detailed
from ceus_v2.src.fusion import state,observation_operator,map_geometry
FEATURES=['Pi_e','Pi_t','Pi_c','background_EPE']
def response_fit():
 d=pd.read_csv(OUT/'tables/city_joint_gain_response.csv');X=d[FEATURES].to_numpy();mean=X.mean(0);std=X.std(0);std[std<1e-12]=1;Z=np.c_[np.ones(len(d)),(X-mean)/std];beta=np.linalg.solve(Z.T@Z+np.diag([0,1,1,1,1]),Z.T@d.gain.to_numpy());dump(OUT/'configs/frozen_city_response_model.json',dict(training_cases=d.case.unique().tolist(),features=FEATURES,mean=mean,std=std,beta=beta,model='fixed ridge; two exposed histories; mechanism relation only, not an operational gain oracle',Pi_e_reference_diagnostic=True));return beta,mean,std
def run():
 init()
 if not (OUT/'tables/city_joint_gain_response.csv').exists():raise RuntimeError('Finish E3 before independent histories')
 beta,mean,std=response_fit();root=OUT/'experiments/independent_validation/city';root.mkdir(exist_ok=True)
 for folder,files in {'spatial':['model_domain.json','terrain_samples.npz','model_buildings.npz'],'transient':['domain_geometry.json']}.items():
  (root/folder).mkdir(exist_ok=True)
  for name in files:shutil.copy2(OLD/'experiments/hydrodynamics/city'/folder/name,root/folder/name)
 (root/'motion').mkdir(exist_ok=True)
 source=(ROOT/'scripts/city_production_v11/hydro_worker.py').read_text(encoding='utf8');source=source[:source.index("if __name__=='__main__':")];source=source.replace("if base=='C_H02':return .08","if background and base=='V21_H09':t=max(0,t-12)\n            if base=='V21_H08':return .03+(.22*min(1,max(0,(t-25)/25)) if t<100 else .22*np.exp(-(t-100)/22))\n            if base=='V21_H09':return .03+.16*max(0,1-abs(t-45)/22)+.29*max(0,1-abs(t-125)/38)\n            if base=='C_H02':return .08");source=source.replace(".04 if scenario.endswith('BG') else .03","(.05 if scenario.startswith('V21_H08') else .04) if scenario.endswith('BG') else .03").replace("(.8 if background else 1)","((1.0 if base=='V21_H08' else .85) if background else 1)");source+="\nif __name__=='__main__':\n for c in ['V21_H08','V21_H08_BG','V21_H09','V21_H09_BG']:run(c)\n run('V21_H08',1.5)\n";(OUT/'src/independent_hydro_worker.py').write_text(source,encoding='utf8',newline='\n')
 freeze=OUT/'metadata/independent_test_freeze.json'
 if not freeze.exists():dump(freeze,dict(frozen_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),source_code={p.name:sha(p) for p in (OUT/'src').glob('*.py')},parameter_files={p.name:sha(p) for p in (OUT/'configs').glob('*') if p.is_file()},test_histories=['V21_H08 plateau/recession roughness-error background','V21_H09 asymmetric pulses delayed/amplitude-error background'],new_render_clips=4,known_city_geometry=True,not_cross_city_generalization=True))
 env={**os.environ,'HYDROFLOW_CITY_OUTPUT':str(root),'OMP_NUM_THREADS':'1'}
 with (OUT/'logs/independent_hydro.log').open('w',encoding='utf8') as f:r=subprocess.run([str(ROOT/'.venv-hydro-v1/Scripts/python.exe'),str(OUT/'src/independent_hydro_worker.py')],env=env,stdout=f,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError('New independent hydraulic run failed')
 response=[];images=[];model=json.loads((OUT/'configs/tier_error_models.json').read_text(encoding='utf8'))['O5'];original=json.loads((OLD/'configs/frozen_fusion_model.json').read_text(encoding='utf8'))
 from scripts.city_production_v11 import motion as mo
 mo.OUT=root;cfg=mo.config();cfg['motion']['frames_per_clip']=9;cfg['motion']['fps']=4;mo.config=lambda:cfg
 for case,phase in [('V21_H08',70),('V21_H09',110)]:
  h=load(root/'transient'/f'{case}_dx3_dt1_cfl0.9.npz');b=load(root/'transient'/f'{case}_BG_dx3_dt1_cfl0.9.npz');sc=mo.Scene(h);score=np.linalg.norm(b['values'][phase,:,2:4],axis=-1);score[b['values'][phase,:,0]<.002]=-1;focus=b['xy'][np.argmax(score)];obs=[]
  for path in ['FORWARD','REVISIT']:
   folder=root/'motion'/f'{case}_{path}_{phase:03}'
   if not (folder/'image_estimates.npz').exists():mo.make_clip(sc,case,path,phase,focus);mo.estimate(folder)
   rr,oo=mo.evaluate(folder,sc,folder.name);obs.extend(oo);images.extend(dict(case=case,**v) for v in rr)
  q=pd.DataFrame(obs);q=q.iloc[::max(1,int(np.ceil(len(q)/400)))];xy,ts,target,bg,inds=state(h,b);H,q=observation_operator(q,xy,ts,map_geometry());wet=target[:,:,0]>.001;weight=np.broadcast_to(h['area'][inds],wet.shape);base=np.average(np.linalg.norm(bg[:,:,2:4]-target[:,:,2:4],axis=-1)[wet],weights=weight[wet]);predictions={}
  for label,m in [('frozen_v20',original),('development_error_revision',model)]:
   pred,diagnostic=solve_detailed(H,q,bg,xy,ts,m);predictions[label]=pred;err=np.linalg.norm(pred-target[:,:,2:4],axis=-1);value=np.average(err[wet],weights=weight[wet]);images.append(dict(case=case,mode=label,EPE_m_s=value,background_EPE_m_s=base,gain=1-value/base,n_observations=len(q),inference='supplied static map, original segmentation, estimated future poses only; MAP_ASSISTED not field-operational'))
  np.savez_compressed(OUT/f'experiments/independent_validation/{case}_image_predictions.npz',reference=target[:,:,2:4],background=bg[:,:,2:4],wet=wet,weight=weight,**predictions);table(OUT/f'experiments/independent_validation/{case}_image_input.parquet',q)
  designs=[('fixed',24,0,'ideal'),('moving',24,0,'ideal'),('multipath',24,.5,'iid'),('moving',48,1,'clip_block')];response.extend(evaluate(case,h,b,prefix='independent',designs=designs));print('INDEPENDENT',case,flush=True)
 d=pd.DataFrame(response);d['response_model_prediction']=np.c_[np.ones(len(d)),(d[FEATURES].to_numpy()-mean)/std]@beta;table(OUT/'tables/independent_validation_metrics.csv',d);table(OUT/'tables/independent_image_chain_metrics.csv',images)
 coarse=load(root/'transient/V21_H08_dx3_dt1_cfl0.9.npz');fine=load(root/'transient/V21_H08_dx1.5_dt1_cfl0.9.npz');_,ids=cKDTree(fine['xy']).query(coarse['xy']);same=(coarse['values'][:,:,0]>.001)&(fine['values'][:,ids,0]>.001);dump(OUT/'validation/independent_grid_sensitivity.json',dict(case='V21_H08',common_wet_fraction=same.mean(),velocity_EPE_m_s=np.linalg.norm(coarse['values'][:,:,2:4]-fine['values'][:,ids,2:4],axis=-1)[same].mean(),depth_RMSE_m=np.sqrt(np.mean((coarse['values'][:,:,0]-fine['values'][:,ids,0])[same]**2)),interpretation='different actual reference mesh; numerical sensitivity, not physical truth uncertainty'))
if __name__=='__main__':run()
