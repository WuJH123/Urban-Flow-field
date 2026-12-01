from .common import *
import zipfile,io,platform,psutil,shutil
import xarray as xr
from .numerics import metrics

def freeze(cfg):
 init_dirs();frozen=OUT/'metadata/v01_frozen_files.json'
 if not frozen.exists():dump(frozen,[{'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(V01.rglob('*')) if p.is_file()])
 original=[{'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted((ROOT/'data/raw').rglob('*')) if p.is_file()]
 env=dict(current_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),v01_commit='694735d86e4931e99acde46e2f77e8c714cd172b',python=sys.version,platform=platform.platform(),cpu_logical=psutil.cpu_count(),cpu_physical=psutil.cpu_count(logical=False),ram_bytes=psutil.virtual_memory().total,disk_free_bytes=shutil.disk_usage(ROOT).free,ffmpeg=subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0],ffprobe=subprocess.check_output(['ffprobe','-version'],text=True).splitlines()[0],v01_zip_sha256=sha(V01/'HydroFlow-Bench-v0.1-candidate.zip'),config=cfg,config_sha256=signature(cfg),raw_files=original)
 dump(OUT/'metadata/baseline_freeze.json',env)
 subprocess.run([sys.executable,'-m','pip','freeze'],stdout=(OUT/'metadata/environment-lock.txt').open('w'),check=True)
 dump(OUT/'metadata/task_graph.json',{'P00':[],'P01':['P00'],'P02':['P01'],'P03':['P01'],'P04':['P01'],'P05':['P01'],'P06':['P02','P04'],'P07':['P01'],'P08':['P06'],'P09':['P08'],'P10':['P02','P04','P07'],'P11':['P09','P10'],'P12':['P11']})


def audit(cfg):
 p=V01/'HydroFlow-Bench-v0.1-candidate.zip';checks=[]
 with zipfile.ZipFile(p) as z:
  bad=z.testzip();manifest=json.loads(z.read('manifest.json'));names=set(z.namelist());actual={n for n in names if not n.endswith('/') and n!='manifest.json'};expected={v['path'] for v in manifest}
  checks.append(dict(check='zip_crc',passed=bad is None));checks.append(dict(check='manifest_exact_members',passed=actual==expected,extra=sorted(actual-expected),missing=sorted(expected-actual)))
  failures=[r['path'] for r in manifest if hashlib.sha256(z.read(r['path'])).hexdigest()!=r['sha256']];checks.append(dict(check='all_member_sha256',passed=not failures,failures=failures))
  inv=pd.read_csv(io.BytesIO(z.read('data_product_inventory.csv')))
  inventory=[]
  for _,row in inv.iterrows():
   local=V01/row['path'];pattern=str(row['path']).replace('velocity_fields/','data/').replace('native_vectors/','data/')
   packaged=any(n==pattern or n.startswith(pattern.rstrip('/')+'/') for n in names)
   inventory.append(dict(local_path=row['path'],local_exists=local.exists(),in_release_zip=packaged,availability='packaged' if packaged else 'local_rebuildable_not_packaged'))
  table(OUT/'audit/v01_inventory_scope.csv',inventory)
 report=[];native=np.load(V01/'references/bodart_unique.npz');native_velocity=native['velocity'];xs=np.unique(native['xy'][:,0]);ys=np.unique(native['xy'][:,1]);from scipy.interpolate import RegularGridInterpolator
 for case in ['01_particles','01_mesh']:
  for method in ['openpiv','farneback']:
   d=xr.open_zarr(V01/'velocity_fields'/case/method/'pairs.zarr').load();ref=[]
   points=np.c_[d.world_y.values.ravel(),d.world_x.values.ravel()]
   for i in range(d.sizes['time']):ref.append(RegularGridInterpolator((ys,xs),native_velocity[i].reshape(len(ys),len(xs),2),bounds_error=False,fill_value=np.nan)(points).reshape(*d.valid.shape[1:],2))
   r=np.stack(ref);test=d.t_start.values>=2;m=metrics(d.velocity.values[test],r[test],d.valid.values[test],d.water_mask.values)
   mask=d.valid.values[test]&np.isfinite(r[test]).all(-1);dt=(d.t_end.values-d.t_start.values)[test,None,None]
   ee=np.linalg.norm(d.velocity.values[test]-r[test],axis=-1)*dt/d.attrs['scale_m_per_pixel'];m['epe_under_1px_fraction']=float((ee[mask]<1).mean());m.update(sequence=case,method=method,ref_recomputed_from_original_array=True)
   report.append(m)
 time=[]
 for test in [1,4]:
  for method in ['openpiv','farneback']:
   d=xr.open_zarr(V01/'velocity_fields'/f'washtreet_test{test}'/method/'pairs.zarr');r=dict(test=test,method=method,pairs=d.sizes['time'],frames=d.sizes['time']+1,duration_s=float(d.t_end.max()-d.t_start.min()),valid_fraction=float(d.valid.mean()),windows={})
   for length in [.5,1.,2.]:
    w=xr.open_zarr(V01/'velocity_fields'/f'washtreet_test{test}'/method/f'velocity_{str(length).replace(".","p")}s.zarr');r['windows'][str(length)]=dict(count=w.sizes['time'],lengths=(w.t_end-w.t_start).values.tolist(),support_min=float(w.time_coverage.min()),support_max=float(w.time_coverage.max()))
   time.append(r)
 table(OUT/'audit/v01_recomputed_metrics.csv',report)
 dump(OUT/'audit/v01_reproduction_report.json',dict(status='PASS' if all(c['passed'] for c in checks) else 'FAIL',engineering_checks=checks,metrics=report,washtreet_time_support=time,inventory_local_count=len(inventory),inventory_packaged_count=sum(x['in_release_zip'] for x in inventory),scientific_note='v01 inventory mixes local and packaged scope; v02 package manifest must use archive-relative exact paths. Two-second products have one 2s window, not a 60s sequence.',v01_physical_validation_passed=False))
 print('AUDIT_V01',len(report),'independent metric recalculations',flush=True)
