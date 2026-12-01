import io,zipfile,zlib
from scripts.pilot_v02.sources import decode_member,plan_ranges

def test_coalesced_member_offset_and_crc():
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:z.writestr('a.txt',b'first'*20);z.writestr('b.txt',b'second'*50)
 raw=b.getvalue()
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  f=z.getinfo('b.txt');info=dict(name=f.filename,offset=f.header_offset,compressed=f.compress_size,bytes=f.file_size,crc32=f.CRC,method=f.compress_type)
 assert decode_member(raw,0,info)==b'second'*50

def test_range_planner_does_not_fetch_unrelated_large_gaps():
 a=[dict(name='a',offset=0,compressed=100),dict(name='b',offset=200,compressed=100),dict(name='c',offset=1000000000,compressed=100)]
 groups=plan_ranges(a,1024*1024)
 assert len(groups)==2
 assert groups[0]['start']==0
