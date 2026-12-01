from .common import *
from .sources import Budget,acquire_large_member
import requests

def run(cfg,offline=False):
 budget=Budget(cfg['resources']['download_budget_gb'],offline)
 results=[]
 for archive,contains in [('3_SpatialCalibration.zip','3.4_NoParticles_30mmh_Cam1.tif'),(cfg['washtreet']['raw_archive'],cfg['washtreet']['raw_member_contains'])]:
  try:p,member=acquire_large_member(cfg,budget,archive,contains);results.append(dict(source=contains,path=str(p.relative_to(ROOT)),member=member,status='DOWNLOADED'))
  except Exception as e:results.append(dict(source=contains,status='BLOCKED',error=str(e)));print('SECONDARY_BLOCKED',contains,str(e),flush=True)
 record=json.loads((OUT/'sources/liege_record.json').read_text(encoding='utf8'));f=next(f for f in record['files'] if f['key']=='LSPIV_VideoData_BU.rar')
 try:
  p=budget.file(f['links']['self'],OUT/'sources/liege'/f['key'],f['size'],f['checksum']);target=p.with_suffix('');target.mkdir(exist_ok=True)
  done=target/'extraction_complete.json'
  if not done.exists():
   result=subprocess.run(['tar','-xf',str(p),'-C',str(target)],capture_output=True,text=True);dump(done,dict(returncode=result.returncode,stderr=result.stderr));assert result.returncode==0
  results.append(dict(source=f['key'],path=str(target),status='DOWNLOADED_AND_EXTRACTED'))
 except Exception as e:results.append(dict(source=f['key'],status='BLOCKED',error=str(e)))
 r=json.loads((OUT/'sources/usgs_videos.json').read_text(encoding='utf8'));f=next(f for f in r['files'] if f['name']=='ACS.MP4')
 try:
  checksum=f.get('checksum',{});p=budget.file(f['downloadUri'],OUT/'sources/usgs/ACS.MP4',f['size'],checksum.get('type','md5').lower()+':'+checksum.get('value','') if checksum else None);results.append(dict(source='USGS_ACS',path=str(p),status='DOWNLOADED'))
 except Exception as e:results.append(dict(source='USGS_ACS',status='BLOCKED',error=str(e)))
 dump(OUT/'sources/secondary_acquisition.json',results)

if __name__=='__main__':
 cfg=yaml.safe_load((ROOT/'configs/pilot_v02.yaml').read_text(encoding='utf8'))
 while not (OUT/'sources/washtreet/frame_inventory.parquet').exists():time.sleep(10)
 run(cfg)
