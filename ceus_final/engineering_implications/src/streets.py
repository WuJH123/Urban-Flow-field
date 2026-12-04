"""Source-road corridors, physical supports and per-street reconstruction benefits."""
from .common import *
from shapely.geometry import box,mapping
from shapely.ops import transform,substring,unary_union,nearest_points
import geopandas as gpd
from .experiments import Updater

def segment_units(z,dom,controlled=False):
 lines=[];names=[];sourceids=[]
 if controlled:
  original=[LineString([(0,29),(80,29)]),LineString([(0,53),(80,53)])]+[LineString([(x,0),(x,60)]) for x in [10,38,66]];original=[q.intersection(dom) for q in original];pieces=unary_union(original)
  original=list(pieces.geoms) if hasattr(pieces,'geoms') else [pieces];labels=[f'controlled_corridor_{i}' for i in range(len(original))];ids=labels
 else:
  model=json.loads((V22/'experiments/city/spatial/model_domain.json').read_text(encoding='utf8'));R=np.array(model['local_to_epsg2154_rotation']);origin=np.array(model['local_to_epsg2154_origin_m']);roads=gpd.read_file(ROOT/'city_production_v11/rive_de_gier/spatial/city_context.gpkg',layer='troncon_de_route')
  def local(x,y,z=None):
   a=(np.c_[x,y]-origin)@R;return a[:,0],a[:,1]
  original=[];labels=[];ids=[]
  for rr in roads.itertuples():
   geom=transform(local,rr.geometry).intersection(dom)
   parts=list(geom.geoms) if hasattr(geom,'geoms') else [geom]
   for g in parts:
    if g.geom_type=='LineString' and g.length>2:original.append(g);labels.append(str(rr.nom_collaboratif_gauche));ids.append(rr.cleabs)
 for line,name,sourceid in zip(original,labels,ids):
  for a in np.arange(0,line.length,20):
   s=substring(line,float(a),min(a+20,line.length))
   if s.length>.5:lines.append(s);names.append(name);sourceids.append(sourceid)
 if not lines:raise RuntimeError('No source-supported street units')
 def owner(point):
  order=np.argsort([point.distance(line) for line in lines])
  for i in order:
   foot=nearest_points(point,lines[i])[1]
   if dom.buffer(1e-7).covers(LineString([point,foot])):return int(i)
  return -1
 labels_node=np.array([owner(Point(p)) for p in z['xy']]);patches=[[] for _ in lines];lo,bot,hi,top=dom.bounds
 # 1m corridor polygonization is geometry support only, not hydraulic regridding.
 for x in np.arange(np.floor(lo),np.ceil(hi),1):
  for y in np.arange(np.floor(bot),np.ceil(top),1):
   cell=box(x,y,x+1,y+1).intersection(dom)
   if cell.area>1e-8:
    i=owner(cell.representative_point())
    if i>=0:patches[i].append(cell)
 units=[];endpoints=[Point(c) for l in lines for c in [l.coords[0],l.coords[-1]]]
 for i,l in enumerate(lines):
  junction=any(sum(p.distance(q)<.2 for q in endpoints)>=3 for p in [Point(l.coords[0]),Point(l.coords[-1])]);units.append(dict(street_id=f'S{i:02}',street_index=i,road_name=names[i],source_road_id=sourceids[i],area_m2=unary_union(patches[i]).area if patches[i] else 0.,length_m=l.length,junction_flag=junction,definition='nearest visible road-centerline corridor, clipped to fluid domain, 1m polygonization; not surveyed carriageway width',geometry=unary_union(patches[i]) if patches[i] else l.buffer(.1).intersection(dom),centerline=l))
 return units,labels_node

