from ceus_v2.src.common import ROOT,V11,sha,clean,dump,table,load,git
from pathlib import Path
import numpy as np,pandas as pd,json,os,time,subprocess,yaml
OUT=ROOT/'ceus_v22';OLD=ROOT/'ceus_v21';V2=ROOT/'ceus_v2'
def init():
 for name in ['src','metadata','configs','tables','reports','experiments/real','experiments/value','experiments/mechanism','experiments/city','experiments/independent','experiments/vision','validation','figures','manuscript','release','logs','tests']:(OUT/name).mkdir(parents=True,exist_ok=True)
def save_sample(name,**arrays):
 p=OUT/'experiments'/name;p.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(p,**arrays);return str(p.relative_to(OUT))
def errors(pred,ref,weight):
 e=np.linalg.norm(pred-ref,axis=-1) if pred.ndim>1 and pred.shape[-1]==2 else abs(pred-ref);w=np.asarray(weight);good=np.isfinite(e)&np.isfinite(w)&(w>0)
 return float(np.average(e[good],weights=w[good])),float(np.average(e[good]**2,weights=w[good]))
