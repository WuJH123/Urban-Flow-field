from fractions import Fraction
from types import SimpleNamespace
import numpy as np
import pandas as pd
import json
import av
from scripts.pilot_v02 import observability as o

def test_corrupt_packets_create_explicit_gaps_not_fake_adjacent_pairs(tmp_path,monkeypatch):
 class Frame:
  def __init__(self,pts):self.pts=pts;self.time_base=Fraction(1,25)
  def to_ndarray(self,format):return np.full((64,64),self.pts,dtype='u1')
 class Packet:
  pts=1;dts=1;pos=100
  def __init__(self,pts):self.value=pts
  def decode(self):
   if self.value is None:raise av.error.InvalidDataError(1094995529,'bad source packet')
   return [Frame(self.value)]
 class Container:
  streams=SimpleNamespace(video=[object()])
  def __enter__(self):return self
  def __exit__(self,*args):pass
  def demux(self,*args):return iter([Packet(0),Packet(None),Packet(2)])
 raw=tmp_path/'data/raw/leitao';raw.mkdir(parents=True);(raw/'E1_Cam1.avi').touch()
 monkeypatch.setattr(o,'ROOT',tmp_path);monkeypatch.setattr(o,'ARTICLE',tmp_path/'article');monkeypatch.setattr(o,'OUT',tmp_path/'out');monkeypatch.setattr(o.av,'open',lambda *args,**kwargs:Container())
 o.other_sources(False)
 data=pd.read_csv(tmp_path/'out/uncertainty/bodart_leitao_image_proxies.csv')
 assert set(data.time_s)=={0.,.08}
 assert data.mean_abs_temporal_intensity_change.isna().all()
 anomaly=json.loads((tmp_path/'out/uncertainty/source_probe_decode_anomalies.json').read_text())
 assert anomaly['corrupt_packet_count']==5
