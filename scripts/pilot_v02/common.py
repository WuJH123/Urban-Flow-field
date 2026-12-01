"""Shared v0.2 paths and strict JSON/table I/O. v0.1 is read-only."""
from pathlib import Path
import hashlib,json,time,subprocess,sys
import numpy as np,pandas as pd,yaml
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'pilot_v02'
V01=ROOT/'pilot_v01'
ARTICLE=ROOT/'data/extracted/bodart/00_article_cases/00_article_cases'

def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()

def clean(x):
 if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
 if isinstance(x,(list,tuple)):return [clean(v) for v in x]
 if isinstance(x,np.ndarray):return clean(x.tolist())
 if isinstance(x,np.generic):return clean(x.item())
 if isinstance(x,float) and not np.isfinite(x):return None
 if isinstance(x,Path):return x.as_posix()
 return x

def dump(path,obj):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(clean(obj),ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def table(path,rows,columns=None):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);d=rows if isinstance(rows,pd.DataFrame) else pd.DataFrame(rows,columns=columns)
 if p.suffix=='.parquet':d.to_parquet(p,index=False)
 else:d.to_csv(p,index=False,encoding='utf-8-sig')
 return d

def init_dirs():
 for n in ['audit','metadata','literature','calibration','references','masks','native_vectors','velocity_fields','uncertainty','reconstruction','validation','benchmark','figures','release','logs','reports','sources','cache']:(OUT/n).mkdir(parents=True,exist_ok=True)

def signature(config,inputs=()):
 return hashlib.sha256(json.dumps(clean({'config':config,'inputs':[(str(p),sha(p)) for p in inputs]}),sort_keys=True).encode()).hexdigest()
