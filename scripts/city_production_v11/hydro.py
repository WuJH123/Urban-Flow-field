from .common import *
import shapely
from shapely.geometry import Polygon,box,Point
import xarray as xr
from scipy.spatial import cKDTree

def prepare():
    init();model=json.loads((OUT/'spatial/model_domain.json').read_text(encoding='utf8'));b=load(OUT/'spatial/model_buildings.npz');polys=[Polygon(b['coordinates'][b['indptr'][i]:b['indptr'][i+1]]).buffer(0) for i in range(len(b['height_m']))];fluid=box(0,0,80,60).difference(shapely.union_all(polys));parts=list(fluid.geoms) if hasattr(fluid,'geoms') else [fluid];fluid=max(parts,key=lambda p:p.area);boundary=np.asarray(fluid.exterior.coords)[:-1];holes=[np.asarray(r.coords)[:-1] for r in fluid.interiors]
    # Subdivide only geographic outer side edges so the road-sized openings are
    # represented explicitly rather than imposing momentum across dry hillsides.
    dense=[]
    for a,b in zip(boundary,np.roll(boundary,-1,axis=0)):
        steps=max(1,int(np.ceil(np.linalg.norm(b-a)/2))) if (abs(a[0])<1e-6 and abs(b[0])<1e-6) or (abs(a[0]-80)<1e-6 and abs(b[0]-80)<1e-6) else 1
        dense.extend(a+(b-a)*j/steps for j in range(steps))
    boundary=np.asarray(dense)
    dump(OUT/'transient/domain_geometry.json',dict(model_class='GEOGRAPHY_CONSTRAINED_SCENARIO',boundary=boundary,holes=holes,fluid_area_m2=fluid.area,crs='local metric; exact affine to EPSG2154 in spatial/model_domain.json',boundary_assumption='synthetic road-sized side opening y25..35m; stage-driven wet/dry-compatible boundary, no imposed momentum in dry cells; reflective buildings and other edges',initial_state='thin wet layer or terrain-clipped lake, both numerical assumptions not 2024 measured water depth',roughness_source='frozen scenario assumption, not fitted to test field velocities'))
    dump(OUT/'metadata/hydraulic_implementation_notes.json',dict(before_test_velocity_evaluation=True,windows='ANUGA mesh netCDF needs ASCII relative filename; use worker-local cwd',boundary='stage-driven opening avoids the known historical dry-cell imposed-momentum defect; no sensor/velocity fit',lake='constant free-surface clipped by terrain, high ground dry',not_historical_event_reconstruction=True))
    print('HYDRO_REAL_CITY_DOMAIN',len(boundary),'boundary vertices',len(holes),'holes',flush=True)

