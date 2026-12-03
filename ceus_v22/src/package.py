"""Research evidence archive, not a newly certified velocity dataset."""
from .common import *
import zipfile,uuid,sys
def build():
 paths=[]
 for folder in ['src','configs','tables','reports','metadata','validation','manuscript','figures','tests','references']:
  paths += [p for p in (OUT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'checkpoints' not in p.parts and p.name not in ['git_sync.json','package_verification.json','readback_execution.json']]
 for folder in ['real','value','mechanism','vision']:
  paths += list((OUT/'experiments'/folder).rglob('*.npz'))
 for name in ['README.md','LICENSE_AND_ATTRIBUTION.md','requirements-readback.txt']:paths.append(OUT/name)
 entries={p.relative_to(OUT).as_posix():p for p in sorted(set(paths))};entries['readback.py']=OUT/'src/readback.py';manifest=dict(kind='focused research evidence, not dataset release',git_commit=git('rev-parse','HEAD'),files=[dict(path=n,bytes=p.stat().st_size,sha256=sha(p)) for n,p in entries.items()],full_raw_regeneration_requires_registered_external_inputs=True,no_public_DOI=True);dump(OUT/'release/release_manifest.json',manifest);path=OUT/'release/HydroFlow-CEUS-v2.2-research-evidence.zip'
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
  for name,p in entries.items():z.write(p,name)
  z.write(OUT/'release/release_manifest.json','release_manifest.json')
 return verify(path)
def verify(path=None):
 path=Path(path or OUT/'release/HydroFlow-CEUS-v2.2-research-evidence.zip');dest=OUT/'release'/('isolation_'+uuid.uuid4().hex[:12]);dest.mkdir();assert dest.resolve().is_relative_to((OUT/'release').resolve())
 with zipfile.ZipFile(path) as z:
  for name in z.namelist():
   if not (dest/name).resolve().is_relative_to(dest.resolve()):raise ValueError('Unsafe archive member')
  z.extractall(dest)
 m=json.loads((dest/'release_manifest.json').read_text(encoding='utf8'));bad=[r['path'] for r in m['files'] if not (dest/r['path']).exists() or sha(dest/r['path'])!=r['sha256']];marker=dest/'validation/readback_execution.json'
 if marker.exists():marker.unlink()
 r=subprocess.run([sys.executable,'-I',str(dest/'readback.py'),str(dest)],cwd=dest,capture_output=True,text=True,encoding='utf8');(OUT/'logs/package_readback.log').write_text((r.stdout or '')+'\n'+(r.stderr or ''),encoding='utf8');fresh=marker.exists();execution=json.loads(marker.read_text(encoding='utf8')) if fresh else None;numeric=json.loads((dest/'validation/numeric_readback.json').read_text(encoding='utf8')) if r.returncode==0 and fresh else None;report=dict(path=str(path),bytes=path.stat().st_size,sha256=sha(path),manifest_files=len(m['files']),hash_mismatches=bad,isolated_directory=str(dest),isolated_returncode=r.returncode,fresh_readback_execution=execution,numeric_readback=numeric,passed=not bad and r.returncode==0 and fresh and numeric['failed']==0,publicly_archived=False);dump(OUT/'validation/package_verification.json',report);print(json.dumps(report));return report
if __name__=='__main__':
 r=build();raise SystemExit(not r['passed'])
