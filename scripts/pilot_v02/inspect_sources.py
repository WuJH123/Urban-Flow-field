from .common import *
from .external import URLS
import requests,re,html,tarfile
from html.parser import HTMLParser

class Text(HTMLParser):
 def __init__(self):super().__init__();self.parts=[];self.skip=0
 def handle_starttag(self,tag,attrs):
  if tag in ('script','style'):self.skip+=1
 def handle_endtag(self,tag):
  if tag in ('script','style'):self.skip=max(0,self.skip-1)
 def handle_data(self,data):
  if not self.skip:self.parts.append(data)

def main():
 for p in (OUT/'literature').glob('*.html'):
  parser=Text();parser.feed(p.read_text(encoding='utf8'));p.with_suffix('.txt').write_text('\n'.join(s.strip() for s in parser.parts if s.strip()),encoding='utf8')
 r=json.loads((OUT/'sources/usgs_videos.json').read_text(encoding='utf8'));dump(OUT/'references/usgs_video_inventory.json',dict(parent=r.get('parentId'),files=r.get('files'),links=r.get('webLinks'),facets=r.get('facets'),title=r.get('title')))
 print('USGS_PARENT',r.get('parentId'));print('USGS_FILES',[(f.get('name'),f.get('size'),f.get('url'),f.get('downloadUri')) for f in r.get('files',[])],flush=True)
 if r.get('parentId'):
  p=OUT/'sources/usgs_parent.json'
  if not p.exists():
   response=requests.get('https://www.sciencebase.gov/catalog/item/'+r['parentId']+'?format=json',timeout=60);response.raise_for_status();p.write_bytes(response.content)
  parent=json.loads(p.read_text(encoding='utf8'));print('USGS_PARENT_META',parent.get('title'),parent.get('hasChildren'),[(f.get('name'),f.get('url')) for f in parent.get('files',[])],flush=True)
  p=OUT/'sources/usgs_children.json'
  if not p.exists():
   response=requests.get('https://www.sciencebase.gov/catalog/items',params={'parentId':r['parentId'],'format':'json','max':100},timeout=60);response.raise_for_status();p.write_bytes(response.content)
  children=json.loads(p.read_text(encoding='utf8'));print('USGS_CHILDREN',[(c.get('id'),c.get('title')) for c in children.get('items',[])],flush=True)
 record=json.loads((OUT/'sources/liege_record.json').read_text(encoding='utf8'));folder=OUT/'sources/liege';folder.mkdir(exist_ok=True,parents=True)
 for f in record['files']:
  if f['size']>20e6:continue
  p=folder/f['key']
  if not p.exists():
   response=requests.get(f['links']['self'],timeout=90);response.raise_for_status();p.write_bytes(response.content)
  import hashlib
  actual='md5:'+hashlib.md5(p.read_bytes()).hexdigest();assert actual==f['checksum']
  print('LIEGE_SMALL',p.name,p.stat().st_size,'SOURCE_MD5_VERIFIED',flush=True)
  if p.suffix=='.rar':
   target=folder/p.stem;target.mkdir(exist_ok=True)
   result=subprocess.run(['tar','-xf',str(p),'-C',str(target)],capture_output=True,text=True);print('RAR_EXTRACT',p.name,result.returncode,result.stderr[:300],flush=True)
   dump(target/'extraction_status.json',dict(command='Windows bsdtar -xf',returncode=result.returncode,stderr=result.stderr,source_sha256=sha(p)))

if __name__=='__main__':main()
