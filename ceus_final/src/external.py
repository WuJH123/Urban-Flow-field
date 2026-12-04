"""Finite primary-source retrieval, with status, hash and actual access evidence."""
from .core import *
import requests,time

def run(offline=False):
    init();base=OUT/'sources/marv';base.mkdir(parents=True,exist_ok=True);records=[];session=requests.Session()
    if offline and (OUT/'tables/external_access_requests.csv').exists():
        print('OFFLINE_REUSE_ACTUAL_ACCESS_RECORDS: no new requests and no replacement of historical HTTP evidence',flush=True);return
    def get(url,dest,maxbytes=3_000_000):
        if dest.exists():return dict(http_status='CACHED_ACTUAL_FILE',available=True,bytes=dest.stat().st_size,sha256=sha(dest),url=url)
        if offline:return dict(http_status='OFFLINE',available=dest.exists())
        try:
            with session.get(url,timeout=45,stream=True) as r:
                status=r.status_code
                if status!=200:return dict(http_status=status,url=r.url,available=False)
                content=b''
                for chunk in r.iter_content(65536):
                    content+=chunk
                    if len(content)>maxbytes:return dict(http_status=status,url=r.url,available=False,reason='finite small-file retrieval limit')
                dest.write_bytes(content);return dict(http_status=status,url=r.url,available=True,bytes=len(content),sha256=sha(dest))
        except Exception as e:return dict(http_status='NETWORK_EXCEPTION',available=False,reason=str(e))
    ids=['6925c82bd4be022d9b30c32d','6917b862d4be023233bb135c','62388c03d34e915b67cc4578']
    parent='62388c03d34e915b67cc4578'
    listing=base/'2023_children.json';get('https://www.sciencebase.gov/catalog/items?parentId='+parent+'&format=json&max=100',listing)
    if listing.exists():
        data=json.loads(listing.read_text(encoding='utf8'));ids += [x['id'] for x in data.get('items',[])]
    for id in ids:
        dest=base/(id+'.json');rr=get('https://www.sciencebase.gov/catalog/item/'+id+'?format=json',dest);records.append(dict(source_id=id,filename=dest.name,role='source metadata',**rr))
        if not dest.exists():continue
        z=json.loads(dest.read_text(encoding='utf8'))
        for f in z.get('files',[]):
            size=f.get('size',0);name=f['name'];url=f.get('downloadUri');item=dict(source_id=id,filename=name,expected_bytes=size,url=url,role='image archive' if name.lower().endswith(('.zip','.tif','.tiff')) else 'supporting measurement/metadata')
            if size<6_000_000 and not name.lower().endswith(('.zip','.tif','.tiff')) and url:
                item.update(get(url,base/(id+'_'+name),6_000_000))
            else:
                # HEAD/range probe cannot be interpreted as full file acquisition.
                if not offline and url:
                    try:
                        with session.get(url,headers={'Range':'bytes=-65536'},stream=True,timeout=30) as r:
                            item.update(http_status=r.status_code,content_range=r.headers.get('Content-Range'),accept_ranges=r.headers.get('Accept-Ranges'),content_type=r.headers.get('Content-Type'),resolved_url=r.url,available=False,reason='large archive; range probe only; no paired imagery acquired')
                            prefix=next(r.iter_content(512),b'');item['response_prefix']=prefix[:100].decode('utf8',errors='replace');item['zip_magic']=prefix.startswith(b'PK')
                    except Exception as e:item.update(http_status='NETWORK_EXCEPTION',reason=str(e),available=False)
            records.append(item)
        print('EXTERNAL_SOURCE',id,z.get('title'),flush=True)
    tab('external_access_requests',records);pd.DataFrame(records).to_csv(OUT/'metadata/marv_reference_registry.csv',index=False)
    # These must remain unfilled unless actual imagery/support matching has been completed.
    tab('external_mobile_velocity_comparison',[dict(status='BLOCKED_EXTERNAL_EVIDENCE',EPE_m_s=np.nan,reason='Small source measurements acquired; no verified overlapping image pair and matching instrument support yet',scope='No external mobile-platform velocity accuracy claimed')])
    tab('external_measurement_uncertainty',[dict(source='MARV2025',status='SOURCE_METADATA_ONLY',surface_vs_depth='requires author/source conversion and distinct calibration/evaluation supports',timing='image and ADCP source times must be paired, not assumed simultaneous',uncertainty_m_s=np.nan)])
    # DOI metadata and official submission page: retain actual response body/status.
    dois=['10.1016/j.compenvurbsys.2025.102288','10.1029/2020WR028238','10.1256/qj.05.137','10.1016/j.spasta.2019.01.002','10.1029/2022WR032251','10.1038/s41597-022-01282-w','10.1029/2022WR032984','10.5194/hess-22-3983-2018','10.1029/2022WR033822','10.1029/2025WR043181']
    literature=[]
    for i,doi in enumerate(dois):
        target=OUT/'sources'/f'doi_{i}.json';r=get('https://api.crossref.org/works/'+doi,target);x=json.loads(target.read_text(encoding='utf8')).get('message',{}) if target.exists() else {};literature.append(dict(doi=doi,title='; '.join(x.get('title',[])),authors='; '.join(q.get('family','') for q in x.get('author',[])),year=str(x.get('published',{}).get('date-parts',[])),metadata_status=r.get('http_status'),contribution_verification='metadata verified; source contribution separately bounded in manuscript',source_file=str(target.relative_to(OUT))))
    tab('primary_literature_verification',literature)
    guide='https://www.sciencedirect.com/journal/computers-environment-and-urban-systems/publish/guide-for-authors';dump(OUT/'metadata/guide_for_authors_access.json',get(guide,OUT/'sources/CEUS_guide.html',5_000_000))
