from .common import *
from shapely.geometry import box
from shapely.ops import unary_union

def prepare():
    cases=[];base=ROOT/'local_validation_v1/sources/experiment'
    for phi,history in [(0,'HLSS'),(50,'HSLS'),(100,'HLLL')]:
        p=base/f'Phi{phi}_Inflow_Outflow_and_Stage_Hydrographs_{history}.tab';d=pd.read_csv(p,sep=';',skiprows=2,header=None).apply(pd.to_numeric,errors='coerce');t=d.iloc[:,0].to_numpy();qin=d.iloc[:,1].to_numpy()/1000;ok=np.isfinite(t)&np.isfinite(qin);a,b=t[ok][[0,-1]];tt=np.r_[a,np.arange(np.ceil(a),b,1.),b];qq=np.interp(tt,t[ok],qin[ok])
        streets=unary_union([box(0,0,5.4,.15),box(2.94,1.11,5.4,1.26),box(2.94,.15,3.09,3.2),box(4.65,.15,4.8,3.2)])
        fluid=streets
        if phi:
            inside=box(3.11,.17,4.63,1.09);gates=[box(3.84,.15,3.90,.17),box(3.84,1.09,3.90,1.11),box(3.09,.60,3.11,.66),box(4.63,.60,4.65,.66)];fluid=unary_union([streets,inside,*gates])
            if phi==50:fluid=fluid.difference(box(3.87-1.19/2,.63-.59/2,3.87+1.19/2,.63+.59/2))
        if fluid.geom_type!='Polygon':raise ValueError('Disconnected experimental geometry')
        cases.append(dict(case=f'BFH_Phi{phi}_{history}',phi=phi,history=history,split='development' if phi==0 else 'history_and_storage_holdout',source_file=str(p.relative_to(ROOT)),sha256=sha(p),boundary=np.asarray(fluid.exterior.coords)[:-1],holes=[np.asarray(r.coords)[:-1] for r in fluid.interiors],inflow_times_s=tt,inflow_m3_s=qq,t_start_s=a,t_end_s=b))
    dump(OUT/'configs/bfh_model_inputs.json',dict(source='Mejia-Morales2023 Fig3/Table1, accepted manuscript HAL04052550; BFHGO3 tables',source_pdf_sha256=sha(DATA/'metadata/bfh_paper_hal.pdf'),bed_slope_x=.0012,roughness_n=.008,roughness_source='finite Manning approximation for smooth PVC; not calibrated certainty',dx_m=.10,CFL=.8,initial_depth_m=.002,gauge_xy=[[3.690,.075],[4.050,1.185],[3.015,.810],[4.725,.810],[3.230,.630],[4.510,.630],[1.940,.075],[5.250,.075],[5.250,1.185],[4.725,3.050],[3.015,3.050]],cases=cases,limitations=['leading/trailing Qin below meter range missing: simulate only finite input interval','initial thin layer conditional; no measured complete initial field','gate centers digitized as wall midpoints from Fig3: dimensions not independently surveyed','source accepted manuscript dimensions used; 5.4x3.2 modeled subdomain, not whole platform','h/Q instrument comparison only; PIV surface not depth-average']))

def run():
    prepare();out=OUT/'experiments/hydrodynamics/bfh';out.mkdir(exist_ok=True)
    with (OUT/'logs/bfh_solver.log').open('w',encoding='utf8') as f:r=subprocess.run([str(ROOT/'.venv-hydro-v1/Scripts/python.exe'),str(OUT/'src/bfh_worker.py'),str(OUT/'configs/bfh_model_inputs.json'),str(out)],stdout=f,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError('BFH worker failed; see log')
    cfg=json.loads((OUT/'configs/bfh_model_inputs.json').read_text(encoding='utf8'));metrics=[];matched=[]
    for case in cfg['cases']:
        p=out/(case['case']+'.npz');z=load(p);raw=pd.read_csv(ROOT/case['source_file'],sep=';',skiprows=2,header=None).apply(pd.to_numeric,errors='coerce');t=raw.iloc[:,0].to_numpy();good=np.isfinite(t);t=t[good];raw=raw.loc[good];st=z['times']
        for k in range(11):
            ref=np.interp(st,t,raw.iloc[:,k+6].to_numpy()/1000);pred=z['depth'][:,k];m=np.isfinite(ref)&np.isfinite(pred)&(st>st[0]+10);diff=pred[m]-ref[m];metrics.append(dict(case=case['case'],split=case['split'],quantity=['PRS','PLS','PUS','PDS','PBU','PBD','Pin','Pout1','Pout2','Pout3','Pout4'][k],unit='m',n=int(m.sum()),MAE=float(abs(diff).mean()) if len(diff) else None,RMSE=float(np.sqrt(np.mean(diff**2))) if len(diff) else None,bias=float(diff.mean()) if len(diff) else None,reference_mean=float(ref[m].mean()) if m.any() else None,initial_10s_excluded=True))
            for i in np.flatnonzero(m):matched.append(dict(case=case['case'],quantity=metrics[-1]['quantity'],time_s=st[i],predicted=pred[i],reference=ref[i],unit='m'))
        for k in range(4):
            ref=np.interp(st,t,raw.iloc[:,k+2].to_numpy()/1000);pred=z['Qout'][:,k];m=np.isfinite(ref)&(st>st[0]+10);diff=pred[m]-ref[m];metrics.append(dict(case=case['case'],split=case['split'],quantity=f'Qout{k+1}',unit='m3/s',n=int(m.sum()),MAE=float(abs(diff).mean()) if len(diff) else None,RMSE=float(np.sqrt(np.mean(diff**2))) if len(diff) else None,bias=float(diff.mean()) if len(diff) else None,reference_mean=float(ref[m].mean()) if m.any() else None,initial_10s_excluded=True))
    table(OUT/'tables/bfh_model_metrics.csv',metrics);table(OUT/'data_processed/bfh_model_reference_pairs.parquet',matched);print('BFH_MODEL',len(metrics),flush=True)
if __name__=='__main__':run()
