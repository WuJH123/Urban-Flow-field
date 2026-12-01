import pytest
from scripts.pilot.experiments import read_sensor

def test_city_camera2_time_alias_is_not_silently_dropped(tmp_path):
 p=tmp_path/'cam2.txt';p.write_text('time_s,RefV_m/s,RefWD_mm,SSIVV_m/s\n5,1,20,1.1\n')
 df=read_sensor(p)
 assert 't_s' in df.columns
 assert df.t_s.tolist()==[5]
