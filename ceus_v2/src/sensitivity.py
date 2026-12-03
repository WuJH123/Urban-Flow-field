from .common import *
import concurrent.futures

def run():
    jobs=[];python=str(ROOT/'.venv-hydro-v1/Scripts/python.exe')
    for source,settings in [('bfh',[(.07,1,.8),(.10,.5,.8),(.10,1,.4)]),('liege',[(.04,1,.8),(.08,.5,.8),(.08,1,.4)])]:
        for dx,dt,cfl in settings:jobs.append((source,dx,dt,cfl))
    def one(job):
        source,dx,dt,cfl=job
        with (OUT/f'logs/{source}_sensitivity_{dx}_{dt}_{cfl}.log').open('w',encoding='utf8') as f:
            r=subprocess.run([python,str(OUT/f'src/{source}_worker.py'),str(OUT/f'configs/{source}_model_inputs.json'),str(OUT/f'experiments/hydrodynamics/{source}'),str(dx),str(dt),str(cfl)],stdout=f,stderr=subprocess.STDOUT)
        print('SENSITIVITY',source,dx,dt,cfl,r.returncode,flush=True)
        return dict(source=source,dx=dx,dt=dt,cfl=cfl,returncode=r.returncode)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:status=list(ex.map(one,jobs))
    table(OUT/'validation/physical_sensitivity_execution.csv',status);rows=[]
    for source in ['bfh','liege']:
        root=OUT/f'experiments/hydrodynamics/{source}';base=load(root/('BFH_Phi0_HLSS.npz' if source=='bfh' else 'CO_n0.008_dx0.08.npz'));variants=list(root.glob('BFH_Phi0_HLSS_dx*.npz')) if source=='bfh' else [p for p in root.glob('CO_n0.008*.npz') if p.name!='CO_n0.008_dx0.08.npz']
        for p in variants:
            z=load(p);idx=np.abs(z['times'][:,None]-base['times'][None]).argmin(0);k='depth' if source=='bfh' else 'gauge_depth';q='Qout' if source=='bfh' else 'outlet_Q';dh=z[k][idx]-base[k];dq=z[q][idx]-base[q];rows.append(dict(source=source,file=p.name,depth_gauge_RMS_difference_m=float(np.sqrt(np.nanmean(dh**2))),outlet_Q_RMS_difference_m3_s=float(np.sqrt(np.mean(dq**2))),interpretation='mesh/output_dt/internal_CFL sensitivity, not a probability uncertainty bound'))
    table(OUT/'tables/physical_numerical_sensitivity.csv',rows)
if __name__=='__main__':run()
