"""Finite official context checks; daily river flow is never a street inflow."""
from .common import *
from .acquire import fetch
import geopandas as gpd
from shapely.geometry import Point

def run(offline=False):
    p=fetch('https://data.geopf.fr/geocodage/search',OUT/'sources/republique_geocode.json',dict(q='Rue de la Republique Rive-de-Gier',limit=5),offline);j=json.loads(p.read_text(encoding='utf8'));features=j.get('features',[]);rows=[]
    for i,f in enumerate(features):rows.append(dict(candidate=i,geometry=Point(f['geometry']['coordinates']),returned_label=f.get('properties',{}).get('label','UNKNOWN'),street_association_only=True,not_camera_footprint=True))
    if rows:gpd.GeoDataFrame(rows,crs=4326).to_crs(2154).to_file(OUT/'spatial/observation_footprints.gpkg',layer='republique_geocoder_candidates_not_vector_positions',driver='GPKG')
    attempts=[]
    try:
        h=fetch('https://hubeau.eaufrance.fr/api/v2/hydrometrie/obs_elab',OUT/'sources/gier_20241017_daily_context.json',dict(code_entite='V311401001',grandeur_hydro_elab='QmJ',date_debut_obs_elab='2024-10-16',date_fin_obs_elab='2024-10-19',format='json',size=1000),offline);d=json.loads(h.read_text(encoding='utf8'));data=d.get('data',[]);table(OUT/'spatial/river_daily_context.parquet',data if data else [dict(status='NO_RECORDS_RETURNED')]);attempts.append(dict(status='ACTUAL_HTTP_RESPONSE',records=len(data),query_grandeur='QmJ',support='daily river context; not subdaily flood hydrograph, not street inflow'))
    except Exception as e:attempts.append(dict(status='ACCESS_BLOCKED',reason=str(e)))
    dump(OUT/'spatial/historical_event_constraints.json',dict(context_requests=attempts,river_station='V311401001 downstream of core street; distinct support',event_reconstruction='NOT_ESTABLISHED',absolute_video_time='UNKNOWN_SOURCE_TIMEZONE_AND_CLOCK_ERROR',terrain_acquisition_epoch='not proven contemporaneous 2024event',no_sensor_to_street_transfer=True,no_camera_or_field_survey_to_EPSG_transform=True))
if __name__=='__main__':run('--offline' in sys.argv)
