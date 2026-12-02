"""Pinned public raw inputs; optional explicit local reuse, never hidden v1 arrays."""
from .common import *
import requests

def run(offline=False,budget=10):
    init();df=pd.read_csv(ROOT/'configs/city_v11_source_files.csv');required=df.expected_bytes.sum()
    if required>budget*1e9:raise ValueError('Pinned raw files exceed resource budget')
    rows=[]
    for r in df.to_dict('records'):
        if r['restricted']:raise ValueError('Restricted source cannot be silently redistributed')
        p=OLD/r['path'];p.parent.mkdir(parents=True,exist_ok=True);valid=p.exists() and p.stat().st_size==r['expected_bytes'] and sha(p)==r['local_sha256']
        if not valid:
            if p.exists() and OLD==ROOT/'local_validation_v1':raise ValueError('Historical raw input changed; preserve it and supply a separate HYDROFLOW_CITY_RAW directory')
            if offline:raise FileNotFoundError(p)
            with requests.get(r['url'],stream=True,timeout=(20,180)) as response:
                response.raise_for_status();part=p.with_suffix(p.suffix+'.part')
                with part.open('wb') as f:
                    for b in response.iter_content(2**20):f.write(b)
            if part.stat().st_size!=r['expected_bytes'] or sha(part)!=r['local_sha256']:raise ValueError('Frozen public input hash mismatch')
            part.replace(p)
        rows.append(dict(r,resolved_path=str(p),verified_sha256=sha(p)))
    table(OUT/'metadata/resolved_raw_inputs.parquet',rows)

def experimental_reference():
    rows=[]
    for p in sorted((OLD/'sources/experiment').glob('*.tab')):
        if p.name not in ['Phi0_Inflow_Outflow_and_Stage_Hydrographs_HLSS.tab','Phi0_U_InflowHydrograph_HLSS.tab']:continue
        file_sha=sha(p);lines=p.read_text(encoding='utf8').splitlines();labels=lines[0].split(';');units=lines[1].split(';');d=pd.read_csv(p,sep=';',skiprows=2,header=None)
        for k in range(1,len(d.columns)):
            scale=.001 if '(mm)' in units[k] or '(l/s)' in units[k] else 1.
            for t,v in zip(d.iloc[:,0],d.iloc[:,k]):
                if np.isfinite(v):rows.append(dict(time_s=t,variable=labels[k],value_SI=v*scale,unit='m' if '(mm)' in units[k] else 'm3/s' if '(l/s)' in units[k] else 'm/s',source=p.name,source_sha256=file_sha,reference_type='INSTRUMENT_REFERENCE' if '_U_' not in p.name else 'PUBLISHED_IMAGE_VELOCIMETRY',comparison_scope='context only; different facility, not city scenario validation'))
    table(OUT/'transient/experimental_reference.parquet',rows)
if __name__=='__main__':run('--offline' in sys.argv)
