"""Read-only reuse of frozen hydraulic/visual assets; engineering experiments only."""
from pathlib import Path
import numpy as np,pandas as pd,json,yaml,hashlib,datetime,subprocess,sys
from shapely.geometry import Polygon,LineString,Point
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'ceus_final/engineering_implications'
FINAL=ROOT/'ceus_final';V22=ROOT/'ceus_v22';V21=ROOT/'ceus_v21'
def init():
 for s in ['configs','metadata','experiments/contexts','experiments/predictions','experiments/inputs','tables','maps','figures','reports','manuscript','logs','tests','validation']:(OUT/s).mkdir(parents=True,exist_ok=True)
def load(p):
 with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def dump(p,x):
 Path(p).parent.mkdir(parents=True,exist_ok=True);Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2,default=lambda x:x.item() if hasattr(x,'item') else str(x)),encoding='utf8',newline='\n')
def table(name,rows):
 d=rows if isinstance(rows,pd.DataFrame) else pd.DataFrame(rows);d.to_csv(OUT/'tables'/f'{name}.csv',index=False);return d
def write(name,s):
 p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s.strip()+'\n',encoding='utf8',newline='\n')
def cases():return [dict(history=h,kind=k,id=f'{h}_{k}') for h in ['H06','H07','H08','H09','H10','H11'] for k in ['amplitude','delay','roughness']]+[dict(history=h,kind=k,id=f'{h}_{k}') for h in ['J01','J02'] for k in ['amplitude','roughness']]
def context(case):
 h,k=case['history'],case['kind'];p=OUT/f'experiments/contexts/{h}_{k}.npz'
 if p.exists():z=load(p)
 elif h.startswith('H'):
  z=load(V22/f'experiments/value/{h}_{k}_dx3_fixed_r24_effective_empirical.npz');z={q:z[q] for q in ['background','reference','weights','xy','times','ensemble']};np.savez_compressed(p,**z)
 else:
  from ceus_v22.src.city_experiments import field_at
  root=FINAL/'experiments/controlled_city/transient';b=load(root/f'{h}_{k}_m0_dx3_dt1_cfl0.9.npz');r=load(root/f'{h}_ref_dx3_dt1_cfl0.9.npz');g=json.loads((root/'domain_geometry.json').read_text(encoding='utf8'));dom=Polygon(g['boundary'],g['holes']);ids=np.arange(0,len(b['xy']),int(np.ceil(len(b['xy'])/60)));xy=b['xy'][ids];ts=np.arange(0,181,2.);bg=field_at(b,xy,ts,dom);ref=field_at(r,xy,ts,dom);ens=np.stack([field_at(load(root/f'{h}_{k}_m{j}_dx3_dt1_cfl0.9.npz'),xy,ts,dom)[:,:,2:4] for j in [0,1,2]]);tw=np.full(len(ts),2.);tw[[0,-1]]=1;z=dict(background=bg[:,:,2:4],reference=ref[:,:,2:4],weights=tw[:,None]*b['area'][ids][None]*(bg[:,:,0]>.002),xy=xy,times=ts,ensemble=ens);np.savez_compressed(p,**z)
 gp=(FINAL/'experiments/controlled_city/transient/domain_geometry.json') if h.startswith('J') else V22/'experiments/city/transient'/('modified_geometry.json' if h=='H11' else 'domain_geometry.json');g=json.loads(gp.read_text(encoding='utf8'));return z,Polygon(g['boundary'],g['holes'])
def nested_order(n,seed=23051):return np.random.default_rng(seed).permutation(n)
def take(q,n):return q.iloc[nested_order(len(q))[:n]].copy().reset_index(drop=True)
def union_duration(starts,ends):
 pairs=sorted(zip(starts,ends));total=0.;hi=-np.inf
 for a,b in pairs:
  if b<=a:continue
  total+=max(0.,b-max(a,hi));hi=max(hi,b)
 return total
def coverage(q,z):
 if q.empty:return dict(node_ever_observed_fraction=0.,target_area_ever_represented_fraction=0.,time_union_fraction=0.,target_area_time_support_fraction=0.,actual_optical_footprint_area_fraction=np.nan)
 ids=q.node_id.to_numpy(int);area=np.max(z['weights'],axis=0)/2;dur=np.zeros(len(area))
 for j,g in q.groupby('node_id'):dur[int(j)]=union_duration(g.t_start_s,g.t_end_s)
 return dict(node_ever_observed_fraction=len(np.unique(ids))/len(area),target_area_ever_represented_fraction=area[np.unique(ids)].sum()/area.sum(),time_union_fraction=union_duration(q.t_start_s,q.t_end_s)/(z['times'][-1]-z['times'][0]),target_area_time_support_fraction=np.dot(area,dur)/(area.sum()*(z['times'][-1]-z['times'][0])),actual_optical_footprint_area_fraction=np.nan)
