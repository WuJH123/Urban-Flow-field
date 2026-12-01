"""Minimal public USGS dependency inventory, with exact source metadata preserved."""
from .common import *
import requests,concurrent.futures

def metadata():
 folder=OUT/'sources/usgs';folder.mkdir(parents=True,exist_ok=True)
 children=json.loads((OUT/'sources/usgs_children.json').read_text(encoding='utf8'))['items'];rows=[]
 def one(child):
  p=folder/(child['id']+'.json')
  if not p.exists():
   r=requests.get('https://www.sciencebase.gov/catalog/item/'+child['id']+'?format=json',timeout=60);r.raise_for_status();p.write_bytes(r.content)
  item=json.loads(p.read_text(encoding='utf8'));result=[]
  for f in item.get('files',[]):
   row=dict(child_id=child['id'],title=item['title'],name=f['name'],size=f.get('size'),url=f.get('downloadUri',f.get('url')),checksum=f.get('checksum'));result.append(row)
   if f.get('size',1e12)<10e6:
    target=folder/child['id']/f['name'];target.parent.mkdir(exist_ok=True)
    if not target.exists():
     response=requests.get(row['url'],timeout=90);response.raise_for_status();target.write_bytes(response.content)
    row['local']=target.relative_to(OUT).as_posix();row['sha256']=sha(target)
  print('USGS_CHILD',child['id'],[(r['name'],r['size']) for r in result],flush=True);return result
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
  for result in ex.map(one,children):rows.extend(result)
 table(OUT/'references/usgs_file_inventory.csv',rows)

if __name__=='__main__':metadata()
