from pathlib import Path
import os,json,hashlib,time,subprocess
import numpy as np
import pandas as pd
import yaml
import sys
if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf8')
if hasattr(sys.stderr,'reconfigure'):sys.stderr.reconfigure(encoding='utf8')
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'ceus_v2'
DATA=Path(os.environ.get('HYDROFLOW_DATA_ROOT',str(OUT/'data_cache'))).resolve()
V11=ROOT/'city_production_v11/rive_de_gier'

def init():
    for d in ['data_registry','data_cache','data_processed','metadata','configs','experiments/vision','experiments/hydrodynamics','experiments/fusion','experiments/mobile_sensing','validation','reports','figures','tables','manuscript','release','tests','logs']:(OUT/d).mkdir(parents=True,exist_ok=True)
    DATA.mkdir(parents=True,exist_ok=True)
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
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(clean(x),ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8',newline='\n')
def table(p,rows):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);d=rows if isinstance(rows,pd.DataFrame) else pd.DataFrame(rows)
    if p.suffix=='.parquet':d.to_parquet(p,index=False)
    else:d.to_csv(p,index=False,encoding='utf-8-sig',lineterminator='\n')
    return d
def load(p):
    with np.load(p) as z:return {k:z[k] for k in z.files}
def config():return yaml.safe_load((OUT/'configs/protocol.yaml').read_text(encoding='utf8'))
def git(*a):return subprocess.check_output(['git',*a],cwd=ROOT,text=True,encoding='utf8').strip()