def metric(p,r,b,w):
 p=np.asarray(p,float);r=np.asarray(r,float);b=np.asarray(b,float);w=np.asarray(w,float);e=np.linalg.norm(p-r,axis=-1);be=np.linalg.norm(b-r,axis=-1);ok=(w>0)&np.isfinite(e)&np.isfinite(be)
 if not ok.any():return dict(EPE=np.nan,background_EPE=np.nan,gain=np.nan)
 wn=w[ok]/w[ok].sum();ep=wn@e[ok];bp=wn@be[ok];need=(r-b)[ok];delta=(p-b)[ok];R=np.sum(wn*np.sum(need*need,-1));D=np.sum(wn*np.sum(delta*delta,-1));dot=np.sum(wn*np.sum(need*delta,-1));return dict(EPE=ep,background_EPE=bp,absolute_improvement_m_s=bp-ep,gain=1-ep/bp if bp>0 else np.nan,absolute_squared_gain=R-np.sum(wn*e[ok]**2),q=np.sqrt(D/R) if R>0 else np.nan,alignment=dot/np.sqrt(R*D) if R*D>0 else np.nan,G_MSE=(2*dot-D)/R if R>0 else np.nan)
def audit():
 init();p=OUT/'configs/engineering_experiment_design.yaml'
 if not p.exists():p.write_text(yaml.safe_dump(dict(frozen_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),scope='Retrospective engineering resource comparison; no new predictor, human annotation or hydraulic simulation',cases=cases(),allocation=dict(budgets=[30,60,120],mobile_fraction=[0,.25,.5,.75,1],resource=['effective','attempts'],quality=['ideal','empirical'],methods=['V1','V2'],revisit_s=24,max_J_budget=60,nesting='seed23051 permutation within each source pool, nested prefixes',fixed_layout='published frozen source fixed location, not claimed optimized',cost='vector budget is a proxy, not equal device/capital/travel cost'),quality=dict(observations=[15,30,60,120],image_cases=['CEUS_H06','CEUS_H07'],tiers=['O0','O1','O2','O3','O5','X_idealmotion_estpose','X_idealmotion_bg','X_truepose_bg'],comparison='same common query IDs, source operators and frozen updater; oracle improvements are capacity bounds'),anchors=dict(histories=['H08','H09','J01','J02'],kinds=['amplitude','roughness'],base_N=30,additional_N=8,independent_sd_m_s=[.001,.01,.05],visual_noise_sd_m_s=.01,common_bias='sqrt H04 shared variance, common controlled camera group',seed=23053,same_source_repeat='exact repeated errors, correlated likelihood; no fake independent noise',independence='ordinary fixed camera retains shared error; independent anchor has separate error'),street=dict(source='actual IGN road centerlines clipped to model; controlled corridors for J geometry',reference_error_groups='post-evaluation only, P75 high-error street group',direction_speed_floor_m_s=.001,selection='map/background only, no test reference selection'),statistics='hydraulic process/layout groups, not vector-level independent flood events',no_new_field_certification=True),allow_unicode=True,sort_keys=False),encoding='utf8',newline='\n')
 manifest=OUT/'metadata/historical_sha256.json'
 if not manifest.exists():
  files=[x for x in FINAL.rglob('*') if x.is_file() and 'engineering_implications' not in x.parts and not any(t in x.parts for t in ['release','logs','historical_readback','__pycache__']) and x.suffix not in ['.msh','.pyc']];dump(manifest,{str(x.relative_to(ROOT)):sha(x) for x in files})
 assets=[];checks=[]
 for case in cases():
  z,dom=context(case)
  for st in ['fixed','moving']:
   old=FINAL/f'experiments/independent/{case["id"]}_{st}_ideal.npz' if case['history'].startswith('J') else V22/f'experiments/value/{case["id"]}_dx3_{st}_r24_effective_ideal.npz';v=load(old)
   for m in ['V1','V2']:
    result=metric(v[m],v['reference'],v['background'],v['weights']);checks.append(dict(case=case['id'],strategy=st,method=m,**result))
   cov=len(np.unique(v['obs_nodes']))/z['background'].shape[1];assets.append(dict(case=case['id'],strategy=st,array_file=str(old.relative_to(ROOT)),sha256=sha(old),n_nodes=z['background'].shape[1],n_observations=len(v['obs_nodes']),historical_spatial_coverage=cov,actual_definition='unique observed target nodes / sampled candidate target nodes; NOT whole wet-domain or optical area',reference_consistent=np.allclose(v['reference'],z['reference']),background_consistent=np.allclose(v['background'],z['background']),time_support='0.25s measurement intervals;0..180s model',coordinates='EPSG2154 transform for H; controlled local metres for J'))
 pd.DataFrame(assets).to_csv(OUT/'metadata/reusable_assets.csv',index=False);dump(OUT/'reports/historical_result_check.json',dict(recomputed=checks,all_reference_background_consistent=all(x['reference_consistent'] and x['background_consistent'] for x in assets),note='Historical coverage is node fraction, not area coverage; full optical footprint unavailable'))
 print('AUDIT',len(assets),'pools',len(checks),'actual historical losses',flush=True)
