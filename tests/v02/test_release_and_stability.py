import json
import numpy as np
from scripts.pilot_v02.numerics import interpolate
from scripts.pilot_v02.verify_science import verify

def test_unstable_finite_rbf_is_explicitly_rejected(monkeypatch):
 import scripts.pilot_v02.numerics as n
 class Unstable:
  def __init__(self,*args,**kwargs):pass
  def __call__(self,t):return np.full((len(t),2),1e12)
 monkeypatch.setattr(n,'RBFInterpolator',Unstable)
 xy=np.array([[0.,0.],[1.,0.],[0.,1.],[1.,1.]])
 p,actual=interpolate(xy,np.ones((4,2)),np.ones(4,bool),xy,'rbf')
 assert actual=='idw_fallback_unstable_rbf'
 assert np.allclose(p,1)

def test_reproducibility_never_implies_physical_pass(tmp_path):
 r=verify(tmp_path,False)
 assert not r['physical_validation_passed']

def test_manifest_unlisted_file_fails(tmp_path):
 (tmp_path/'release_manifest.json').write_text(json.dumps({'files':[]}),encoding='utf8')
 (tmp_path/'unlisted.txt').write_text('unexpected',encoding='utf8')
 r=verify(tmp_path)
 assert r['engineering_status']=='FAIL'
 assert 'manifest:exact_file_set' in r['failures']
