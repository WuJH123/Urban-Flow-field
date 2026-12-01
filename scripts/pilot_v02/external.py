"""Retrieve primary evidence and expose missing physical pairing, never invent it."""
from .common import *
import requests,concurrent.futures,re
URLS={
 'naves_fulltext':'https://hess.copernicus.org/articles/25/885/2021/',
 'perks_fulltext':'https://essd.copernicus.org/articles/12/1545/2020/',
 'bodart_fulltext':'https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2022WR032251',
 'leitao_fulltext':'https://www.sciencedirect.com/science/article/pii/S0022169418306884',
 'liege_fulltext':'https://www.nature.com/articles/s41597-022-01282-w',
 'scientific_data_submission':'https://www.nature.com/sdata/submission-guidelines',
 'scientific_data_referees':'https://www.nature.com/sdata/policies/for-referees',
 'scientific_data_data_policy':'https://www.nature.com/sdata/policies/data-policies',
 'scientific_data_editorial':'https://www.nature.com/sdata/policies/editorial-and-publishing-policies',
 'liege_record':'https://zenodo.org/api/records/5254164',
 'usgs_videos':'https://www.sciencebase.gov/catalog/item/65660bd6d34e3aa43a43f6e3?format=json',
 'usgs_catalog':'https://data.usgs.gov/datacatalog/data/USGS:65660bd6d34e3aa43a43f6e3',
 'usgs_doi':'https://doi.org/10.5066/P9DOXMW3',
 'leitao_eth':'https://www.research-collection.ethz.ch/items/a0852e2e-3155-4176-a42c-1feca8139c78'}

def evidence(cfg,offline=False):
 folder=OUT/'literature';folder.mkdir(parents=True,exist_ok=True)
 registry=folder/'primary_source_registry.csv';prior={r['source']:r for r in pd.read_csv(registry).to_dict('records')} if registry.exists() else {}
 def get(item):
  name,url=item;p=folder/(name+('.json' if 'format=json' in url or '/api/' in url else '.html'));record=dict(source=name,url=url,path=p.relative_to(OUT).as_posix())
  if p.exists():
   record.update(prior.get(name,{}));record.update(cached=True,bytes=p.stat().st_size,sha256=sha(p))
   if record.get('http_status') not in [None,200] and not pd.isna(record.get('http_status')):record['status']='BLOCKED_HTTP_CACHED_RESPONSE'
   else:record.setdefault('status','CACHED_REQUIRES_CONTENT_CHECK')
   return record
  if offline:return dict(**record,status='BLOCKED_OFFLINE_CACHE_MISS')
  try:
   r=requests.get(url,timeout=(15,45));record.update(http_status=r.status_code,final_url=r.url,bytes=len(r.content));p.write_bytes(r.content);record['sha256']=sha(p)
   record['status']='RETRIEVED_REQUIRES_CONTENT_CHECK' if r.status_code==200 else 'BLOCKED_HTTP'
   if r.status_code==200 and name=='liege_record':dump(OUT/'sources/liege_record.json',r.json())
   if r.status_code==200 and name=='usgs_videos':dump(OUT/'sources/usgs_videos.json',r.json())
  except Exception as e:record.update(status='BLOCKED_NETWORK',error=str(e))
  return record
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:rows=list(ex.map(get,URLS.items()))
 table(folder/'primary_source_registry.csv',rows)
 for row in rows:print('EVIDENCE',row['source'],row['status'],row.get('bytes'),flush=True)
 return rows

def reference_inventory():
 rows=[]
 # Source sensor columns are preserved; an author SSIV result is not our visual estimate.
 for p in sorted((ROOT/'data/raw/leitao').glob('*.txt')):
  try:
   df=pd.read_csv(p,sep=None,engine='python');rows.append(dict(dataset='Leitao',file=p.name,rows=len(df),columns='|'.join(df.columns),scale='NOT_INDEPENDENTLY_IDENTIFIED',clock_alignment='NOT_IDENTIFIED',radar_support='NOT_IDENTIFIED',pairing='S5',status='BLOCKED_NEW_VISUAL_INSTRUMENT_COMPARISON'))
  except Exception as e:rows.append(dict(dataset='Leitao',file=p.name,status='BLOCKED_READER',error=str(e)))
 table(OUT/'references/instrument_pairing_inventory.csv',rows)
 dump(OUT/'validation/instrument_reference_status.json',dict(status='BLOCKED',leitao='No independent metric geometry, radar footprint or clock alignment established; old SSIV/radar table not counted as new validation.',usgs='Primary DOI/catalog/ScienceBase retrieval audited separately; require video, scale/GCP, radar time and footprint before computation.',minimal_supplement=dict(required=['same video camera calibration with surveyed holdout targets','synchronized visible clock and instrument clock','instrument surface-velocity footprint georeferenced in image','raw radar time series with uncertainty and shallow-flow interpretation'],quantity='surface velocity, not depth-averaged velocity',acceptance='independent scale and clock established before examining velocity errors')))