def run():
 init();results=pd.read_csv(OUT/'tables/mixed_sensing_all_results.csv');rows=[];bandrows=[];units_registry=[];map_features={};case_summaries=[]
 for case in cases():
  z,dom=context(case);units,labels=segment_units(z,dom,case['history'].startswith('J'));up=Updater(z,dom);D=up.geo['geodesic'];area=np.max(z['weights'],axis=0)/2;maxT=z['times'][-1];feature=[dict(**{k:v for k,v in u.items() if k not in ['geometry','centerline']},geometry=mapping(u['geometry']),centerline_geometry=mapping(u['centerline'])) for u in units];dump(OUT/f'maps/{case["id"]}_corridors_local.geojson',dict(type='FeatureCollection',coordinate_system='controlled local metres' if case['history'].startswith('J') else 'local metres, EPSG2154 transform in metadata',features=[dict(type='Feature',properties={k:v for k,v in x.items() if k not in ['geometry','centerline_geometry']},geometry=x['geometry']) for x in feature]));np.savez_compressed(OUT/f'experiments/contexts/{case["id"]}_street_support.npz',street_index=labels,geodesic=D,xy=z['xy'],representative_area=area)
  units_registry.extend(dict(case=case['id'],**{k:v for k,v in u.items() if k not in ['geometry','centerline']},target_nodes=int((labels==u['street_index']).sum())) for u in units)
  subset=results[results.id==case['id']]
  for rr in subset.to_dict('records'):
   pred=load(OUT/rr['prediction_file'])['prediction'];q=pd.read_parquet(OUT/rr['input_file']);ids=q.node_id.to_numpy(int);observed_labels=set(labels[ids]);gdist=D[:,ids].min(1) if len(ids) else np.full(len(labels),np.inf);edist=np.linalg.norm(z['xy'][:,None]-z['xy'][ids][None],axis=-1).min(1) if len(ids) else np.full(len(labels),np.inf);touched=np.zeros(len(labels),bool);touched[np.unique(ids)]=True
   for u in units:
    mask=labels==u['street_index'];w=z['weights']*mask[None];metrics=metric(pred,z['reference'],z['background'],w);valid=w>0;speed=np.linalg.norm(z['reference'],axis=-1);pspeed=np.linalg.norm(pred,axis=-1);point_valid=mask&(area>0);spw=area[None]*mask[None]*(z['weights']>0);den=spw.sum(1);rv=np.divide((spw*speed).sum(1),den,out=np.full(len(den),np.nan),where=den>0);pv=np.divide((spw*pspeed).sum(1),den,out=np.full(len(den),np.nan),where=den>0);v=(pred-z['reference']);obs=q[np.isin(q.node_id,np.flatnonzero(mask))];last=float(obs.t_end_s.max()) if len(obs) else np.nan;refmean=np.sum(z['reference']*w[...,None],axis=(0,1))/w.sum() if w.sum() else np.array([np.nan,np.nan]);bgmean=np.sum(z['background']*w[...,None],axis=(0,1))/w.sum() if w.sum() else refmean;prmean=np.sum(pred*w[...,None],axis=(0,1))/w.sum() if w.sum() else refmean;mdir=valid&(speed>.001)&(pspeed>.001);dot=np.sum(z['reference']*pred,-1)/np.maximum(speed*pspeed,1e-20);angles=np.degrees(np.arccos(np.clip(dot,-1,1)));direction=np.average(angles[mdir],weights=w[mdir]) if mdir.any() else np.nan;ww=np.minimum(w[1:],w[:-1]);derr=(np.diff(pred,axis=0)-np.diff(z['reference'],axis=0))/np.diff(z['times'])[:,None,None];drmse=np.sqrt(np.sum(ww*np.sum(derr*derr,-1))/ww.sum()) if ww.sum() else np.nan
    row=dict(configuration_id=rr['configuration_id'],case=case['id'],history=case['history'],kind=case['kind'],total_budget=rr['total_budget'],mobile_fraction=rr['mobile_fraction'],resource=rr['resource'],quality=rr['quality'],method=rr['method'],street_id=u['street_id'],street_index=u['street_index'],road_name=u['road_name'],area_m2=u['area_m2'],length_m=u['length_m'],junction_flag=u['junction_flag'],n_target_nodes=int(mask.sum()),support_weight_sum=w.sum(),observed_street=u['street_index'] in observed_labels,observation_count=len(obs),observation_interval_union_s=union_duration(obs.t_start_s,obs.t_end_s),last_observation_time_s=last,direct_age_at_end_s=maxT-last,hydraulic_distance_m=np.average(gdist[mask],weights=area[mask]) if mask.any() and area[mask].sum()>0 else np.nan,euclidean_distance_m=np.average(edist[mask],weights=area[mask]) if mask.any() and area[mask].sum()>0 else np.nan,connected_to_observations=bool(np.any(np.isfinite(gdist[mask]))),**metrics,u_reference=refmean[0],v_reference=refmean[1],u_background=bgmean[0],v_background=bgmean[1],u_reconstructed=prmean[0],v_reconstructed=prmean[1],u_bias=np.sum(v[:,:,0]*w)/w.sum() if w.sum() else np.nan,v_bias=np.sum(v[:,:,1]*w)/w.sum() if w.sum() else np.nan,direction_error_deg=direction,peak_street_speed_error_m_s=np.nanmax(pv)-np.nanmax(rv) if np.isfinite(rv).any() else np.nan,temporal_change_RMSE_m_s2=drmse,prediction_file=rr['prediction_file'],input_file=rr['input_file'],context_file=rr['context_file'],support_file=f'experiments/contexts/{case["id"]}_street_support.npz',reference_grade='C controlled numerical',evaluation_weight='historical target area*time support; corridor area/length descriptive, not substituted for node weights');rows.append(row)
    if case['id']=='H08_roughness' and rr['total_budget']==60 and rr['quality']=='empirical' and rr['resource']=='effective' and rr['method']=='V2' and rr['mobile_fraction'] in [0,.5,1]:map_features.setdefault(rr['mobile_fraction'],[]).append((u,row))
   for bi,mask in [('0_8m',gdist<=8),('8_16m',(gdist>8)&(gdist<=16)),('over16m',(gdist>16)&np.isfinite(gdist)),('unreachable',~np.isfinite(gdist))]:bandrows.append(dict(configuration_id=rr['configuration_id'],case=case['id'],history=case['history'],method=rr['method'],quality=rr['quality'],resource=rr['resource'],total_budget=rr['total_budget'],mobile_fraction=rr['mobile_fraction'],hydraulic_distance_band=bi,n_nodes=int(mask.sum()),**metric(pred,z['reference'],z['background'],z['weights']*mask[None])))
  table('street_segment_reconstruction_metrics',rows);print('STREET',case['id'],len(rows),flush=True)
 table('hydraulic_distance_gain_response',bandrows);pd.DataFrame(units_registry).to_csv(OUT/'metadata/street_unit_registry.csv',index=False);export_maps(map_features)
 d=pd.DataFrame(rows);d=d[d.n_target_nodes>0];summary=[];unseen=[]
 for cid,g in d.groupby('configuration_id'):
  # Street-summary quantiles are across sampled street units, not independent events.
  good=g[np.isfinite(g.EPE)];u=good[~good.observed_street];ue=np.average(u.EPE,weights=u.support_weight_sum) if len(u) else np.nan;ub=np.average(u.background_EPE,weights=u.support_weight_sum) if len(u) else np.nan;summary.append(dict(configuration_id=cid,case=g.case.iloc[0],n_streets=len(good),street_error_p50=good.EPE.quantile(.5),street_error_p90=good.EPE.quantile(.9),street_error_p95=good.EPE.quantile(.95),worst_street_EPE=good.EPE.max(),improved_street_fraction=(good.gain>0).mean(),degraded_street_fraction=(good.gain<0).mean(),high_background_error_street_remaining_EPE=good[good.background_EPE>=good.background_EPE.quantile(.75)].EPE.mean(),unobserved_street_gain=1-ue/ub if ub>0 else np.nan,unobserved_street_EPE=ue,unobserved_background_EPE=ub,unobserved_absolute_improvement=ub-ue,unobserved_streets=len(u),error_grouping='reference-based P75, post-evaluation only; never average individual relative gains near zero'))
  for observed,q in good.groupby('observed_street'):
   ep=np.average(q.EPE,weights=q.support_weight_sum);be=np.average(q.background_EPE,weights=q.support_weight_sum);unseen.append(dict(configuration_id=cid,case=g.case.iloc[0],observed_street=observed,n_streets=len(q),pooled_street_gain=1-ep/be if be>0 else np.nan,pooled_street_EPE=ep,pooled_background_EPE=be,absolute_improvement_m_s=be-ep,connected_streets=q.connected_to_observations.sum(),gain_weighting='pooled original area*time support; street quantiles separately unit-weighted'))
 table('spatial_information_gap_summary',summary);table('unobserved_street_benefits',unseen)

