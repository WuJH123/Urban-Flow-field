from .common import *
import xarray as xr
from scipy.spatial import cKDTree
def run():
    import os
    init();worker=ROOT/'scripts/local_validation_v1/hydro_worker.py';python=Path(os.environ.get('HYDROFLOW_ANUGA_PYTHON',str(ROOT/('.venv-hydro-v1/Scripts/python.exe' if os.name=='nt' else '.venv-hydro-v1/bin/python'))))
    if not python.exists():raise FileNotFoundError('Separate ANUGA environment missing')
    r=subprocess.run([str(python),str(worker)],capture_output=True,text=True,encoding='utf8');(OUT/'logs/hydro_stage_stdout.log').write_text(r.stdout+'\n'+r.stderr,encoding='utf8')
    if r.returncode:raise RuntimeError(r.stderr[-2000:])
    registry=[];mass=[]
    for scenario in ['LAKE','S01','S02','S03','S02_BACKGROUND']:
        p=OUT/'transient'/f'{scenario}_dx0.4_dt0.2_dry1mm_boundaryfix.npz';z=np.load(p);v=z['values'];wet=v[:,:,0]>.001
        d=xr.Dataset({k:(('time','node'),np.where(wet,v[:,:,i],np.nan).astype('f4') if k in ['u_bar','v_bar'] else v[:,:,i]) for i,k in enumerate(z['variables'])},coords=dict(time=z['times'],node=np.arange(len(z['xy']))));d['wet_mask']=(('time','node'),wet);d['world_xy']=(('node','component'),z['xy']);d['area_m2']=('node',z['area']);d['bed_elevation_m']=('node',z['bed']);d.attrs=dict(source_class='NUMERICAL_HYDRO',solver='ANUGA4.2.0_DE1',surface_velocity_not_measured=True,generative_surface_hypothesis='u_surface=u_bar only for particle advection',numerical_dry_depth_m=.001,building_hole=[5,7,1.5,2.5],physical_unit='SI',not_MURI_experiment_reproduction=True);d.to_zarr(OUT/'transient/hydro_reference.zarr',group=scenario,mode='a',zarr_format=2)
        for row in z['mass_balance']:mass.append(dict(scenario=scenario,t_s=row[0],volume_m3=row[1],boundary_flux_integral_m3=row[2],residual_m3=row[3],minimum_raw_depth_m=row[4],maximum_speed_numeric_m_s=row[5],last_solver_step_s=row[6]))
        registry.append(dict(scenario=scenario,reference_file=p.relative_to(OUT).as_posix(),cells=len(z['xy']),frames=len(z['times']),runtime_s=float(z['runtime_s']),wet_cells_start=int(wet[0].sum()),wet_cells_end=int(wet[-1].sum()),maximum_depth_m=float(v[:,:,0].max()),maximum_wet_speed_m_s=float(np.nanmax(np.where(wet,np.linalg.norm(v[:,:,2:4],axis=-1),np.nan))),maximum_mass_residual_m3=float(abs(z['mass_balance'][:,3]).max()),source_class='NUMERICAL_HYDRO',role='perturbed background, never truth' if scenario.endswith('BACKGROUND') else 'reference scenario'))
    table(OUT/'transient/hydro_scenario_registry.csv',registry);table(OUT/'transient/hydro_mass_balance.csv',mass)
    z=np.load(OUT/'transient/S02_dx0.4_dt0.2_dry1mm_boundaryfix.npz');xr.Dataset(dict(bed_elevation_m=('node',z['bed']),area_m2=('node',z['area']),world_xy=(('node','xy'),z['xy']),mesh_points=(('vertex','xy'),z['points']),triangles=(('node','corner'),z['triangles'].astype('i4'))),attrs={'slope':.005,'manning_n':.02,'inlet_open_y_m':'1..3; reflecting curbs','outlet':'stage boundary; S03 temporary stage rise','building_hole':'x5..7 y1.5..2.5'}).to_netcdf(OUT/'transient/terrain_and_boundary.nc',engine='scipy')
    tests=[]
    for fname,kind in [('S02_dx0.2_dt0.2_dry1mm_boundaryfix.npz','spatial_mesh_refinement'),('S02_dx0.4_dt0.1_dry1mm_boundaryfix.npz','yield/output_interval_sensitivity')]:
        zz=np.load(OUT/'transient'/fname);_,idx=cKDTree(zz['xy']).query(z['xy']);timeids=np.abs(zz['times'][:,None]-z['times'][None,:]).argmin(0);a=z['values'];b=zz['values'][timeids][:,idx];valid=(a[:,:,0]>.001)&(b[:,:,0]>.001);tests.append(dict(kind=kind,comparison_file=fname,depth_rmse_m=float(np.sqrt(np.mean((a[:,:,0]-b[:,:,0])**2))),velocity_epe_m_s=float(np.linalg.norm(a[:,:,2:4][valid]-b[:,:,2:4][valid],axis=-1).mean()),common_wet_fraction=float(valid.mean()),interpretation='sensitivity, not exact solution or calibrated error bound'))
    table(OUT/'transient/hydro_convergence_metrics.csv',tests)
    experiment=[];variables=[];tables=[]
    for p in sorted((OUT/'sources/experiment').glob('*.tab')):
        with p.open(encoding='utf8') as f:header=f.readline().strip();units=f.readline().strip()
        d=pd.read_csv(p,sep=';',skiprows=2,header=None);storage=p.name.split('_')[0];kind='surface_velocity' if '_U_' in p.name else 'discharge_depth'
        if p.name.startswith('SteadyFlow'):
            variables.append(dict(file=p.name,kind='steady_summary_not_a_time_series',first_header=header,units_header=units,source_sha256=sha(p)));continue
        variables.append(dict(file=p.name,storage=storage,first_header=header,units_header=units,records=len(d),time_start_s=float(d.iloc[0,0]),time_end_s=float(d.iloc[-1,0]),kind=kind,source_sha256=sha(p),individual_repeat_id='NOT_PROVIDED_IN_FILE; paper ensemble protocol separately documented'))
        if p.name in ['Phi0_Inflow_Outflow_and_Stage_Hydrographs_HLSS.tab','Phi0_U_InflowHydrograph_HLSS.tab']:
            labels=header.split(';');unit=units.split(';')
            for k in range(1,len(d.columns)):
                vals=d.iloc[:,k].to_numpy(float);scale=.001 if '(mm)' in unit[k] or '(l/s)' in unit[k] else 1.;good=np.isfinite(vals)
                for t,value in zip(d.iloc[:,0][good],vals[good]):experiment.append(dict(time_s=t,variable=labels[k],value_SI=value*scale,unit='m' if '(mm)' in unit[k] else 'm3/s' if '(l/s)' in unit[k] else 'm/s',source=p.name,storage='Phi0',hydrograph='H.LSS',reference_type='INSTRUMENT_REFERENCE' if kind=='discharge_depth' else 'PUBLISHED_IMAGE_VELOCIMETRY'))
    table(OUT/'transient/experimental_reference.parquet',experiment);table(OUT/'transient/experimental_variable_registry.csv',variables);table(OUT/'transient/hydro_experiment_comparison.csv',[dict(model='12x4m prototype street, building hole',experiment='MURI 1.56x.96m block and .15m streets',status='NOT_COMPARABLE_FOR_POINTWISE_ERROR',reason='different full geometry/boundaries; surface vs depth averaged; measured hydrographs retained as independent contextual reference, not fitted validation')])
    lake=np.load(OUT/'transient/LAKE_dx0.4_dt0.2_dry1mm_boundaryfix.npz');official=OUT/'logs/anuga_official_validation_final.log';passed=official.exists() and '\nOK\n' in official.read_text(encoding='utf8',errors='replace')
    dump(OUT/'reports/transient_hydro_validation_report.json',dict(status='PASS_LIMITED',official_dam_break_passed=passed,official_assertions='unchanged upstream stage and momentum tolerances; reported velocity errors also retained, not separately asserted by upstream',lake_maximum_speed_m_s=float(np.max(np.linalg.norm(lake['values'][:,:,2:4],axis=-1))),scenarios=registry,convergence=tests,experimental_pointwise_validation='NOT_ESTABLISHED',real_raw_experiment_video='NOT_PRESENT_IN_REPOSITORY_FILE_LIST',surface_depth_relation='generative assumption only',failed_boundary_runs_preserved=True))
if __name__=='__main__':run()
