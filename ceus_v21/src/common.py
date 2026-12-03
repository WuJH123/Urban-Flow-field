from ceus_v2.src.common import ROOT,DATA,V11,sha,clean,dump,table,load,git
from pathlib import Path
import numpy as np,pandas as pd,json,yaml,os,time,subprocess
OUT=ROOT/'ceus_v21';OLD=ROOT/'ceus_v2'
def init():
 for d in ['metadata','src','configs','tables','reports','manuscript','validation','release','figures','logs','tests','experiments/liege_fusion','experiments/bfh_fusion','experiments/attribution','experiments/gain_response','experiments/independent_validation']:(OUT/d).mkdir(parents=True,exist_ok=True)
def metrics(pred,ref,weight=None):
 pred=np.asarray(pred);ref=np.asarray(ref);m=np.isfinite(pred).all(-1)&np.isfinite(ref).all(-1);w=np.ones(m.shape) if weight is None else np.broadcast_to(weight,m.shape);w=w[m];w=w/w.sum();d=pred[m]-ref[m];e=np.linalg.norm(d,axis=-1);sp=np.linalg.norm(ref[m],axis=-1);angle=abs((np.arctan2(pred[m,1],pred[m,0])-np.arctan2(ref[m,1],ref[m,0])+np.pi)%(2*np.pi)-np.pi);return dict(n=int(m.sum()),EPE=float(w@e),RMSE=float(np.sqrt(np.sum(w[:,None]*d*d)/d.shape[-1])),MAE=float(np.sum(w[:,None]*abs(d))/d.shape[-1]),u_bias=float(w@d[:,0]),v_bias=float(w@d[:,1]) if d.shape[-1]>1 else None,direction_deg=float(np.degrees(np.mean(angle[sp>.01]))) if d.shape[-1]>1 else None,coverage=float(m.mean()))
