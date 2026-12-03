from .common import *
from .download import stream_file
import requests,concurrent.futures

def usgs(offline=False):
    rows=[];children=json.loads((DATA/'metadata/usgs_children.json').read_text())
    for item in children['items']:
        p=DATA/'metadata'/('usgs_'+item['id']+'.json')
        if not p.exists():
            if offline:continue
            dump(p,requests.get(item['link']['url']+'?format=json',timeout=30).json())
        j=json.loads(p.read_text())
        for f in j.get('files',[]):rows.append(dict(group=j['title'],name=f['name'],url=f['url'],bytes=f.get('size'),item_id=j['id']))
    def one(row):
        p=DATA/'usgs'/row['name']
        try:
            if not p.exists() and offline:raise FileNotFoundError()
            stream_file(row['url'],p,row['bytes']);head=p.read_bytes()[:50].lower()
            if b'<html' in head or b'<!doctype' in head:raise ValueError('HTML returned instead of file')
            row.update(status='VERIFIED_BYTES',sha256=sha(p))
        except Exception as e:row.update(status='ACCESS_BLOCKED',reason=str(e)[:150])
        print('USGS',row['name'],row['status'],flush=True);return row
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:rows=list(ex.map(one,rows))
    table(OUT/'data_registry/usgs_files.csv',rows)

def citations(offline=False):
    dois=['10.1029/2022WR032251','10.1029/2023WR034740','10.1038/s41597-022-01282-w','10.1016/j.jhydrol.2021.126236','10.1016/j.watres.2026.126065','10.1029/2022WR032984','10.1016/j.jhydrol.2024.131603','10.5285/c5563ca5-60b9-475b-a4a4-c2d6209674ea','10.5066/P13RF37Q']
    rows=[];bib=[]
    for k,doi in enumerate(dois):
        p=DATA/'metadata'/f'citation_{k}.json'
        try:
            if not p.exists():
                if offline:raise FileNotFoundError()
                r=requests.get('https://api.crossref.org/works/'+doi,timeout=25);r.raise_for_status();dump(p,r.json()['message'])
            j=json.loads(p.read_text(encoding='utf8'));title=j.get('title',[''])[0];authors=' and '.join(a.get('family','')+', '+a.get('given','') for a in j.get('author',[]));year=j.get('published',j.get('created',{})).get('date-parts',[[None]])[0][0];rows.append(dict(doi=doi,title=title,authors=authors,year=year,status='PRIMARY_REGISTRY_VERIFIED'));bib.append('@article{source'+str(k)+',\n title={'+title+'},\n author={'+authors+'},\n year={'+str(year)+'},\n doi={'+doi+'}\n}')
        except Exception as e:
            local='tweed_doi' if '5285/' in doi else 'usgs_doi' if '5066/' in doi else None
            if local and (DATA/'metadata'/f'{local}.json').exists():
                j=json.loads((DATA/'metadata'/f'{local}.json').read_text(encoding='utf8'))['data']['attributes'];title=j['titles'][0]['title'];authors=' and '.join(a.get('name',a.get('familyName','')) for a in j['creators']);rows.append(dict(doi=doi,title=title,authors=authors,year=j.get('publicationYear'),status='PRIMARY_DATACITE_VERIFIED'));bib.append('@dataset{dataset'+local+',\n title={'+title+'},\n author={'+authors+'},\n year={'+str(j.get('publicationYear'))+'},\n doi={'+doi+'}\n}')
            else:rows.append(dict(doi=doi,status='UNRESOLVED',reason=type(e).__name__))
    table(OUT/'data_registry/citation_verification.csv',rows);(OUT/'manuscript/references.bib').write_text('\n\n'.join(bib),encoding='utf8')

if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        a=ex.submit(usgs);b=ex.submit(citations);a.result();b.result()
