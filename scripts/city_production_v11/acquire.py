from .common import *
import requests,concurrent.futures

def fetch(url,path,params=None,offline=False):
    path=Path(path)
    if path.exists():return path
    if offline:raise FileNotFoundError(path)
    path.parent.mkdir(parents=True,exist_ok=True);attempts=[]
    for i in range(2):
        try:
            r=requests.get(url,params=params,timeout=(12,45));attempts.append(dict(url=r.url,http_status=r.status_code,bytes=len(r.content),attempt=i+1));dump(path.with_suffix(path.suffix+'.http.json'),attempts);r.raise_for_status();path.write_bytes(r.content);return path
        except requests.RequestException as e:
            attempts.append(dict(error=str(e),attempt=i+1));dump(path.with_suffix(path.suffix+'.http.json'),attempts)
    raise RuntimeError('Source access failed: '+url)

def probe():
    init();urls={
      'ign_geocode.json':('https://data.geopf.fr/geocodage/search',dict(q='Rue Claude Drivon Rive-de-Gier',limit=5)),
      'ign_wfs.xml':('https://data.geopf.fr/wfs/ows',dict(SERVICE='WFS',VERSION='2.0.0',REQUEST='GetCapabilities')),
      'ign_elevation_resources.json':('https://data.geopf.fr/altimetrie/1.0/resources',None),
      'ign_wcs.xml':('https://data.geopf.fr/wcs',dict(SERVICE='WCS',REQUEST='GetCapabilities',VERSION='2.0.1')),
      'ign_rge_metadata.json':('https://www.data.gouv.fr/api/1/datasets/rge-alti-r/',None),
      'ign_lidar_metadata.json':('https://www.data.gouv.fr/api/1/datasets/mnt-lidar-hd/',None),
      'fudaa_project.json':('https://gitlab.com/api/v4/projects/fudaa%2Ffudaa-lspiv',None),
      'hydro_station.json':('https://hubeau.eaufrance.fr/api/v2/hydrometrie/referentiel/stations',dict(code_station='V311401001',format='json'))}
    def one(item):
        name,(url,params)=item
        try:p=fetch(url,OUT/'sources'/name,params);print('SOURCE_PROBE',name,'HTTP_OK',p.stat().st_size,flush=True)
        except Exception as e:print('SOURCE_PROBE',name,'BLOCKED',str(e),flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:list(ex.map(one,urls.items()))
if __name__=='__main__':probe()
