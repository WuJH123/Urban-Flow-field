"""Supplementary diagnostics computed from existing data; no parameter changes."""
from .common import *
from scipy.spatial import cKDTree

def run():
 from shapely.geometry import Polygon,LineString
 models=json.loads((OLD/'configs/liege_model_inputs.json').read_text(encoding='utf8'))['models'];baseline=Polygon(models[0]['boundary']).area;geo=[]
 for model in models:
  outer=Polygon(model['boundary']);fluid=Polygon(model['boundary'],model['holes']);xmin,ymin,xmax,ymax=outer.bounds;box=(xmax-xmin)*(ymax-ymin);cross=fluid.intersection(LineString([(1.4,ymin),(1.4,ymax)]));chords=[g.length for g in cross.geoms] if hasattr(cross,'geoms') else [cross.length]
  geo.append(dict(layout=model['layout'],bounding_area_m2=box,fluid_area_m2=fluid.area,internal_hole_area_m2=outer.area-fluid.area,working_building_fraction=1-fluid.area/baseline,working_fraction_definition='fluid area deficit relative to BD outer road-network polygon; not facility-wide building coverage',solid_or_unmodelled_bbox_fraction=1-fluid.area/box,vertical_cross_section_x_m=1.4,fluid_chord_lengths_m=json.dumps(chords),vehicle_graph_available=False,actual_junction_density='UNKNOWN; sampled graph degree is not road junction count'))
 table(OUT/'tables/topology_geometry_scope_audit.csv',geo)
 d=pd.read_parquet(OUT/'experiments/attribution/development_residuals.parquet');rows=[]
 for tier,g in d.groupby('tier'):
  for lo,hi in [(0,.6),(.6,.8),(.8,1.01)]:
   q=g[(g.correlation>=lo)&(g.correlation<hi)];err=q[['u_surface_m_s','v_surface_m_s']].to_numpy()-q[['reference_u','reference_v']].to_numpy()
   if len(q):rows.append(dict(tier=tier,correlation_min=lo,correlation_max=hi,n=len(q),bias_u=err[:,0].mean(),bias_v=err[:,1].mean(),component_RMSE=np.sqrt(np.mean(err**2)),scope='H04 development actual residual; heteroscedasticity diagnostic, not calibrated probability'))
 table(OUT/'tables/development_heteroscedasticity.csv',rows);rows=[]
 for (tier,clip,pair),g in d.groupby(['tier','clip_id','pair_index']):
  if len(g)<4:continue
  xy=g[['true_x_m','true_y_m']].to_numpy();e=g[['u_surface_m_s','v_surface_m_s']].to_numpy()-g[['reference_u','reference_v']].to_numpy();dist,ii=cKDTree(xy).query(xy,k=2)
  for component in [0,1]:
   a=e[:,component];b=a[ii[:,1]];corr=np.corrcoef(a,b)[0,1] if a.std()>1e-12 and b.std()>1e-12 else np.nan;rows.append(dict(tier=tier,clip=clip,pair=pair,component=component,n=len(g),median_neighbour_distance_m=np.median(dist[:,1]),neighbour_error_correlation=corr,scope='nearest pairs on generated material coordinates; descriptive correlated pairs, not independent samples'))
 table(OUT/'tables/development_spatial_error_correlation.csv',rows)
 # Actual time quadrature vs frozen equal-cadence snapshot statistic. Preserve both.
 rows=[]
 for f in (OUT/'experiments/independent_validation').glob('*image_predictions.npz'):
  z=load(f);m=z['wet'];w=z['weight'];tw=np.full(m.shape[0],2.);tw[[0,-1]]=1.;wt=w*tw[:,None]
  for method in ['background','frozen_v20','development_error_revision']:
   e=np.linalg.norm(z[method]-z['reference'],axis=-1);rows.append(dict(case=f.stem.split('_image')[0],method=method,frozen_equal_snapshot_EPE=np.average(e[m],weights=w[m]),endpoint_corrected_trapezoidal_EPE=np.average(e[m],weights=wt[m]),time_extent_s=180.,snapshot_count=len(m),scope='post-freeze quadrature sensitivity only; no test-based rule selection'))
 table(OUT/'tables/evaluation_time_quadrature_sensitivity.csv',rows)
 # Numerical sensitivity on the SAME selected fusion support, not a full-grid mismatch.
 root=OUT/'experiments/independent_validation/city/transient';h=load(root/'V21_H08_dx3_dt1_cfl0.9.npz');fine=load(root/'V21_H08_dx1.5_dt1_cfl0.9.npz');ids=np.arange(len(h['xy']))[::max(1,int(np.ceil(len(h['xy'])/120)))];_,near=cKDTree(fine['xy']).query(h['xy'][ids]);ti=np.arange(0,181,2);a=h['values'][ti][:,ids];b=fine['values'][ti][:,near];wet=(a[:,:,0]>.001)&(b[:,:,0]>.001);weight=np.broadcast_to(h['area'][ids],wet.shape);e=np.linalg.norm(a[:,:,2:4]-b[:,:,2:4],axis=-1);dump(OUT/'validation/independent_grid_same_support.json',dict(case='V21_H08',coarse_cells=len(h['xy']),fine_cells=len(fine['xy']),fusion_nodes=len(ids),common_wet_samples=int(wet.sum()),area_weighted_velocity_difference_m_s=float(np.average(e[wet],weights=weight[wet])),comparison='nearest fine centroid at same coarse fusion locations, 91 actual snapshots; different mesh and wet support, sensitivity not truth uncertainty'))
 # Explicit dependency hash manifest for input files outside the historical v2 tree.
 paths=list((ROOT/'pilot_v02/sources/liege').glob('**/*.h5'));paths+=list((ROOT/'pilot_v02/sources/liege').glob('LSPIV-ParameterDescription.*'));paths+=list((V11/'transient').glob('C_H04*.npz'))
 for folder in (V11/'motion').glob('C_H04_*'):
  if folder.is_dir():paths+=list(folder.glob('*.npz'))
 table(OUT/'metadata/additional_input_manifest.csv',[dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(set(paths)) if p.is_file()])
 dump(OUT/'metadata/evaluation_scope.json',dict(primary_city_metric='cell-area weighted, equal-cadence snapshot EPE on selected wet centroids; not a continuous exact time integral',time_snapshots='0,2,...,180s; support endpoint quadrature sensitivity also saved',city_Pi_c='conditional model-cell footprint times observation interval divided by a2s equal-snapshot wet support proxy; not certified optical footprint or vehicle access',liege_area='uniform5cm reference sample support; source PIV footprint2cm',bfh='only measured local scalar speeds; source2s support; conservative availability=t+2',shared_error='working latent video bias; no instrument-certified covariance'))

if __name__=='__main__':run()
