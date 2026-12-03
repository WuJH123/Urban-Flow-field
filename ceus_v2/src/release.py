"""Self-contained numeric acceptance package, with isolation verification."""
from .common import *
import shutil,zipfile,tempfile,importlib.metadata as md

def run():
    root=OUT/'release/bundle';root.mkdir(parents=True,exist_ok=True);dest=root/'ceus_v2';dest.mkdir(exist_ok=True)
    for directory in ['src','configs','tables','manuscript','reports','validation','data_registry','figures','tests','metadata']:
        target=dest/directory;target.mkdir(exist_ok=True)
        for p in (OUT/directory).glob('*'):
            if p.is_file() and p.name not in ['historical_sha256_manifest.json','package_verification.json'] and p.suffix.lower() in ['.py','.csv','.json','.yaml','.md','.bib','.png','.svg','.pdf']:
                shutil.copy2(p,target/p.name)
    for directory in ['data_processed','experiments/vision','experiments/fusion','experiments/mobile_sensing','experiments/hydrodynamics/bfh','experiments/hydrodynamics/liege']:
        target=dest/directory;target.mkdir(parents=True,exist_ok=True)
        for p in (OUT/directory).glob('*'):
            if p.is_file() and p.suffix.lower() in ['.npz','.parquet','.yaml']:shutil.copy2(p,target/p.name)
    shutil.copy2(ROOT/'run_ceus_v2.py',root/'run_ceus_v2.py');shutil.copy2(OUT/'README.md',dest/'README.md');(root/'ceus_v2/__init__.py').write_text('',encoding='utf8')
    # Include the small raw external references required for pair readback.
    refs=dest/'reference_sources';refs.mkdir(exist_ok=True)
    for p in (DATA/'River_Tweed').glob('*1TO1*csv'):shutil.copy2(p,refs/p.name)
    for p in (DATA/'usgs').glob('*.csv'):shutil.copy2(p,refs/p.name)
    (refs/'liege').mkdir(exist_ok=True);(refs/'bfh').mkdir(exist_ok=True)
    for p in (ROOT/'pilot_v02/sources/liege/Dataset 2/Dataset 2').glob('*.h5'):shutil.copy2(p,refs/'liege'/p.name)
    for name in ['Phi0_Inflow_Outflow_and_Stage_Hydrographs_HLSS.tab','Phi50_Inflow_Outflow_and_Stage_Hydrographs_HSLS.tab','Phi100_Inflow_Outflow_and_Stage_Hydrographs_HLLL.tab']:
        shutil.copy2(ROOT/'local_validation_v1/sources/experiment'/name,refs/'bfh'/name)
    supporting=DATA/'River_Tweed/supporting_docs/supporting-documents/data_summary.docx'
    if supporting.exists():shutil.copy2(supporting,refs/supporting.name)
    (root/'LICENSE_SOURCES.md').write_text('''# Source attribution and scope

River Tweed: S. Mandipe (2025), DOI10.5285/c5563ca5-60b9-475b-a4a4-c2d6209674ea, Open Government Licence v3.0. Source support limitations are retained.
USGS IVyTools: DOI10.5066/P13RF37Q, CC0. VGC2020: DOI10.57745/KVNIHX, Etalab2.0; these are the same video family, not independent datasets.
Liège: DOI10.5281/zenodo.5254164 / paper10.1038/s41597-022-01282-w, CC-BY4.0. BFHGO3: DOI10.57745/BFHGO3, Etalab2.0. Fagour: DOI10.57745/IEQVN6, Etalab2.0. Bodart: record6956608, concept6257391, CC-BY4.0.
Geographic/rendered results inherit the source attribution in the frozen v1.1 project. They are numerical controls, not measurements of a historical city flood.
Large upstream images/videos, publisher PDFs and source figures are not redistributed here. This package supports independent numeric readback of the included actual estimates, targets, masks and external pair tables. Full raw-video/solver regeneration requires the DOI-fixed upstream sources and historical inputs specified in the source registry. No hidden local input is needed for --verify-only.
New code retains the repository license; no additional rights to source material are asserted.
''',encoding='utf8')
    versions=[]
    for pkg in ['numpy','scipy','pandas','pyarrow','pyyaml','matplotlib','av','opencv-python-headless','h5py','shapely','xarray','zarr','requests']:
        try:versions.append(pkg+'=='+md.version(pkg))
        except md.PackageNotFoundError:pass
    (root/'requirements-numeric.txt').write_text('\n'.join(versions),encoding='utf8')
    manifest=[dict(path=p.relative_to(root).as_posix(),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(root.rglob('*')) if p.is_file() and p.name!='release_manifest.json'];dump(root/'release_manifest.json',manifest)
    archive=OUT/'release/HydroFlow-CEUS-v2.0-local-scientific-evidence.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for p in sorted(root.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(root).as_posix())
    with tempfile.TemporaryDirectory(prefix='HydroFlowCEUS_numeric_') as tmp:
        target=Path(tmp)
        with zipfile.ZipFile(archive) as z:z.extractall(target)
        checked=json.loads((target/'release_manifest.json').read_text(encoding='utf8'));bad=[r['path'] for r in checked if sha(target/r['path'])!=r['sha256']];r=subprocess.run([str(ROOT/'.venv-city-v11/Scripts/python.exe'),str(target/'run_ceus_v2.py'),'--verify-only'],cwd=target,capture_output=True,text=True,encoding='utf8',env={**os.environ,'PYTHONIOENCODING':'utf8'});dump(OUT/'validation/package_verification.json',dict(zip_file=str(archive),bytes=archive.stat().st_size,sha256=sha(archive),files=len(checked),hash_failures=bad,isolated_returncode=r.returncode,isolated_stdout=r.stdout,isolated_stderr=r.stderr,independent_of_original_cwd=True,package_scope='numeric acceptance, not full raw video archive',success=not bad and r.returncode==0))
    print('PACKAGE',archive.name,archive.stat().st_size,'ISOLATED',r.returncode,flush=True)
if __name__=='__main__':run()
