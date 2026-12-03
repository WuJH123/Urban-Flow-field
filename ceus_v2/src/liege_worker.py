"""Independent ANUGA worker; SI model-scale h/Q, no visual velocity tuning."""
import sys,os,json
from pathlib import Path
os.environ['OMP_NUM_THREADS']='1'
import anuga,numpy as np
from scipy.spatial import cKDTree
cfg=json.loads(Path(sys.argv[1]).read_text(encoding='utf8'));out=Path(sys.argv[2]);os.chdir(out)

def run(model,n,dx=.08,dt=1.,cfl=.8):
    name=model['layout'];suffix=f'_dt{dt:g}_cfl{cfl:g}' if dt!=1 or cfl!=.8 else '';p=out/f'{name}_n{n:g}_dx{dx:g}{suffix}.npz'
    if p.exists():return
    boundary=np.asarray(model['boundary']);tags={'wall':[],'o1':[],'o2':[],'o3':[]}
    for i,(a,b) in enumerate(zip(boundary,np.roll(boundary,-1,axis=0))):
        mid=(a+b)/2;tag='o1' if abs(mid[1]-2.6)<1e-6 and mid[0]<1 else 'o2' if abs(mid[1]-2.6)<1e-6 else 'o3' if abs(mid[0]-3.36)<1e-6 else 'wall';tags[tag].append(i)
    tags={k:v for k,v in tags.items() if v};d=anuga.create_domain_from_regions(boundary.tolist(),boundary_tags=tags,interior_holes=model['holes'],maximum_triangle_area=dx*dx/2,mesh_filename=f'mesh_{name}_{dx:g}.msh',verbose=False);d.set_store(False);d.set_flow_algorithm('DE1');d.set_CFL(cfl);d.set_quantity('elevation',0.);d.set_quantity('friction',n);d.set_quantity('stage',.1);q=model['inputs'];d.set_boundary({tag:anuga.Transmissive_momentum_set_stage_boundary(d,lambda t,tag=tag:q['h'+tag[1:]]) if tag.startswith('o') else anuga.Reflective_boundary(d) for tag in set(d.boundary.values())})
    for key,poly in [('QA',[[.6,0],[.8,0],[.8,.1],[.6,.1]]),('QB',[[0,.6],[.1,.6],[.1,.8],[0,.8]]),('QC',[[0,1.28],[.1,1.28],[.1,1.48],[0,1.48]])]:anuga.Inlet_operator(d,anuga.Region(d,polygon=poly),Q=q[key]/3600.)
    xy=d.get_centroid_coordinates();tree=cKDTree(xy);_,gi=tree.query([[.7,.02],[.02,.7],[.02,1.38]]);sections=[[[.6,2.57],[.8,2.57]],[[2.08,2.57],[2.28,2.57]],[[3.33,.6],[3.33,.8]]];times=[];hs=[];flows=[];mass=[];vals=[];v0=d.get_water_volume()
    for t in d.evolve(yieldstep=dt,finaltime=cfg['finaltime_s']):
        eta=d.quantities['stage'].centroid_values.copy();hu=d.quantities['xmomentum'].centroid_values.copy();hv=d.quantities['ymomentum'].centroid_values.copy();times.append(t);hs.append(eta[gi]);flows.append([abs(d.get_flow_through_cross_section(s,verbose=False)) for s in sections]);mass.append(d.get_water_volume()-v0-d.get_boundary_flux_integral()-t*sum(q[k] for k in ['QA','QB','QC'])/3600.);vals.append(np.stack([eta,hu,hv],-1))
    np.savez_compressed(p,layout=name,roughness=n,dx_m=dx,times=times,gauge_depth=hs,outlet_Q=flows,mass_residual=mass,xy=xy,values=vals,reference_type='independent instrument depths and discharges, no visual calibration');print('LIEGE_DONE',name,n,len(xy),flush=True)

if len(sys.argv)>3:
    model=next(x for x in cfg['models'] if x['layout']=='CO');run(model,.008,float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]))
else:
    for model in cfg['models']:
        for n in cfg['roughness_candidates']:run(model,n)
