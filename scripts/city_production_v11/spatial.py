from .common import *
from .acquire import fetch
import geopandas as gpd,pyproj,rasterio
from rasterio.transform import from_origin
import shapely
from shapely.geometry import shape,Point,LineString,box
import unicodedata,concurrent.futures

def plain(s):return unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().upper()
def run(offline=False):
    init();fetch('https://data.geopf.fr/geocodage/search',OUT/'sources/ign_geocode.json',dict(q='Rue Claude Drivon Rive-de-Gier',limit=5),offline);fetch('https://data.geopf.fr/wfs/ows',OUT/'sources/ign_wfs.xml',dict(SERVICE='WFS',VERSION='2.0.0',REQUEST='GetCapabilities'),offline);core=json.loads((OUT/'sources/ign_geocode.json').read_text(encoding='utf8'))['features'][0];lon,lat=core['geometry']['coordinates'];forward=pyproj.Transformer.from_crs(4326,2154,always_xy=True);inverse=pyproj.Transformer.from_crs(2154,4326,always_xy=True);cx,cy=forward.transform(lon,lat);sources=[];layers={}
    for name in ['batiment','troncon_de_route','troncon_hydrographique']:
        layer='BDTOPO_V3:'+name;cap=(OUT/'sources/ign_wfs.xml').read_text(encoding='utf8');
        if layer not in cap:raise ValueError('Layer not in real capabilities: '+layer)
        p=fetch('https://data.geopf.fr/wfs/ows',OUT/'sources'/('bdtopo_'+name+'.geojson'),dict(SERVICE='WFS',VERSION='2.0.0',REQUEST='GetFeature',TYPENAMES=layer,SRSNAME='EPSG:2154',BBOX=f'{cx-300},{cy-300},{cx+300},{cy+300},EPSG:2154',COUNT=5000,OUTPUTFORMAT='application/json'),offline)
        j=json.loads(p.read_text(encoding='utf8'))
        if int(j.get('numberMatched',0))>5000:raise ValueError('WFS incomplete pagination')
        d=gpd.GeoDataFrame.from_features(j['features'],crs=2154);layers[name]=d;d.to_file(OUT/'spatial/city_context.gpkg',layer=name,driver='GPKG');sources.append(dict(source_id=layer,uri='https://data.geopf.fr/wfs/ows',local_file=p.relative_to(OUT),sha256=sha(p),features=len(d),crs='EPSG:2154',version='actual captured WFS response; feature dates retained',license='Licence Ouverte 2.0; RGE official metadata',acquisition_epoch='varies by feature, not assumed 2024'))
    roads=layers['troncon_de_route'];chosen=roads[roads.drop(columns='geometry').apply(lambda row:' '.join(str(v) for v in row),axis=1).map(plain).str.contains('DRIVON')]
    if chosen.empty:raise ValueError('Actual road-name association not established; cannot call nearest arbitrary road Claude Drivon')
    merged=shapely.line_merge(shapely.union_all(chosen.geometry));lines=list(merged.geoms) if hasattr(merged,'geoms') else [merged];road=max(lines,key=lambda l:l.length);point=road.interpolate(road.project(Point(cx,cy)));center=np.array([point.x,point.y]);s=road.project(point);p0=road.interpolate(max(0,s-15));p1=road.interpolate(min(road.length,s+15));axis=np.array([p1.x-p0.x,p1.y-p0.y]);axis/=np.linalg.norm(axis);rotation=np.column_stack([axis,[-axis[1],axis[0]]]);origin=center-rotation@np.array([40.,30.]);dump(OUT/'spatial/model_domain.json',dict(city='Rive-de-Gier',core_street='Rue Claude Drivon',source_road_feature_count=len(chosen),road_length_m=road.length,local_to_epsg2154_rotation=rotation,local_to_epsg2154_origin_m=origin,local_extent_m=[0,80,0,60],vertical_datum='source IGN metadata; local service acc recorded, no measured 2024 water-level datum',field_survey_to_city_transform='UNRESOLVED; never attach street centroid to every velocity vector'))
    chosen.to_file(OUT/'spatial/observation_footprints.gpkg',layer='street_association_not_camera_footprint',driver='GPKG');
    # Official LiDAR-HD point service is sampled, not misrepresented as a native .5m tile.
    step=config()['spatial']['terrain_sampling_m'];xs=np.arange(center[0]-70,center[0]+70+step/2,step);ys=np.arange(center[1]-70,center[1]+70+step/2,step);xx,yy=np.meshgrid(xs,ys);lo,la=inverse.transform(xx.ravel(),yy.ravel());chunks=list(range(0,len(lo),100))
    def one(start):
        stop=min(start+100,len(lo));params=dict(lon='|'.join(f'{v:.9f}' for v in lo[start:stop]),lat='|'.join(f'{v:.9f}' for v in la[start:stop]),resource='ign_lidar_hd_mnt_multi_wld',zonly='false');p=fetch('https://data.geopf.fr/altimetrie/1.0/calcul/alti/rest/elevation.json',OUT/'sources/elevation_samples'/f'{start:05}.json',params,offline);j=json.loads(p.read_text(encoding='utf8'));a=j.get('elevations',[])
        if len(a)!=stop-start:raise ValueError('Elevation response count mismatch')
        z=np.array([r.get('z',np.nan) for r in a],float)
        if not np.isfinite(z).all() or (z<-1000).any():raise ValueError('LiDAR coverage gap; explicit RGE fallback required, not zero-filled')
        print('CITY_ELEVATIONS',start,stop,flush=True);return start,z
    elevation=np.full(len(lo),np.nan)
    with concurrent.futures.ThreadPoolExecutor(max_workers=config()['workers']) as ex:
        for start,z in ex.map(one,chunks):elevation[start:start+len(z)]=z
    bed=elevation.reshape(xx.shape);profile=dict(driver='GTiff',height=len(ys),width=len(xs),count=1,dtype='float32',crs='EPSG:2154',transform=from_origin(xs[0]-step/2,ys[-1]+step/2,step,step),compress='DEFLATE',tiled=True,blockxsize=128,blockysize=128,nodata=-9999.)
    with rasterio.open(OUT/'spatial/city_terrain.tif','w',**profile) as d:d.write(bed[::-1].astype('f4'),1);d.update_tags(source='IGN LiDAR HD MNT official elevation API',source_resource='ign_lidar_hd_mnt_multi_wld',representation='derived regular 2m point samples; provider nominal .5m, not native tile resolution',historical_event_reconstruction='false',license='Licence Ouverte 2.0')
    np.savez_compressed(OUT/'spatial/terrain_samples.npz',xs=xs,ys=ys,elevation_m=bed,model_origin=origin,model_rotation=rotation)
    buildings=layers['batiment'];polys=[];heights=[]
    for _,row in buildings.iterrows():
        geom=row.geometry
        if geom is None or geom.is_empty:continue
        for poly in geom.geoms if hasattr(geom,'geoms') else [geom]:
            if poly.geom_type!='Polygon':continue
            pts=(np.asarray(poly.exterior.coords)[:,:2]-origin)@rotation
            if pts[:,0].max()<0 or pts[:,0].min()>80 or pts[:,1].max()<0 or pts[:,1].min()>60:continue
            value=row.get('hauteur',None);height=float(value) if value is not None and pd.notna(value) and float(value)>0 else 8.;polys.append(pts);heights.append(dict(height_m=height,basis='IGN height attribute' if value is not None and pd.notna(value) and float(value)>0 else 'ASSUMED_8m_not_measured',source_feature_id=str(row.get('cleabs','UNKNOWN'))))
    flat=np.concatenate(polys) if polys else np.empty((0,2));ptr=np.cumsum([0]+[len(p) for p in polys]);np.savez_compressed(OUT/'spatial/model_buildings.npz',coordinates=flat,indptr=ptr,height_m=np.array([r['height_m'] for r in heights]));table(OUT/'spatial/building_height_provenance.csv',heights);sources.append(dict(source_id='IGN_LIDAR_HD_MNT_SAMPLED',uri='https://data.geopf.fr/altimetrie/1.0/calcul/alti/rest/elevation.json',local_file='spatial/city_terrain.tif',sha256=sha(OUT/'spatial/city_terrain.tif'),features=len(lo),crs='EPSG:2154',version='retrieval content hashes; source acquisition date not independently established',license='Licence Ouverte 2.0',acquisition_epoch='UNKNOWN'))
    table(OUT/'spatial/city_source_inventory.csv',sources);dump(OUT/'spatial/coordinate_transform_registry.json',dict(model_local_to_epsg2154=dict(rotation=rotation,origin_m=origin,known=True),field_author_local_to_epsg2154=dict(known=False,scope='street-level only; no true common camera footprint certified'),vertical='IGN source elevations retained; source-author local water level not shifted into this datum'))
    dump(OUT/'validation/city_georeferencing_report.json',dict(status='PASS_LIMITED',official_street_association=True,city_crs='EPSG:2154',field_vector_exact_geolocation=False,street_level_location=[cx,cy],terrain_shape=bed.shape,terrain_sample_spacing_m=step,terrain_min_m=float(bed.min()),terrain_max_m=float(bed.max()),source_nominal_resolution='.5m LiDAR HD; sampled onto2m derived grid',buildings_in_model=len(polys),model_class='GEOGRAPHY_CONSTRAINED_SCENARIO',historical_event_geometry_certified=False,footprint_semantics='street association geometry, not observed water extent'))
    print('CITY_CONTEXT_READY',bed.shape,len(polys),'model buildings',flush=True)
if __name__=='__main__':run('--offline' in sys.argv)
