"""Build a local review candidate and verify in a fresh, self-contained directory."""
from .common import *
import zipfile,uuid,sys

def build():
 init();paths=[]
 for folder in ['metadata','configs','tables','reports','manuscript','validation','experiments','figures','src','tests']:
  paths.extend(p for p in (OUT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'checkpoints' not in p.parts and p.name not in ['package_verification.json','git_sync.json'])
 paths.extend(OUT/name for name in ['README.md','LICENSE_AND_ATTRIBUTION.md','requirements-readback.txt','requirements-runtime-lock.txt'])
 entries={str(p.relative_to(OUT)).replace('\\','/'):p for p in sorted(set(paths))};entries['readback.py']=OUT/'src/readback.py'
 manifest=dict(version='CEUS-v21-scientific-review-candidate',git_commit=git('rev-parse','HEAD'),files=[dict(path=n,bytes=p.stat().st_size,sha256=sha(p)) for n,p in entries.items()],scope='Complete included predictions/targets/masks enable independent numeric readback; full raw regeneration needs external DOI sources and frozen historical project inputs',no_public_data_doi=True)
 dump(OUT/'release/release_manifest.json',manifest);zpath=OUT/'release/HydroFlow-CEUS-v2.1-scientific-candidate.zip'
 with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
  for n,p in entries.items():z.write(p,n)
  z.write(OUT/'release/release_manifest.json','release_manifest.json')
 return verify(zpath)

def verify(zpath=None):
 zpath=Path(zpath or OUT/'release/HydroFlow-CEUS-v2.1-scientific-candidate.zip');dest=OUT/'release'/('isolation_'+uuid.uuid4().hex[:12]);dest.mkdir();assert dest.resolve().is_relative_to((OUT/'release').resolve())
 with zipfile.ZipFile(zpath) as z:
  for name in z.namelist():
   if not (dest/name).resolve().is_relative_to(dest.resolve()):raise ValueError('Unsafe release path')
  z.extractall(dest)
 m=json.loads((dest/'release_manifest.json').read_text(encoding='utf8'));bad=[r['path'] for r in m['files'] if not (dest/r['path']).is_file() or sha(dest/r['path'])!=r['sha256']]
 # Only the standalone script receives the extraction root. No repository imports.
 r=subprocess.run([sys.executable,'-I',str(dest/'readback.py'),str(dest)],cwd=dest,text=True,capture_output=True);(OUT/'logs/package_readback.log').write_text(r.stdout+'\n'+r.stderr,encoding='utf8');numeric=json.loads((dest/'validation/independent_readback.json').read_text(encoding='utf8')) if r.returncode==0 else None
 result=dict(zip=str(zpath),bytes=zpath.stat().st_size,sha256=sha(zpath),manifest_files=len(m['files']),hash_mismatches=bad,isolated_directory=str(dest),isolated_command=[sys.executable,'-I','readback.py','.'],returncode=r.returncode,independent_numeric_readback=numeric,passed=not bad and r.returncode==0,publicly_archived=False)
 dump(OUT/'validation/package_verification.json',result);print(json.dumps(result));return result

if __name__=='__main__':
 r=build();raise SystemExit(not r['passed'])
