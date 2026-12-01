import io,struct,zlib,zipfile,hashlib,json,time
from pathlib import Path
import requests
from .io import dump
class RangeFile(io.RawIOBase):
    def __init__(self,size,fetch):self.size=size;self.fetch=fetch;self.position=0
    def seekable(self):return True
    def readable(self):return True
    def tell(self):return self.position
    def seek(self,offset,whence=0):
        self.position=offset if whence==0 else self.position+offset if whence==1 else self.size+offset
        if self.position<0:raise ValueError('negative seek')
        return self.position
    def read(self,n=-1):
        n=self.size-self.position if n<0 else min(n,self.size-self.position)
        if n<=0:return b''
        data=self.fetch(self.position,self.position+n-1)
        if len(data)!=n:raise IOError('short HTTP Range response')
        self.position+=n;return data

def range_fetch(url,start,end):
    for attempt in range(4):
        try:
            response=requests.get(url,headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity'},timeout=90)
            response.raise_for_status()
            if response.status_code!=206 or not response.headers.get('Content-Range','').startswith(f'bytes {start}-{end}/'):raise IOError('Server did not honor exact Range; refusing full archive download')
            if len(response.content)!=end-start+1:raise IOError('wrong response length')
            return response.content
        except (requests.RequestException,IOError):
            if attempt==3:raise
            time.sleep(2**attempt)

def catalog(url,size):
    with zipfile.ZipFile(RangeFile(size,lambda a,b:range_fetch(url,a,b))) as z:
        return [dict(name=f.filename,compressed=f.compress_size,bytes=f.file_size,offset=f.header_offset,crc32=f.CRC,method=f.compress_type) for f in z.infolist()]

def member(url,info,destination):
    destination=Path(destination);destination.parent.mkdir(parents=True,exist_ok=True)
    if destination.exists() and zlib.crc32(destination.read_bytes()) & 0xffffffff==info['crc32']:return
    start=info['offset'];raw=range_fetch(url,start,start+30+len(info['name'].encode('utf8'))+4096+info['compressed']-1)
    if raw[:4]!=b'PK\x03\x04':raise IOError('bad ZIP local header')
    namelen,extra=struct.unpack_from('<HH',raw,26);body=raw[30+namelen+extra:30+namelen+extra+info['compressed']]
    decoded=zlib.decompress(body,-15) if info['method']==8 else body if info['method']==0 else None
    if decoded is None:raise ValueError('unsupported ZIP compression')
    if len(decoded)!=info['bytes'] or zlib.crc32(decoded)&0xffffffff!=info['crc32']:raise IOError('ZIP member CRC/length mismatch')
    part=destination.with_name(destination.name+'.part');part.write_bytes(decoded);part.replace(destination)
