from pathlib import Path
import hashlib, json, subprocess, time
import numpy as np
import pandas as pd
import yaml
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'pilot_v03'
OLD = ROOT / 'pilot_v02'
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''): h.update(b)
    return h.hexdigest()
def clean(x):
    if isinstance(x,dict): return {str(k):clean(v) for k,v in x.items()}
    if isinstance(x,(list,tuple,np.ndarray)): return [clean(v) for v in x]
    if isinstance(x,np.generic): return clean(x.item())
    if isinstance(x,float) and not np.isfinite(x): return None
    if isinstance(x,Path): return x.as_posix()
    return x
def dump(p,x):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(clean(x),indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')
def table(p,x,columns=None):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    df=x if isinstance(x,pd.DataFrame) else pd.DataFrame(x,columns=columns)
    if p.suffix=='.parquet': df.to_parquet(p,index=False)
    else: df.to_csv(p,index=False,encoding='utf-8-sig')
    return df
def init():
    for n in 'audit literature sources calibration metadata references native_vectors velocity_fields quality uncertainty reconstruction benchmark validation figures reports release logs cache'.split(): (OUT/n).mkdir(parents=True,exist_ok=True)
def cfg(): return yaml.safe_load((ROOT/'configs/pilot_v03.yaml').read_text(encoding='utf8'))
def git(*args): return subprocess.check_output(['git',*args],cwd=ROOT,text=True,encoding='utf8').strip()
