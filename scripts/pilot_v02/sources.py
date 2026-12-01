"""Budgeted, bounded-memory, coalesced HTTP Range ZIP acquisition."""
from .common import *
import requests,threading,struct,zlib,concurrent.futures,collections,shutil
from scripts.pilot.remotezip import catalog
class SourceBlocked(RuntimeError):pass

class Budget:
 def __init__(self,limit_gb=20,offline=False):
  self.limit=int(limit_gb*1e9);self.offline=offline;self.lock=threading.Lock();self.reserved=0;self.path=OUT/'metadata/download_ledger.json'
  self.state=json.loads(self.path.read_text()) if self.path.exists() else dict(bytes=0,requests=0,retries=0,failures=0)
 def reserve(self,n):
  with self.lock:
   if self.state['bytes']+self.reserved+n>self.limit:raise SourceBlocked('Download budget would be exceeded; required additional bytes '+str(n))
   self.reserved+=n
 def release(self,n):
  with self.lock:self.reserved-=n;dump(self.path,self.state)
 def fetch(self,url,start,end):
  key=hashlib.sha256(f'{url}:{start}:{end}'.encode()).hexdigest();cache=OUT/'cache/http'/key;cache.parent.mkdir(exist_ok=True,parents=True)
  if cache.exists() and cache.stat().st_size==end-start+1:return cache.read_bytes()
  if self.offline:raise SourceBlocked('Offline cache miss: '+url+f' bytes {start}-{end}')
  expected=end-start+1
  for attempt in range(4):
   self.reserve(expected);remaining=expected
   try:
    with requests.get(url,headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity'},stream=True,timeout=(20,90)) as response:
     response.raise_for_status()
     if response.status_code!=206 or not response.headers.get('Content-Range','').startswith(f'bytes {start}-{end}/'):raise SourceBlocked('Unreliable HTTP Range; whole archive fallback requires separate budget plan')
     chunks=[]
     for block in response.iter_content(1024*1024):
      if not block:continue
      with self.lock:
       self.state['bytes']+=len(block);self.reserved-=len(block);dump(self.path,self.state)
      remaining-=len(block);chunks.append(block)
     data=b''.join(chunks)
    if len(data)!=expected:raise IOError('Range length mismatch')
    cache.write_bytes(data)
    with self.lock:self.state['requests']+=1
    return data
   except (requests.RequestException,IOError) as error:
    with self.lock:self.state['failures']+=1;self.state['retries']+=int(attempt<3)
    if attempt==3:raise
    time.sleep(min(2**attempt,8))
   finally:self.release(remaining)
 def get(self,url,destination):
  p=Path(destination)
  if p.exists():return p
  if self.offline:raise SourceBlocked('Offline resource not available: '+url)
  r=requests.get(url,timeout=60);r.raise_for_status();self.reserve(len(r.content))
  with self.lock:self.state['bytes']+=len(r.content)
  self.release(len(r.content));p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(r.content);return p

 def file(self,url,destination,size,checksum=None):
  """Range-backed resumable bounded download; validate provider digest when supplied."""
  p=Path(destination);p.parent.mkdir(parents=True,exist_ok=True)
  if not p.exists() or p.stat().st_size!=size:
   part=p.with_suffix(p.suffix+'.part')
   ranges=[(s,min(size-1,s+16*1024*1024-1)) for s in range(0,size,16*1024*1024)]
   with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex,part.open('wb') as f:
    iterator=iter(ranges);pending=collections.deque()
    for _ in range(4):
     try:s,e=next(iterator);pending.append((s,ex.submit(self.fetch,url,s,e)))
     except StopIteration:break
    while pending:
     start,future=pending.popleft();f.write(future.result())
     if start%(128*1024*1024)==0:print('BULK',p.name,start,'/',size,flush=True)
     try:s,e=next(iterator);pending.append((s,ex.submit(self.fetch,url,s,e)))
     except StopIteration:pass
   part.replace(p)
  if checksum:
   algo,expected=checksum.split(':',1);h=hashlib.new(algo)
   with p.open('rb') as f:
    for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
   if h.hexdigest().lower()!=expected.lower():raise IOError('Source digest mismatch '+str(p))
  dump(p.with_suffix(p.suffix+'.provenance.json'),dict(url=url,bytes=size,sha256=sha(p),source_checksum=checksum,source_checksum_verified=bool(checksum)))
  return p

 def full_file(self,url,destination,size,checksum=None):
  """Explicit bounded full-file fallback when a small standalone video rejects Range."""
  p=Path(destination);p.parent.mkdir(parents=True,exist_ok=True)
  if not p.exists() or p.stat().st_size!=size:
   if self.offline:raise SourceBlocked('Offline standalone video missing: '+str(p))
   self.reserve(size);remaining=size;part=p.with_suffix(p.suffix+'.part')
   try:
    with requests.get(url,stream=True,timeout=(20,90)) as response,part.open('wb') as f:
     response.raise_for_status()
     for data in response.iter_content(1024*1024):
      if len(data)>remaining:raise IOError('Full-file fallback exceeded declared size')
      f.write(data)
      with self.lock:self.state['bytes']+=len(data);self.reserved-=len(data);dump(self.path,self.state)
      remaining-=len(data)
    if remaining:raise IOError('Full-file fallback size mismatch')
    part.replace(p)
   finally:self.release(remaining)
  if checksum:
   algorithm,expected=checksum.split(':',1);h=hashlib.new(algorithm)
   with p.open('rb') as f:
    for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
   if h.hexdigest()!=expected:raise IOError('Full file source checksum mismatch')
  dump(p.with_suffix(p.suffix+'.provenance.json'),dict(url=url,bytes=size,sha256=sha(p),source_checksum=checksum,source_checksum_verified=bool(checksum),acquisition_mode='bounded_full_file_fallback'))
  return p

def decode_member(raw,block_start,info):
 offset=info['offset']-block_start
 if raw[offset:offset+4]!=b'PK\x03\x04':raise ValueError('ZIP header mismatch')
 nl,el=struct.unpack_from('<HH',raw,offset+26);start=offset+30+nl+el;body=raw[start:start+info['compressed']]
 value=zlib.decompress(body,-15) if info['method']==8 else body if info['method']==0 else None
 if value is None:raise ValueError('Unsupported ZIP member compression')
 if len(value)!=info['bytes'] or zlib.crc32(value)&0xffffffff!=info['crc32']:raise ValueError('ZIP member CRC mismatch')
 return value

def plan_ranges(members,block_size):
 groups=[]
 for info in sorted(members,key=lambda f:f['offset']):
  start=info['offset'];end=start+30+len(info['name'].encode('utf8'))+4096+info['compressed']-1
  if groups and end-groups[-1]['start']<block_size and start-groups[-1]['end']<1000000:
   groups[-1]['end']=max(groups[-1]['end'],end);groups[-1]['members'].append(info)
  else:groups.append(dict(start=start,end=end,members=[info]))
 return groups

def cached_catalog(archive,record,budget):
 dest=OUT/'sources/washtreet'/(archive+'.members.json');old=V01/'metadata'/(archive+'.members.json')
 if archive=='4_ProcessedFrames_SteadyFlow.zip':old=V01/'metadata/washtreet_processed_zip_members.json'
 if dest.exists():return json.loads(dest.read_text())
 if old.exists():shutil.copy2(old,dest);return json.loads(dest.read_text())
 f=next(f for f in record['files'] if f['key']==archive)
 from scripts.pilot.remotezip import RangeFile
 import zipfile
 url='https://zenodo.org/records/3239401/files/'+archive+'?download=1'
 with zipfile.ZipFile(RangeFile(f['size'],lambda s,e:budget.fetch(url,s,e))) as z:
  result=[dict(name=f.filename,offset=f.header_offset,compressed=f.compress_size,bytes=f.file_size,crc32=f.CRC,method=f.compress_type) for f in z.infolist()]
 dump(dest,result);return result

def acquire_frames(cfg,budget):
 folder=OUT/'sources/washtreet';folder.mkdir(exist_ok=True,parents=True)
 record=json.loads((V01/'metadata/washtreet_record.json').read_text());dump(folder/'record.json',record)
 archive='4_ProcessedFrames_SteadyFlow.zip';catalogue=cached_catalog(archive,record,budget);provenance=[]
 for test in cfg['washtreet']['tests']:
  selected=[dict(f) for f in catalogue if f'/4.{test}_' in f['name'] and f['name'].lower().endswith('.tif')][:cfg['washtreet']['frames']]
  missing=[]
  for f in selected:
   prior=V01/'references/washtreet/frames'/f'test{test}'/Path(f['name']).name
   target=folder/'frames'/f'test{test}'/Path(f['name']).name
   actual=prior if prior.exists() else target
   f['destination']=str(actual)
   if not actual.exists():missing.append(f)
   elif zlib.crc32(actual.read_bytes())&0xffffffff!=f['crc32']:raise IOError('Existing frame CRC mismatch: '+str(actual))
  groups=plan_ranges(missing,cfg['resources']['range_block_mb']*1024*1024)
  url='https://zenodo.org/records/3239401/files/'+archive+'?download=1'
  def group_get(group):
   raw=budget.fetch(url,group['start'],group['end'])
   for f in group['members']:
    value=decode_member(raw,group['start'],f);p=Path(f['destination']);p.parent.mkdir(parents=True,exist_ok=True);part=p.with_suffix('.part');part.write_bytes(value);part.replace(p)
  with concurrent.futures.ThreadPoolExecutor(max_workers=cfg['resources']['network_workers']) as ex:
   for i,_ in enumerate(ex.map(group_get,groups)):
    if i%10==0:print('FRAMES_DOWNLOAD',test,i,'/',len(groups),'GB',budget.state['bytes']/1e9,flush=True)
  for f in selected:
   p=Path(f.pop('destination'));provenance.append(dict(test=test,path=p.relative_to(ROOT).as_posix(),member=f['name'],crc32=f['crc32'],sha256=sha(p),bytes=p.stat().st_size,archive_doi='10.5281/zenodo.3239401',archive_name=archive,archive_checksum=next(f['checksum'] for f in record['files'] if f['key']==archive),whole_archive_md5_verified=False))
 inventory=OUT/'sources/washtreet/frame_inventory.parquet';new=pd.DataFrame(provenance)
 if not inventory.exists() or not pd.read_parquet(inventory).equals(new):table(inventory,new)
 dump(OUT/'sources/washtreet/acquisition_report.json',dict(status='PASS',frames=len(provenance),experiments=cfg['washtreet']['tests'],network=budget.state,whole_archive_md5_verified=False))
 return provenance

def acquire_large_member(cfg,budget,archive,contains):
 record=json.loads((V01/'metadata/washtreet_record.json').read_text());entries=cached_catalog(archive,record,budget);f=next(f for f in entries if contains in f['name'])
 dest=OUT/'sources/washtreet/raw'/Path(f['name']).name;dest.parent.mkdir(exist_ok=True,parents=True)
 if dest.exists() and dest.stat().st_size==f['bytes']:
  crc=0
  with dest.open('rb') as stream:
   for block in iter(lambda:stream.read(4*1024*1024),b''):crc=zlib.crc32(block,crc)
  if crc&0xffffffff!=f['crc32']:raise IOError('Existing raw member CRC mismatch: '+str(dest))
  return dest,f
 url='https://zenodo.org/records/3239401/files/'+archive+'?download=1'
 header=budget.fetch(url,f['offset'],f['offset']+4095);nl,el=struct.unpack_from('<HH',header,26);start=f['offset']+30+nl+el
 block=cfg['resources']['range_block_mb']*1024*1024;ranges=[(p,min(p+block-1,start+f['compressed']-1)) for p in range(start,start+f['compressed'],block)]
 part=dest.with_suffix('.part');decompress=zlib.decompressobj(-15);crc=0;count=0
 with concurrent.futures.ThreadPoolExecutor(cfg['resources']['network_workers']) as ex,part.open('wb') as out:
  pending=collections.deque();iterator=iter(ranges)
  for _ in range(cfg['resources']['network_workers']):
   try:s,e=next(iterator);pending.append(ex.submit(budget.fetch,url,s,e))
   except StopIteration:break
  while pending:
   raw=pending.popleft().result();value=decompress.decompress(raw) if f['method']==8 else raw;out.write(value);crc=zlib.crc32(value,crc);count+=len(value)
   try:s,e=next(iterator);pending.append(ex.submit(budget.fetch,url,s,e))
   except StopIteration:pass
   if count%(256*1024*1024)<len(value):print('RAW_DOWNLOAD_GB',count/1e9,flush=True)
  if f['method']==8:
   value=decompress.flush();out.write(value);crc=zlib.crc32(value,crc);count+=len(value)
 if count!=f['bytes'] or crc&0xffffffff!=f['crc32']:raise IOError('Raw video member CRC mismatch')
 part.replace(dest);dump(dest.with_suffix('.source.json'),dict(archive=archive,archive_doi='10.5281/zenodo.3239401',member=f,sha256=sha(dest),whole_archive_md5_verified=False))
 return dest,f
