from .common import *
import shutil
def prepare():
 root=OUT/'experiments/city';(root/'spatial').mkdir(exist_ok=True);(root/'transient').mkdir(exist_ok=True)
 src=V2/'experiments/hydrodynamics/city'
 for folder,names in {'spatial':['model_domain.json','terrain_samples.npz','model_buildings.npz'],'transient':['domain_geometry.json']}.items():
  for name in names:shutil.copy2(src/folder/name,root/folder/name)
 from shapely.geometry import Polygon,box
 geo=json.loads((root/'transient/domain_geometry.json').read_text(encoding='utf8'));dom=Polygon(geo['boundary'],geo['holes']);candidates=[box(x-1,y-1,x+1,y+1) for x in [35,45,55,25] for y in [30,25,35,40]];hole=next(p for p in candidates if dom.covers(p.buffer(.5)));geo['holes'].append(list(hole.exterior.coords)[:-1]);dump(root/'transient/modified_geometry.json',geo)
 jobs=[]
 for h in ['H06','H07','H08','H09','H10','H11']:
  for dx in ([3,1.5,1] if h in ['H08','H09'] else [3]):
   jobs.append(dict(id=f'{h}_ref',history=h,dx=dx,n=.03,amplitude=1.,lag=0.,geometry='barrier' if h=='H11' else 'original'))
   for kind in (['amplitude','delay','roughness'] if dx==3 else ['roughness']):
    for member in ([0,1,2] if dx==3 else [0]):
     amp=[.8,.7,.9][member] if kind=='amplitude' else 1.;lag=[12,8,16][member] if kind=='delay' else 0.;n=[.05,.04,.06][member] if kind=='roughness' else .03
     jobs.append(dict(id=f'{h}_{kind}_m{member}',history=h,dx=dx,n=n,amplitude=amp,lag=lag,geometry='barrier' if h=='H11' else 'original'))
 dump(OUT/'configs/city_jobs.json',jobs)
 source=(OLD/'src/independent_hydro_worker.py').read_text(encoding='utf8');source=source[:source.index("if __name__=='__main__':")];source=source.replace('import os,json,time','import os,json,time,sys\nJOB=json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))')
 source=source.replace("(.05 if scenario.startswith('V21_H08') else .04) if scenario.endswith('BG') else .03","JOB['n']")
 a=source.index('        def pulse(t):');b=source.index('        # Fixed synthetic',a)
 source=source[:a]+'''        def pulse(t):
            t=max(0,t-JOB['lag']);h=JOB['history']
            if h=='H06':return .035+.26*max(0,1-abs(t-55)/40)+.16*max(0,1-abs(t-125)/28)
            if h=='H07':return .035+.34*max(0,1-abs(t-95)/20)
            if h=='H08':return .03+(.22*min(1,max(0,(t-25)/25)) if t<100 else .22*np.exp(-(t-100)/22))
            if h=='H09':return .03+.16*max(0,1-abs(t-45)/22)+.29*max(0,1-abs(t-125)/38)
            if h=='H10':return .03+.25*min(1,max(0,(t-15)/35))*np.exp(-max(0,t-70)/60)
            if h=='H11':return .03+.19*max(0,1-abs(t-65)/35)+.23*max(0,1-abs(t-135)/25)
            raise ValueError(h)
'''+source[b:]
 source=source.replace("((1.0 if base=='V21_H08' else .85) if background else 1)","JOB['amplitude']")
 source=source.replace("geo=json.loads((OUT/'transient/domain_geometry.json').read_text(encoding='utf8'));", "geo=json.loads((OUT/'transient/domain_geometry.json').read_text(encoding='utf8'));\nif JOB.get('geometry')=='barrier':\n from shapely.geometry import Polygon,box\n dom=Polygon(geo['boundary'],geo['holes'])\n candidates=[box(x-1,y-1,x+1,y+1) for x in [35,45,55,25] for y in [30,25,35,40]]\n hole=next(p for p in candidates if dom.covers(p.buffer(.5)))\n geo['holes'].append(list(hole.exterior.coords)[:-1])\n (OUT/'transient/modified_geometry.json').write_text(json.dumps(geo),encoding='utf8')\n")
 source=source.replace(" from shapely.geometry import Polygon,box\n dom=Polygon(geo['boundary'],geo['holes'])\n candidates=[box(x-1,y-1,x+1,y+1) for x in [35,45,55,25] for y in [30,25,35,40]]\n hole=next(p for p in candidates if dom.covers(p.buffer(.5)))\n geo['holes'].append(list(hole.exterior.coords)[:-1])\n (OUT/'transient/modified_geometry.json').write_text(json.dumps(geo),encoding='utf8')"," geo=json.loads((OUT/'transient/modified_geometry.json').read_text(encoding='utf8'))")
 source+='\nif __name__=="__main__":run(JOB["id"],JOB["dx"])\n';(OUT/'src/city_worker.py').write_text(source,encoding='utf8');return jobs

def run(independent=False):
 init();jobs=prepare();root=OUT/'experiments/city';env={**os.environ,'HYDROFLOW_CITY_OUTPUT':str(root),'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}
 # Copy only identical historical references, never re-run or overwrite them.
 refs={'H06':V2/'experiments/hydrodynamics/city/transient/CEUS_H06_dx3_dt1_cfl0.9.npz','H07':V2/'experiments/hydrodynamics/city/transient/CEUS_H07_dx3_dt1_cfl0.9.npz','H08':OLD/'experiments/independent_validation/city/transient/V21_H08_dx3_dt1_cfl0.9.npz','H09':OLD/'experiments/independent_validation/city/transient/V21_H09_dx3_dt1_cfl0.9.npz'}
 for h,p in refs.items():
  dest=root/f'transient/{h}_ref_dx3_dt1_cfl0.9.npz'
  if not dest.exists():shutil.copy2(p,dest)
 fine=OLD/'experiments/independent_validation/city/transient/V21_H08_dx1.5_dt1_cfl0.9.npz';dest=root/'transient/H08_ref_dx1.5_dt1_cfl0.9.npz'
 if not dest.exists():shutil.copy2(fine,dest)
 with (OUT/('logs/city_independent_models.log' if independent else 'logs/city_models.log')).open('a',encoding='utf8') as log:
  for job in jobs:
   if (job['history'] in ['H10','H11'])!=independent:continue
   dest=root/f'transient/{job["id"]}_dx{job["dx"]:g}_dt1_cfl0.9.npz'
   if dest.exists():continue
   config=OUT/'configs/current_city_job.json';dump(config,job);r=subprocess.run([str(ROOT/'.venv-hydro-v1/Scripts/python.exe'),str(OUT/'src/city_worker.py'),str(config)],stdout=log,stderr=subprocess.STDOUT,env=env)
   if r.returncode:raise RuntimeError('City job failed '+str(job))
   print('CITY_MODEL',job['id'],job['dx'],flush=True)
if __name__=='__main__':run()
