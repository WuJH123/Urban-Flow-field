"""Exact candidate manifest and isolated extracted-package recomputation."""
from .common import *
import zipfile,tempfile,shutil

def pack():
 target=OUT/'HydroFlow-Bench-v0.2-candidate.zip';entries={}
 for name in ['audit','metadata','calibration','references','masks','native_vectors','velocity_fields','uncertainty','reconstruction','validation','benchmark','figures','reports']:
  for p in (OUT/name).rglob('*'):
   if not p.is_file() or p.name in ['release_reverification.json','release_manifest.json','stage_cache.json','cli_execution.json','offline_execution.json'] or p.suffix in ['.log','.part'] or 'verify_temp' in p.parts:continue
   entries[p.relative_to(OUT).as_posix()]=p
 for p in (OUT/'sources').rglob('*'):
  if p.is_file() and p.suffix.lower() in ['.json','.csv','.txt','.dat'] and p.stat().st_size<5e6:entries[p.relative_to(OUT).as_posix()]=p
 for p in (OUT/'literature').glob('*.csv'):entries[p.relative_to(OUT).as_posix()]=p
 for p in (OUT/'release').iterdir():
  if p.is_file() and p.name not in ['release_manifest.json']:entries[p.name]=p
 entries['verify_release.py']=Path(__file__).with_name('verify_science.py');entries['CODE_LICENSE.txt']=ROOT/'LICENSE-v0.2.txt';entries['configs/pilot_v02.yaml']=ROOT/'configs/pilot_v02.yaml'
 entries['USAGE_zh.md']=ROOT/'docs/pilot_v02_usage_zh.md';entries['requirements-pilot-v02.txt']=ROOT/'requirements-pilot-v02.txt'
 for folder in [ROOT/'scripts/pilot_v02',ROOT/'scripts/pilot']:
  for p in folder.glob('*.py'):entries['code/'+p.relative_to(ROOT).as_posix()]=p
 entries['code/run_pilot_v02.py']=ROOT/'run_pilot_v02.py'
 for p in (ROOT/'tests/v02').glob('*.py'):entries['code/tests/v02/'+p.name]=p
 manifest=dict(version='0.2',release_scope='CONDITIONAL_CANDIDATE_NOT_VALIDATED',raw_videos_included=False,raw_acquisition='Source DOI/version/member CRC/SHA metadata included; large L0 media fetched separately.',files=[dict(path=name,bytes=p.stat().st_size,sha256=sha(p)) for name,p in sorted(entries.items())],manifest_self_hash_excluded=True)
 dump(OUT/'release/release_manifest.json',manifest);dump(OUT/'reports/release_manifest.json',manifest)
 part=target.with_suffix('.part')
 with zipfile.ZipFile(part,'w',zipfile.ZIP_DEFLATED,compresslevel=4,allowZip64=True) as z:
  for name,p in sorted(entries.items()):z.write(p,name)
  z.write(OUT/'release/release_manifest.json','release_manifest.json')
 part.replace(target);(target.with_suffix('.zip.sha256')).write_text(sha(target)+'  '+target.name+'\n',encoding='ascii');print('PACKAGED',target.stat().st_size,'bytes',len(entries)+1,'members',flush=True);return target

def verify_package(path=None):
 target=Path(path) if path else OUT/'HydroFlow-Bench-v0.2-candidate.zip';base=OUT/'cache';base.mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='verify_temp_',dir=base) as name:
  temp=Path(name).resolve();assert temp.is_relative_to(base.resolve())
  with zipfile.ZipFile(target) as z:
   if z.testzip() is not None:raise IOError('ZIP CRC failure')
   for entry in z.infolist():
    candidate=(temp/entry.filename).resolve()
    if not candidate.is_relative_to(temp):raise ValueError('Unsafe archive member')
   z.extractall(temp)
  result=subprocess.run([sys.executable,'-I',str(temp/'verify_release.py'),str(temp)],cwd=temp,capture_output=True,text=True,encoding='utf8',timeout=600)
  if not result.stdout.strip():raise RuntimeError(result.stderr)
  report=json.loads(result.stdout);report.update(returncode=result.returncode,zip_sha256=sha(target),zip_bytes=target.stat().st_size,isolated_python=True,temp_directory_outside_project_products=True,stderr=result.stderr)
  dump(OUT/'validation/release_reverification.json',report)
  print('ISOLATED_VERIFY',report['engineering_status'],report['checks'],'checks',flush=True)
  if result.returncode:raise RuntimeError('Standalone package verification failed: '+str(report['failures'][:5]))
 return report
