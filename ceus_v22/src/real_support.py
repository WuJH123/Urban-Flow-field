"""Full source-supported laboratory audit. No writing into earlier products."""
from .common import *
from ceus_v21.src.bfh import prediction

def prepare_models():
 cfg=json.loads((OLD/'configs/bfh_velocity_model_inputs.json').read_text(encoding='utf8'));cases=[];support=[]
 for phi in [0,50,100,75]:
  template=json.loads((V2/'configs/bfh_model_inputs.json').read_text(encoding='utf8'))
  base=next((c for c in template['cases'] if c['phi']==phi),None)
  if base is None:
   base=dict(cfg['cases'][1]);base['phi']=phi
   # Actual source geometry for unused storage configuration is required; do not substitute another storage geometry.
   base=None
  if base is None:continue
  qp=ROOT/f'local_validation_v1/sources/experiment/Phi{phi}_Inflow_Outflow_and_Stage_Hydrographs_HLSS.tab';up=ROOT/f'local_validation_v1/sources/experiment/Phi{phi}_U_InflowHydrograph_HLSS.tab';q=pd.read_csv(qp,sep=';',skiprows=2,header=None).apply(pd.to_numeric,errors='coerce');u=pd.read_csv(up,sep=';',skiprows=2,header=None).apply(pd.to_numeric,errors='coerce');g=q[q[1].notna()];t=g[0].to_numpy();v=g[1].to_numpy()/1000;end=float(u.loc[u[[1,2]].notna().any(axis=1),0].max()+3);pick=np.unique(np.r_[np.arange(0,len(t),25),len(t)-1]);
  for tail in ['zero','hold']:
   tt=np.r_[0,t[pick],t[-1]+.02,end];vv=np.r_[0,v[pick],0 if tail=='zero' else v[-1],0 if tail=='zero' else v[-1]];c=dict(base);c.update(case=f'Phi{phi}_{tail}',inflow_times_s=tt,inflow_m3_s=vv,t_start_s=0.,t_end_s=end);cases.append(c)
  support.append(dict(phi=phi,inflow_start=t[0],inflow_end=t[-1],velocity_end=end-3,missing_tail_s=end-3-t[-1],tail_not_measured=True,source_sha256=sha(qp),source_basis='original paper2.4 no baseflow, almost nil residual velocity; both extrapolation hypotheses explicitly conditional'))
 cfg['cases']=cases;dump(OUT/'configs/bfh_full_models.json',cfg);table(OUT/'tables/bfh_forcing_support.csv',support);worker=(OLD/'src/bfh_velocity_worker.py').read_text(encoding='utf8');(OUT/'src/bfh_full_worker.py').write_text(worker,encoding='utf8');return cfg