def run():
    prepare();python=Path(os.environ.get('HYDROFLOW_ANUGA_PYTHON',str(ROOT/('.venv-hydro-v1/Scripts/python.exe' if os.name=='nt' else '.venv-hydro-v1/bin/python'))));r=subprocess.run([str(python),str(ROOT/'scripts/city_production_v11/hydro_worker.py')],capture_output=True,text=True,encoding='utf8');(OUT/'logs/city_hydro_solver.log').write_text(r.stdout+'\n'+r.stderr,encoding='utf8')
    if r.returncode:raise RuntimeError(r.stderr[-3000:])
    registry=[];mass=[];wetrows=[]
    for scenario in config()['hydro']['scenarios']+['C_H04_BG','C_H05_BG','C_H01_CENTROID']:
        p=OUT/'transient'/f'{scenario}_dx3_dt1_cfl0.9.npz';z=load(p);v=z['values'];wet=v[:,:,0]>.001
        ds=xr.Dataset({name:(('time','cell'),np.where(wet,v[:,:,j],np.nan) if name in ['u_bar','v_bar'] else v[:,:,j]) for j,name in enumerate(['h','eta','u_bar','v_bar','hu','hv'])},coords=dict(time=z['times']));ds['wet_mask']=(('time','cell'),wet);ds['cell_xy']=(('cell','xy'),z['xy']);ds['cell_area_m2']=('cell',z['area']);ds['bed_elevation_m']=('cell',z['bed']);ds['mesh_node']=(('node','xy'),z['points']);ds['mesh_cell']=(('cell','corner'),z['triangles'].astype('i4'));ds['boundary_flux_integral_m3']=('time',z['mass_balance'][:,2]);ds.attrs=dict(model_class='GEOGRAPHY_CONSTRAINED_SCENARIO',source_class='NUMERICAL_HYDRO',reference_type='NUMERICAL_REFERENCE',hydraulic_scenario_id=scenario,terrain_id='IGN_LIDAR_HD_SAMPLED_2m',terrain_sha256=sha(OUT/'spatial/city_terrain.tif'),building_footprint_sha256=sha(OUT/'spatial/model_buildings.npz'),units='SI',surface_velocity_not_measured=True,synthetic_forcing_not_2024_reconstruction=True,coordinate_system_id='model_local_m',coordinate_transform='spatial/model_domain.json',dry_depth_m=.001);ds.to_zarr(OUT/'transient/hydro_reference.zarr',group=scenario,mode='a',zarr_format=2)
        registry.append(dict(hydraulic_scenario_id=scenario,terrain_id='IGN_LIDAR_HD_SAMPLED_2m',boundary_condition_id=scenario,roughness_id='n.04_background' if scenario.endswith('BG') else 'n.03',initial_condition_id='thin_layer_or_lake',mesh_id='conforming_dx3',solver_version=str(z['solver']),model_class='GEOGRAPHY_CONSTRAINED_SCENARIO',duration_s=float(z['times'][-1]),frames=len(z['times']),cells=len(z['xy']),runtime_s=float(z['runtime_s']),reference_file=p.relative_to(OUT),reference_sha256=sha(p),forcing_provenance='frozen synthetic scenario, not inferred from field speeds',split='development' if scenario in ['C_H02','C_H04','C_H04_BG'] else 'independent_hydraulic_test' if scenario in ['C_H05','C_H05_BG'] else 'physical_control'))
        for t,row,w in zip(z['times'],z['mass_balance'],wet):mass.append(dict(scenario=scenario,time_s=t,volume_m3=row[1],boundary_flux_integral_m3=row[2],residual_m3=row[3],minimum_raw_depth_m=row[4],maximum_speed_m_s=row[5],last_internal_solver_dt_s=row[6]));wetrows.append(dict(scenario=scenario,time_s=t,wet_cells=int(w.sum()),wet_area_m2=float(w@z['area'])))
    table(OUT/'transient/hydraulic_scenario_registry.csv',registry);table(OUT/'validation/hydro_mass_balance.csv',mass);table(OUT/'validation/hydro_wet_dry_audit.csv',wetrows)
    coarse=load(OUT/'transient/C_H04_dx3_dt1_cfl0.9.npz');checks=[]
    for name,kind in [('C_H04_dx1.5_dt1_cfl0.9.npz','spatial_refinement'),('C_H04_dx3_dt0.5_cfl0.9.npz','output_sampling_sensitivity_not_CFL'),('C_H04_dx3_dt1_cfl0.45.npz','internal_CFL_sensitivity')]:
        fine=load(OUT/'transient'/name);_,nodes=cKDTree(fine['xy']).query(coarse['xy']);idx=np.abs(fine['times'][:,None]-coarse['times'][None,:]).argmin(0);a=coarse['values'];b=fine['values'][idx][:,nodes];good=(a[:,:,0]>.001)&(b[:,:,0]>.001);v=np.linalg.norm(a[:,:,2:4]-b[:,:,2:4],axis=-1);checks.append(dict(kind=kind,reference_file=name,common_wet_fraction=float(good.mean()),velocity_EPE_m_s=float(v[good].mean()),depth_RMSE_m=float(np.sqrt(np.mean((a[:,:,0][good]-b[:,:,0][good])**2))),hu_MAE_m2_s=float(abs(a[:,:,4][good]-b[:,:,4][good]).mean()),hv_MAE_m2_s=float(abs(a[:,:,5][good]-b[:,:,5][good]).mean()),near_dry_velocity_EPE_m_s=float(v[good&(np.minimum(a[:,:,0],b[:,:,0])<.02)].mean()) if (good&(np.minimum(a[:,:,0],b[:,:,0])<.02)).any() else None,interpretation='numerical support/refinement sensitivity, not a calibrated true error bound'))
    table(OUT/'validation/hydro_convergence_metrics.csv',checks)
    from .bootstrap import experimental_reference
    experimental_reference()
    base=load(OUT/'transient/C_H04_dx3_dt1_cfl0.9.npz');xr.Dataset(dict(mesh_nodes=(('vertex','xy'),base['points']),mesh_cells=(('cell','corner'),base['triangles']),cell_area_m2=('cell',base['area']),bed_elevation_m=('cell',base['bed']),cell_xy=(('cell','xy'),base['xy']))).to_netcdf(OUT/'transient/terrain_boundary.nc',engine='scipy')
    dump(OUT/'validation/transient_hydro_validation_report.json',dict(status='PASS_LIMITED',actual_scenarios=registry,numerical_sensitivity=checks,terrain='actual IGN LiDAR HD elevation samples',buildings='actual IGN footprints; conforming holes and exterior indentations',historical_event_constraints='NOT_ESTABLISHED',BFHGO3_pointwise_comparison='NOT_COMPARABLE: different geometry; original physical hydrographs kept as contextual reference',official_validation='same ANUGA4.2.0 solver as unchanged upstream dry-dam-break validation in v1; reproduced control diagnostics retained'))
if __name__=='__main__':run()