def export_maps(data):
 model=json.loads((V22/'experiments/city/spatial/model_domain.json').read_text(encoding='utf8'));R=np.array(model['local_to_epsg2154_rotation']);origin=np.array(model['local_to_epsg2154_origin_m'])
 def world(x,y,z=None):
  a=np.c_[x,y]@R.T+origin;return a[:,0],a[:,1]
 for filename,fraction in [('observed_street_segments',.5),('background_velocity_error',.5),('fixed_sensing_gain',0),('mobile_sensing_gain',1),('hybrid_sensing_gain',.5),('remaining_information_gaps',.5)]:
  rows=[]
  for u,r in data[fraction]:
   attrs={k:v for k,v in r.items() if k not in ['prediction_file','input_file','context_file','support_file']};rows.append(dict(**attrs,geometry=transform(world,u['geometry'])))
  g=gpd.GeoDataFrame(rows,crs='EPSG:2154');g.to_file(OUT/f'maps/{filename}.gpkg',layer='street_results',driver='GPKG');g.to_crs(4326).to_file(OUT/f'maps/{filename}.geojson',driver='GeoJSON')
 dump(OUT/'metadata/map_scope.json',dict(case='H08_roughness',method='V2',quality='empirical',budget=60,resource='effective',hybrid_mobile_fraction=.5,selection='predeclared representative condition, not highest gain',CRS='EPSG2154; GeoJSON exported EPSG4326',local_to_epsg2154_rotation=R.tolist(),origin=origin.tolist(),geometry='source-road visible corridors; polygonization1m; not surveyed street widths',quantities='controlled flow reconstruction error, not real-event observed velocity or safety rating'))
