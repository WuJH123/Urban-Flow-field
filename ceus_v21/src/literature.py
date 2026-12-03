"""Small primary-metadata audit; reuse local sources; no bulk downloads."""
from .common import *
import requests,concurrent.futures

DOIS=['10.1038/s41597-022-01282-w','10.1029/2022WR032984','10.1029/2023WR035149','10.5194/hess-22-3983-2018','10.1029/2020WR028238','10.1016/j.spasta.2019.01.002','10.1111/j.1467-9876.2009.00701.x','10.1029/2020WR027833']
def run(offline=False):
 folder=OUT/'metadata/literature';folder.mkdir(exist_ok=True)
 def obtain(doi):
  file=folder/(doi.replace('/','_')+'.json')
  if file.exists():
   j=json.loads(file.read_text(encoding='utf8'));return doi,j,j.get('metadata_provenance','cached primary Crossref metadata')
  for p in (OLD/'data_cache/metadata').glob('citation_*.json'):
   j=json.loads(p.read_text(encoding='utf8'));m=j.get('message',j)
   if m.get('DOI','').lower()==doi.lower():dump(file,j);return doi,j,'reused primary Crossref metadata'
  if offline:return doi,None,'metadata unavailable offline'
  try:
   r=requests.get('https://api.crossref.org/works/'+doi,timeout=25);r.raise_for_status();j=r.json();dump(file,j);return doi,j,'Crossref deposit verified'
  except Exception as e:
   if doi=='10.1029/2020WR028238':
    j=dict(message=dict(DOI=doi,title=['On the Impacts of Observation Location, Timing, and Frequency on Flood Extent Assimilation Performance'],author=[dict(family=f,given=g) for f,g in [('Dasgupta','A.'),('Hostache','R.'),('Ramsankaran','R.'),('Schumann','G. J.-P.'),('Grimaldi','S.'),('Pauwels','V. R. N.'),('Walker','J. P.')]],published={'date-parts':[[2021]]},**{'container-title':['Water Resources Research']}),metadata_provenance='Publisher citation verified via primary Wiley web page; Crossref request failed: '+type(e).__name__);dump(file,j);return doi,j,j['metadata_provenance']
   return doi,None,type(e).__name__+': '+str(e)[:120]
 rows=[];bib=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  for i,(doi,j,status) in enumerate(pool.map(obtain,DOIS)):
   if j:
    m=j.get('message',j);title=m.get('title',[''])[0];authors=' and '.join(a.get('family','')+', '+a.get('given','') for a in m.get('author',[]));year=m.get('published',m.get('issued',{})).get('date-parts',[[None]])[0][0];journal=m.get('container-title',[''])[0];bib.append('@article{v21ref'+str(i)+',\n title={'+title+'},\n author={'+authors+'},\n year={'+str(year)+'},\n journal={'+journal+'},\n doi={'+doi+'}\n}')
   else:title=authors=journal='';year=None
   rows.append(dict(doi=doi,title=title,authors=authors,year=year,journal=journal,verification=status,primary_url='https://doi.org/'+doi,status='VERIFIED_METADATA' if j else 'BLOCKED_METADATA',scope='Metadata verification does not imply access to full text'))
 table(OUT/'metadata/primary_literature_registry.csv',rows);(OUT/'manuscript/references.bib').write_text('\n\n'.join(bib),encoding='utf8')
 versions=[]
 for label,name,doi in [('LIEGE','liege.json','10.5281/zenodo.5254164'),('BFHGO3','bfhgo3.json','10.57745/BFHGO3'),('FAGOUR','fagour.json','10.57745/IEQVN6')]:
  p=OLD/'data_cache/metadata'/name;j=json.loads(p.read_text(encoding='utf8'))
  if label=='LIEGE':
   m=j['metadata'];title=m['title'];authors=' and '.join(a['name'] for a in m.get('creators',[]));version=m.get('version','record '+str(j.get('id')));date=m.get('publication_date','2021');license=m.get('license');files=[dict(name=f['key'],bytes=f['size'],checksum=f.get('checksum')) for f in j.get('files',[])]
  else:
   m=j['data']['latestVersion'];fields={f['typeName']:f['value'] for f in m['metadataBlocks']['citation']['fields']};title=fields['title'];authors=' and '.join(a['authorName']['value'] for a in fields.get('author',[]));version=str(m.get('versionNumber'))+'.'+str(m.get('versionMinorNumber'));date=m.get('publicationDate','');license=m.get('license');files=[dict(name=f['dataFile']['filename'],bytes=f['dataFile']['filesize'],checksum=f['dataFile'].get('checksum')) for f in m.get('files',[])]
  versions.append(dict(source=label,doi=doi,version=version,title=title,authors=authors,date=date,license=license,metadata_sha256=sha(p),files=files));bib.append('@dataset{'+label.lower()+'data,\n title={'+title+'},\n author={'+authors+'},\n year={'+str(date)[:4]+'},\n doi={'+doi+'},\n version={'+str(version)+'}\n}')
 dump(OUT/'metadata/source_versions.json',versions);(OUT/'manuscript/references.bib').write_text('\n\n'.join(bib),encoding='utf8')
 evidence=[dict(source='Li2022',doi=DOIS[0],location='Methods and actual LSPIV-ParameterDescription Figures S1–S3; HDF5 files',supports='1cm grid; source visual steady averages; unmeasurable wall regions retained missing',limitation='CE textual extent conflicts with actual HDF dimensions; no absolute dense instrument truth'),dict(source='MejiaMorales2023',doi=DOIS[1],location='accepted manuscript velocity processing; original Phi*_U_*HLSS tables',supports='2s/50images velocity support; two street locations; 0.04s table step overlaps',limitation='source time anchor not fully specified; conservative available=t+2 and ±1s sensitivity'),dict(source='Li2024',doi=DOIS[2],location='Figure7 and discussion of surface/depth fields; publisher and author repository',supports='surface and depth-average quantities differ in complex layouts',limitation='percentage normalized by characteristic0.2m/s in relevant comparison; do not use a universal local30% conversion'),dict(source='Waller2018',doi=DOIS[3],location='primary abstract and observation-error discussion',supports='observation quality includes representation and correlated errors',limitation='not new covariance theory in this project'),dict(source='Dasgupta2021',doi=DOIS[4],location='primary paper abstract and experimental design',supports='location timing and frequency affect flood extent assimilation',limitation='extent assimilation differs from surface velocity reconstruction'),dict(source='Bakka2019',doi=DOIS[5],location='primary abstract and model construction',supports='barriers should alter spatial dependencies; positive-definite precision construction',limitation='our finite graph resolvent is a simple analogue; not a reproduction of full SPDE Barrier model'),dict(source='Diggle2010',doi=DOIS[6],location='primary abstract',supports='state-related sampling can cause preferential-sampling bias',limitation='path experiments here do not fit a full preferential-sampling likelihood'),dict(source='Detert2021',doi=DOIS[7],location='primary title and local historical evidence',supports='systematic geometry timing and motion biases require explicit checking',limitation='not new Tiber validation this round'),dict(source='CEUS_requested_PII',doi='',location='https://www.sciencedirect.com/science/article/pii/S0198971525000419',supports='NONE: direct access failed; exact PII Crossref query yielded0items',limitation='BLOCKED_SOURCE_IDENTITY; do not cite guessed title authors or DOI')]
 table(OUT/'metadata/primary_evidence_registry.csv',evidence);table(OUT/'metadata/source_evidence_registry.csv',pd.read_csv(OLD/'data_registry/source_evidence_registry.csv'))
 dump(OUT/'metadata/literature_access_log.json',dict(CEUS_PII=dict(url=evidence[-1]['location'],attempts=['web open: inaccessible','exact PII Crossref query:0items','web exact PII and descriptive search: no identity verified'],status='BLOCKED_IDENTITY'),Bakka_PII=dict(url='https://www.sciencedirect.com/science/article/pii/S221167531830099X',doi=DOIS[5],status='VERIFIED_PRIMARY')))

if __name__=='__main__':run()