def models():
 prepare_models();folder=OUT/'experiments/real/bfh_models';folder.mkdir(exist_ok=True)
 with (OUT/'logs/bfh_full_models.log').open('w',encoding='utf8') as f:r=subprocess.run([str(ROOT/'.venv-hydro-v1/Scripts/python.exe'),str(OUT/'src/bfh_full_worker.py'),str(OUT/'configs/bfh_full_models.json'),str(folder)],stdout=f,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError('BFH full support model failed')

def bfh_data(phi,tail,alpha,anchor):
 d=pd.read_csv(ROOT/f'local_validation_v1/sources/experiment/Phi{phi}_U_InflowHydrograph_HLSS.tab',sep=';',skiprows=2,header=None).apply(pd.to_numeric,errors='coerce');z=load(OUT/f'experiments/real/bfh_models/Phi{phi}_{tail}.npz');t=[];loc=[];ref=[];bg=[]
 for j in [0,1]:
  good=d[0].notna()&d[j+1].notna();g=d[good].iloc[::50];speed=np.linalg.norm(z['depth_average_velocity'][:,j],axis=-1)
  for row in g.itertuples(index=False,name=None):
   a=row[0]-1+anchor;b=row[0]+1+anchor
   if a<z['times'][0] or b>z['times'][-1]:raise ValueError('New model still truncates actual source support')
   knots=np.r_[a,z['times'][(z['times']>a)&(z['times']<b)],b];bg.append(alpha*np.trapezoid(np.interp(knots,z['times'],speed),knots)/2);t.append(row[0]);loc.append(j);ref.append(row[j+1])
 return np.array(t),np.array(loc),np.array(ref),np.array(bg)

def run(include_holdout=False):
 init();rows=[];spatial=pd.read_csv(OLD/'tables/liege_layout_fusion_metrics.csv');spatial['facility']='LIEGE';spatial['stage']='steady';spatial['ce_scope']='source extent conflict, not uniquely repaired';spatial['array_file']=spatial.apply(lambda r:f'experiments/real/legacy_liege/{r.layout}_{r.task}_{r.alpha_case}.npz',axis=1)
 import shutil
 dest=OUT/'experiments/real/legacy_liege';dest.mkdir(exist_ok=True)
 for p in (OLD/'experiments/liege_fusion').glob('*.npz'):
  if not (dest/p.name).exists():shutil.copy2(p,dest/p.name)
 table(OUT/'tables/liege_full_support.csv',spatial);groups=[]
 for exclude in [False,True]:
  q=spatial[(spatial.layout!='CO')&((spatial.layout!='CE') if exclude else True)]
  for keys,g in q.groupby(['task','alpha_case','method']):groups.append(dict(task=keys[0],alpha_case=keys[1],method=keys[2],exclude_CE=exclude,layouts=len(g),mean_gain=g.gain.mean(),minimum_gain=g.gain.min(),maximum_gain=g.gain.max(),positive_layouts=int((g.gain>0).sum())))
 table(OUT/'tables/surface_conversion_robustness.csv',groups)
 # Read actual source structural metadata and source per-view support, never fit axes by velocity error.
 import h5py
 cp=ROOT/'pilot_v02/sources/liege/Dataset 2/Dataset 2/Config_CE.h5'
 with h5py.File(cp) as f:shape=f['CE/Vx'].shape;keys=list(f['CE'].keys())
 dump(OUT/'validation/CE_coordinate_identity.json',dict(shape=shape,source_keys=keys,coordinate_arrays_present=any(k.lower() in ['x','y','x_m','y_m'] for k in keys),source_range_x=[.2,2.7],range_implied_by_shape_and_1cm=[.2,.2+(shape[0]-1)*.01],status='UNRESOLVED_SOURCE_METADATA; include/exclude CE comparison mandatory',no_error_minimization_registration=True))
 import zipfile,xml.etree.ElementTree as ET
 supports=[];ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
 for p in (ROOT/'pilot_v02/sources/liege').rglob('*rapport.xlsx'):
  if len(supports)>=60:break
  try:
   with zipfile.ZipFile(p) as zz:
    shared=[]
    if 'xl/sharedStrings.xml' in zz.namelist():shared=[''.join(e.itertext()) for e in ET.fromstring(zz.read('xl/sharedStrings.xml'))]
    for name in zz.namelist():
     if name.startswith('xl/worksheets/sheet') and name.endswith('.xml'):
      for rr in ET.fromstring(zz.read(name)).findall('.//m:row',ns):
       cells=[]
       for cell in rr:
        v=cell.find('m:v',ns);text=v.text if v is not None else ''.join(cell.itertext())
        if cell.get('t')=='s' and text is not None:text=shared[int(text)]
        if text:cells.append(text)
       text=' | '.join(cells)
       if any(k in text.lower() for k in ['interrog','search','spatial','resolution','correlation','water','surface','zone','taille','chelle']):supports.append(dict(file=str(p.relative_to(ROOT)),sheet=name,source_record=text[:800]))
  except Exception as e:supports.append(dict(file=str(p.relative_to(ROOT)),source_record=type(e).__name__))
 table(OUT/'tables/source_PIV_support_audit.csv',supports or [dict(status='No local source rapports accessible')])
 alphas=json.loads((OLD/'configs/frozen_real_fusion.json').read_text(encoding='utf8'))['alpha_values'];lt=30.
 for phi in ([75] if include_holdout else [0,50,100]):
  if not (OUT/f'experiments/real/bfh_models/Phi{phi}_zero.npz').exists():continue
  for tail in ['zero','hold']:
   for aname,alpha in alphas:
    for anchor in [-1,0,1]:
     t,loc,ref,bg=bfh_data(phi,tail,alpha,anchor);edges=np.arange(np.floor(t.min()/40)*40,np.ceil(t.max()/40)*40+40,40);predictions={m:bg.copy() for m in ['background','time_linear','residual_update','topology_fusion']}
     for mode in ['CAUSAL','OFFLINE']:
      out={m:bg.copy() for m in predictions}
      for lo,hi in zip(edges[:-1],edges[1:]):
       test=(t>=lo)&(t<hi);eligible=~((t+2>=lo)&(t-2<hi));ids=np.sort(np.r_[*[np.flatnonzero(eligible&(loc==j))[::5] for j in [0,1]]])
       if not test.any():continue
       for method in out:
        pred,_=prediction(method,t,loc,ref,bg,ids,lt,.1,mode);out[method][test]=pred[test]
      name=f'bfh_Phi{phi}_{tail}_{aname}_anchor{anchor}_{mode}';file=save_sample('real/'+name+'.npz',time=t,location=loc,reference=ref,background=bg,**{m:v for m,v in out.items() if m!='background'})
      for j in [0,1]:
       mm=loc==j;peak=t[np.flatnonzero(mm)[np.argmax(ref[mm])]]
       for phase in ['full','rising','peak','recession']:
        mask=mm & (np.ones(len(t),bool) if phase=='full' else t<peak-10 if phase=='rising' else abs(t-peak)<=10 if phase=='peak' else t>peak+10)
        if not mask.any():continue
        for method,pred in out.items():
         mae=np.mean(abs(pred[mask]-ref[mask]));base=np.mean(abs(bg[mask]-ref[mask]));rows.append(dict(facility='BFHGO3',case=f'Phi{phi}',tail=tail,alpha_case=aname,alpha=alpha,anchor_s=anchor,mode=mode,method=method,stage=phase,location=j,n_targets=int(mask.sum()),t_start=t[mask].min(),t_end=t[mask].max(),EPE=mae,RMSE=np.sqrt(np.mean((pred[mask]-ref[mask])**2)),reference_RMS=np.sqrt(np.mean(ref[mask]**2)),normalized_RMSE=np.sqrt(np.mean((pred[mask]-ref[mask])**2))/max(np.sqrt(np.mean(ref[mask]**2)),1e-9),background_EPE=base,gain=1-mae/base,array_file=file,full_source_velocity_retained=True,forcing_tail_certification='conditional continuation, not observed forcing'))
  print('FULL_SUPPORT',phi,flush=True)
 table(OUT/('tables/independent_BFH_full_support.csv' if include_holdout else 'tables/bfh_full_support.csv'),rows)
 table(OUT/('tables/final_public_experiment_holdout.csv' if include_holdout else 'tables/real_experiment_full_support.csv'),pd.DataFrame(rows) if include_holdout else pd.concat([spatial,pd.DataFrame(rows)],ignore_index=True))

if __name__=='__main__':models();run()
