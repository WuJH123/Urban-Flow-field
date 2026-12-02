from pathlib import Path
import json,hashlib,os,time,subprocess,sys
import numpy as np
import pandas as pd
import yaml
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(os.environ.get('HYDROFLOW_CITY_OUTPUT',str(ROOT/'city_production_v11/rive_de_gier'))).resolve()
OLD=Path(os.environ.get('HYDROFLOW_CITY_RAW',str(ROOT/'local_validation_v1' if (ROOT/'local_validation_v1/sources/field').exists() else OUT/'source_cache'))).resolve()

def config():return yaml.safe_load(Path(os.environ.get('HYDROFLOW_CITY_CONFIG',ROOT/'configs/city_rive_de_gier_v11.yaml')).read_text(encoding='utf8'))
def init():
    for name in 'sources spatial field references transient motion reconstruction quality metadata validation figures literature reports release logs cache'.split():(OUT/name).mkdir(parents=True,exist_ok=True)
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()
def clean(x):
    if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
    if isinstance(x,(list,tuple,np.ndarray)):return [clean(v) for v in x]
    if isinstance(x,np.generic):return clean(x.item())
    if isinstance(x,float) and not np.isfinite(x):return None
    if isinstance(x,Path):return x.as_posix()
    return x
def dump(p,x):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(clean(x),ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def table(p,rows):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);d=rows if isinstance(rows,pd.DataFrame) else pd.DataFrame(rows)
    if p.suffix=='.parquet':d.to_parquet(p,index=False)
    else:d.to_csv(p,index=False,encoding='utf-8-sig')
    return d
def load(p):
    with np.load(p) as z:return {k:z[k] for k in z.files}
def git(*args):
    try:return subprocess.check_output(['git',*args],cwd=ROOT,text=True,encoding='utf8',stderr=subprocess.DEVNULL).strip()
    except (subprocess.CalledProcessError,FileNotFoundError):return 'UNVERSIONED_BUNDLE_WITH_CONTENT_HASH_PROVENANCE'
