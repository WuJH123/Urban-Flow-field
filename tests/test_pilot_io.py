from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import av
from fractions import Fraction
from scripts.pilot.io import decode_frames,content_key

def test_same_decode_binds_pts_to_image(tmp_path):
    p=tmp_path/'测试.mkv'
    with av.open(str(p),'w') as c:
        s=c.add_stream('ffv1',rate=10);s.width=32;s.height=32;s.pix_fmt='gray'
        for i in range(4):
            f=av.VideoFrame.from_ndarray(np.full((32,32),i*40,np.uint8),format='gray');f.pts=i;f.time_base=Fraction(1,10)
            for packet in s.encode(f):c.mux(packet)
        for packet in s.encode():c.mux(packet)
    got=list(decode_frames(p))
    assert len(got)==4
    for i,(record,image) in enumerate(got):
        assert abs(record['time_s']-i/10)<1e-8
        assert record['decoded_index']==i
        assert image.mean()==i*40
        assert record['image_sha256']

def test_cache_invalidates_on_configuration_and_input_change(tmp_path):
    p=tmp_path/'a';p.write_bytes(b'first')
    a=content_key([p],{'dt':1})
    assert content_key([p],{'dt':2})!=a
    p.write_bytes(b'second')
    assert content_key([p],{'dt':1})!=a
