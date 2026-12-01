import hashlib
import json
from pathlib import Path
import av
import numpy as np

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
    return h.hexdigest()

def dump(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    def convert(x):
        if isinstance(x,np.generic):return x.item()
        if isinstance(x,np.ndarray):return x.tolist()
        if isinstance(x,Path):return x.as_posix()
        raise TypeError(type(x))
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=convert,allow_nan=False),encoding='utf8')

def content_key(paths,config):
    return hashlib.sha256(json.dumps({'inputs':[(str(p),sha256(p)) for p in paths],'config':config},sort_keys=True).encode()).hexdigest()

def decode_frames(path,gray=True):
    with av.open(str(path)) as container:
        stream=container.streams.video[0];stream.thread_type='AUTO';index=0
        for packet in container.demux(stream):
            try:frames=packet.decode()
            except av.error.InvalidDataError:continue
            for frame in frames:
                image=frame.to_ndarray(format='gray' if gray else 'rgb24')
                yield dict(decoded_index=index,pts=frame.pts,time_base_num=frame.time_base.numerator,time_base_den=frame.time_base.denominator,time_s=float(frame.pts*frame.time_base) if frame.pts is not None else None,packet_pts=packet.pts,packet_dts=packet.dts,packet_pos=packet.pos,image_sha256=hashlib.sha256(image.tobytes()).hexdigest()),image
                index+=1
