import os,sys,json
from pathlib import Path
os.environ['OMP_NUM_THREADS']='1'
import numpy as np,anuga
from scipy.spatial import cKDTree
cfg=json.loads(Path(sys.argv[1]).read_text(encoding='utf8'));out=Path(sys.argv[2]);os.chdir(out)
sensitivity=len(sys.argv)>3
if sensitivity:cfg['cases']=cfg['cases'][:1];cfg['dx_m']=float(sys.argv[3]);cfg['CFL']=float(sys.argv[5])
yield_dt=float(sys.argv[4]) if sensitivity else 1.
suffix=f'_dx{cfg["dx_m"]:g}_dt{yield_dt:g}_cfl{cfg["CFL"]:g}' if sensitivity else ''
for case in cfg['cases']:
    p=out/(case['case']+suffix+'.npz')
    if p.exists():continue
    b=np.asarray(case['boundary']);tags={'wall':[],'out':[]}
    for i,(a,c) in enumerate(zip(b,np.roll(b,-1,axis=0))):
        mid=(a+c)/2;tag='out' if abs(mid[0]-5.4)<1e-6 or abs(mid[1]-3.2)<1e-6 else 'wall';tags[tag].append(i)
    d=anuga.create_domain_from_regions(b.tolist(),boundary_tags=tags,interior_holes=case['holes'],maximum_triangle_area=cfg['dx_m']**2/2,mesh_filename=case['case']+suffix+'.msh',verbose=False);d.set_store(False);d.set_flow_algorithm('DE1');d.set_CFL(cfg['CFL']);d.set_minimum_allowed_height(.0001);d.set_quantity('elevation',lambda x,y:-cfg['bed_slope_x']*x);d.set_quantity('stage',lambda x,y:-cfg['bed_slope_x']*x+cfg['initial_depth_m']);d.set_quantity('friction',cfg['roughness_n']);d.set_boundary({tag:anuga.Transmissive_boundary(d) if tag=='out' else anuga.Reflective_boundary(d) for tag in set(d.boundary.values())});start=case['t_start_s'];tq=np.asarray(case['inflow_times_s']);q=np.asarray(case['inflow_m3_s']);anuga.Inlet_operator(d,anuga.Region(d,polygon=[[0,0],[.1,0],[.1,.15],[0,.15]]),Q=lambda t:float(np.interp(t+start,tq,q)))
    xy=d.get_centroid_coordinates();dist,ids=cKDTree(xy).query(cfg['gauge_xy']);ids=np.asarray(ids);sections=[[[5.37,0],[5.37,.15]],[[5.37,1.11],[5.37,1.26]],[[4.65,3.17],[4.8,3.17]],[[2.94,3.17],[3.09,3.17]]];times=[];depth=[];flows=[];vol=[];flux=[];velocity=[];z=d.quantities['elevation'].centroid_values.copy();v0=d.get_water_volume()
    for t in d.evolve(yieldstep=yield_dt,finaltime=case['t_end_s']-start):
        hu=d.quantities['xmomentum'].centroid_values;hv=d.quantities['ymomentum'].centroid_values;hh=np.maximum(d.quantities['stage'].centroid_values-z,.0001);velocity.append(np.c_[hu[ids]/hh[ids],hv[ids]/hh[ids]]);times.append(t+start);h=d.quantities['stage'].centroid_values-z;vals=h[ids].copy();vals[dist>.1]=np.nan;depth.append(vals);flows.append([abs(d.get_flow_through_cross_section(s,verbose=False)) for s in sections]);vol.append(d.get_water_volume());flux.append(d.get_boundary_flux_integral())
    ts=np.array(times);cuts=np.unique(np.r_[ts,tq[(tq>=ts[0])&(tq<=ts[-1])]]);qin=np.interp(cuts,tq,q);cumulative=np.r_[0,np.cumsum(np.diff(cuts)*(qin[:-1]+qin[1:])/2)];inflow=np.interp(ts,cuts,cumulative);mass=np.array(vol)-v0-np.array(flux)-inflow
    np.savez_compressed(p,times=ts,depth=depth,depth_average_velocity=velocity,Qout=flows,volume=vol,boundary_flux_integral=flux,inflow_integral=inflow,mass_residual=mass,xy=xy,gauge_distance_m=dist,source_case=case['case']);print('BFH_DONE',case['case'],len(xy),ts[-1],np.max(abs(mass)),flush=True)
