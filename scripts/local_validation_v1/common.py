from pathlib import Path
import json, hashlib, time, subprocess, sys
import numpy as np
import pandas as pd
import yaml
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'local_validation_v1'
def sha(p,algorithm='sha256'):
    h=hashlib.new(algorithm)
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()
def clean(v):
    if isinstance(v,dict):return {str(k):clean(x) for k,x in v.items()}
    if isinstance(v,(list,tuple,np.ndarray)):return [clean(x) for x in v]
    if isinstance(v,np.generic):return clean(v.item())
    if isinstance(v,float) and not np.isfinite(v):return None
    if isinstance(v,Path):return v.as_posix()
    return v
def dump(p,v):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(clean(v),indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')
def table(p,rows):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);d=rows if isinstance(rows,pd.DataFrame) else pd.DataFrame(rows)
    if p.suffix=='.parquet':d.to_parquet(p,index=False)
    else:d.to_csv(p,index=False,encoding='utf-8-sig')
    return d
def init():
    for s in 'sources literature field fixed motion transient reconstruction references metadata quality validation figures reports release logs config'.split():(OUT/s).mkdir(parents=True,exist_ok=True)
def config():
    import os
    return yaml.safe_load(Path(os.environ.get('HYDROFLOW_CONFIG',str(ROOT/'configs/local_validation_v1.yaml'))).read_text(encoding='utf8'))
def git(*a):return subprocess.check_output(['git',*a],cwd=ROOT,text=True,encoding='utf8').strip()
