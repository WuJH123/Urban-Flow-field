"""Create a self-contained numerical readback package, excluding source archives."""
from pathlib import Path
import sys,json,zipfile,hashlib,subprocess,uuid,shutil
P=Path(__file__).resolve().parent

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def main():
    out=P/'release';out.mkdir(exist_ok=True)
    readback=json.loads((P/'validation/independent_readback_summary.json').read_text());assert readback['status']=='PASS'
    (P/'validation/workspace_verified_readback.json').write_text(json.dumps(readback,indent=2),encoding='utf8')
    paths=[p for p in P.rglob('*') if p.is_file() and not any(k in p.relative_to(P).parts for k in ['release','__pycache__']) and p.name not in ['independent_readback.json','independent_readback_summary.json','package_verification.json','git_sync.json','release_manifest.json']]
    manifest={'description':'408 retrospective numerical updates with stored rendered-image measurements and reference-dependent diagnostics; not a field-validated dataset','files':{p.relative_to(P).as_posix():sha(p) for p in sorted(paths)}}
    archive=out/'HydroFlow-CEUS-visual-engineering-bridge.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(paths):z.write(p,p.relative_to(P).as_posix())
        z.writestr('release_manifest.json',json.dumps(manifest,indent=2))
    temp=out/f'verification_{uuid.uuid4().hex}';temp.mkdir()
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            target=(temp/name).resolve()
            if not target.is_relative_to(temp.resolve()):raise ValueError('Unsafe archive path')
        z.extractall(temp)
    result=subprocess.run([sys.executable,str(temp/'verify.py')],cwd=temp,capture_output=True,text=True)
    print(result.stdout);print(result.stderr)
    check=json.loads((temp/'validation/independent_readback_summary.json').read_text())
    record=dict(archive=str(archive),bytes=archive.stat().st_size,sha256=sha(archive),files=len(paths)+1,isolated_directory=str(temp),returncode=result.returncode,readback=check)
    (P/'validation/package_verification.json').write_text(json.dumps(record,indent=2),encoding='utf8')
    print(json.dumps(record));assert result.returncode==0 and check['status']=='PASS' and check['isolated_product_readback']

if __name__=='__main__':main()
