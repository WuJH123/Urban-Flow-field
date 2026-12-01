"""Range-only 4TU acquisition: never silently fetch the 32.9GB archive."""
from .common import *
import requests,zipfile,threading,struct,zlib
from scripts.pilot.remotezip import RangeFile
from scripts.pilot_v02.sources import Budget as BaseBudget
class Budget(BaseBudget):
    def __init__(self,limit_gb=5,offline=False):
        self.limit=int(limit_gb*1e9);self.offline=offline;self.lock=threading.Lock();self.reserved=0;self.path=OUT/'metadata/download_ledger.json'
        self.state=json.loads(self.path.read_text()) if self.path.exists() else dict(bytes=0,requests=0,retries=0,failures=0)
    def fetch(self,url,start,end):
        # Base implementation's module OUT must not point at historical data.
        import scripts.pilot_v02.sources as module
        module.OUT=OUT
        return super().fetch(url,start,end)
def acquire(offline=False,budget_gb=5):
    init();folder=OUT/'sources/perks';folder.mkdir(exist_ok=True);api=folder/'article.json';attempts=[]
    if not api.exists():
        if offline:raise RuntimeError('Perks metadata missing in offline mode')
        r=requests.get('https://data.4tu.nl/v2/articles/12688466/versions/2',timeout=40);r.raise_for_status();api.write_bytes(r.content)
    j=json.loads(api.read_text(encoding='utf8'));f=j['files'][0];b=Budget(budget_gb,offline);url=f['download_url'];cat=folder/'zip_members.json'
    try:
        if not cat.exists():
            with zipfile.ZipFile(RangeFile(f['size'],lambda s,e:b.fetch(url,s,e))) as z:
                members=[dict(name=i.filename,offset=i.header_offset,compressed=i.compress_size,bytes=i.file_size,crc32=i.CRC,method=i.compress_type) for i in z.infolist()]
            dump(cat,members)
        members=json.loads(cat.read_text(encoding='utf8'))
        wanted=[m for m in members if any(k in m['name'].lower() for k in ['tiber','bradano','noce']) and not m['name'].endswith('/') and 'non-stabilised' not in m['name'].lower()]
        table(folder/'candidate_members.csv',wanted)
        print('PERKS_CANDIDATES',len(wanted),'COMPRESSED_BYTES',sum(m['compressed'] for m in wanted),flush=True)
        # Inspect top-level and small documentation before fetching imagery.
        docs=[m for m in members if m['bytes']<5e6 and m['name'].lower().endswith(('.txt','.csv','.xlsx','.pdf','.docx','.xml','.mat'))]
        requested={m['name']:m for m in wanted+docs}
        required=sum(m['compressed'] for m in requested.values())
        if required>b.limit-b.state['bytes']:raise RuntimeError('Necessary members exceed budget: '+str(required))
        # Coalesce contiguous frame members to avoid two HTTP handshakes per image.
        from scripts.pilot_v02.sources import plan_ranges,decode_member
        from concurrent.futures import ThreadPoolExecutor
        missing=[m for m in requested.values() if not (folder/'extracted'/m['name']).exists()]
        groups=plan_ranges(missing,16*1024*1024)
        def group_get(g):
            raw=b.fetch(url,g['start'],min(g['end'],f['size']-1))
            for member in g['members']:
                p=(folder/'extracted'/member['name']).resolve()
                if not p.is_relative_to((folder/'extracted').resolve()):raise ValueError('Unsafe member')
                p.parent.mkdir(parents=True,exist_ok=True);data=decode_member(raw,g['start'],member);p.write_bytes(data)
            return len(g['members'])
        with ThreadPoolExecutor(max_workers=4) as pool:
            for i,n in enumerate(pool.map(group_get,groups)): print('PERKS_RANGE_GROUP',i,len(groups),n,flush=True)
        inventory=[]
        for m in requested.values():
            dest=folder/'extracted'/m['name'];dest=dest.resolve()
            if not dest.is_relative_to((folder/'extracted').resolve()):raise ValueError('Unsafe archive member')
            if not dest.exists():
                header=b.fetch(url,m['offset'],m['offset']+1023);nl,el=struct.unpack_from('<HH',header,26);start=m['offset']+30+nl+el;decoder=zlib.decompressobj(-15);dest.parent.mkdir(parents=True,exist_ok=True);part=dest.with_suffix(dest.suffix+'.part');crc=0;count=0
                with part.open('wb') as stream:
                    for s in range(start,start+m['compressed'],8*1024*1024):
                        raw=b.fetch(url,s,min(start+m['compressed']-1,s+8*1024*1024-1));data=decoder.decompress(raw) if m['method']==8 else raw if m['method']==0 else None
                        if data is None:raise ValueError('Unsupported ZIP method')
                        stream.write(data);crc=zlib.crc32(data,crc);count+=len(data)
                    if m['method']==8:
                        data=decoder.flush();stream.write(data);crc=zlib.crc32(data,crc);count+=len(data)
                if count!=m['bytes'] or crc&0xffffffff!=m['crc32']:raise IOError('Member CRC mismatch')
                part.replace(dest);print('PERKS_MEMBER',m['name'],count,flush=True)
            inventory.append(dict(**m,path=dest.relative_to(OUT).as_posix(),sha256=sha(dest),crc_verified=(zlib.crc32(dest.read_bytes())&0xffffffff==m['crc32'])))
        table(folder/'file_inventory.csv',inventory);dump(OUT/'validation/perks_acquisition.json',dict(status='PASS',record_version=j['version'],doi=j['doi'],license=j['license'],member_count=len(inventory),network=b.state,whole_archive_checksum_verified=False))
    except Exception as e:
        attempts.append(dict(url=url,error=repr(e),http_status=getattr(getattr(e,'response',None),'status_code',None)))
        dump(OUT/'validation/perks_acquisition.json',dict(status='BLOCKED_ACCESS',attempts=attempts,network=b.state,whole_archive_bytes=f['size'],minimum_requirement='Range access or separately hosted Tiber/Bradano/Noce members; network failure is not scientific impossibility'))
        print('PERKS_BLOCKED',repr(e),flush=True)
if __name__=='__main__':acquire()
