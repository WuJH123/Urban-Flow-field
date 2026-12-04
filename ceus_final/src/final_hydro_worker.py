"""ANUGA-only worker; city mesh and elevation inputs are public, explicit files."""
from pathlib import Path
import os,json,time,sys
JOB=json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
os.environ['OMP_NUM_THREADS']='1'
import numpy as np
import anuga
from scipy.interpolate import RegularGridInterpolator
ROOT=Path(__file__).resolve().parents[2];OUT=Path(os.environ.get('HYDROFLOW_CITY_OUTPUT',str(ROOT/'city_production_v11/rive_de_gier'))).resolve()
os.chdir(OUT/'transient')
geo=json.loads((OUT/'transient/domain_geometry.json').read_text(encoding='utf8'));
if JOB.get('geometry')=='barrier':
 geo=json.loads((OUT/'transient/modified_geometry.json').read_text(encoding='utf8'))
model=json.loads((OUT/'spatial/model_domain.json').read_text(encoding='utf8'))
with np.load(OUT/'spatial/terrain_samples.npz') as f:terrain={k:f[k] for k in f.files}
interp=RegularGridInterpolator((terrain['ys'],terrain['xs']),terrain['elevation_m'],bounds_error=True)
rotation=np.array(model['local_to_epsg2154_rotation']);origin=np.array(model['local_to_epsg2154_origin_m'])
def bed(x,y):
    xy=np.c_[np.asarray(x).ravel(),np.asarray(y).ravel()]@rotation.T+origin
    return interp(xy[:,::-1]).reshape(np.asarray(x).shape)

def run(scenario,dx=3.,output_dt=1.,cfl=.9):
    path=OUT/'transient'/f'{scenario}_dx{dx:g}_dt{output_dt:g}_cfl{cfl:g}.npz'
    if path.exists():print('CITY_HYDRO_CACHED',path.name,flush=True);return
    start=time.perf_counter();boundary=np.array(geo['boundary']);tags={'left':[],'right':[],'wall':[]}
    for i,(a,b) in enumerate(zip(boundary,np.roll(boundary,-1,axis=0))):
        mid=(a+b)/2;label='left' if abs(mid[0])<1e-6 and 25<=mid[1]<=35 else 'right' if abs(mid[0]-80)<1e-6 and 25<=mid[1]<=35 else 'wall';tags[label].append(i)
    d=anuga.create_domain_from_regions(boundary.tolist(),boundary_tags=tags,interior_holes=geo['holes'],maximum_triangle_area=dx*dx/2,mesh_filename=f'city_dx{dx:g}.msh',use_cache=False,verbose=False);d.set_store(False);d.set_flow_algorithm('DE1');d.set_CFL(cfl);d.set_minimum_allowed_height(.001);d.set_quantity('elevation',bed);d.set_quantity('friction',JOB['n']);d.set_quantity('stage',lambda x,y:bed(x,y)+.02);d.set_boundary({tag:anuga.Reflective_boundary(d) for tag in set(d.boundary.values())})
    z=d.quantities['elevation'].centroid_values.copy();points=d.get_nodes();triangles=d.triangles.copy();xy=points[triangles].mean(1);area=d.areas.copy();left_cells=np.array([cell for (cell,e),tag in d.boundary.items() if tag=='left']);right_cells=np.array([cell for (cell,e),tag in d.boundary.items() if tag=='right'])
    if not len(left_cells) or not len(right_cells):raise ValueError('No actual left/right fluid opening; geographic scenario boundary must be reviewed')
    zl=float(np.median(z[left_cells]));zr=float(np.median(z[right_cells]));background=scenario.endswith('BG');base=scenario.replace('_BG','')
    if base in ['C_H01','C_H01_CENTROID']:
        lake=float(np.quantile(z,.25)+.2)
        if base=='C_H01_CENTROID':d.set_quantity('stage',np.maximum(z,lake),location='centroids')
        else:d.set_quantity('stage',lambda x,y:np.maximum(bed(x,y),lake))
    else:
        def pulse(t):
            t=max(0,t-JOB['lag']);h=JOB['history']
            if h=='H06':return .035+.26*max(0,1-abs(t-55)/40)+.16*max(0,1-abs(t-125)/28)
            if h=='H07':return .035+.34*max(0,1-abs(t-95)/20)
            if h=='H08':return .03+(.22*min(1,max(0,(t-25)/25)) if t<100 else .22*np.exp(-(t-100)/22))
            if h=='H09':return .03+.16*max(0,1-abs(t-45)/22)+.29*max(0,1-abs(t-125)/38)
            if h=='H10':return .03+.25*min(1,max(0,(t-15)/35))*np.exp(-max(0,t-70)/60)
            if h=='H11':return .03+.19*max(0,1-abs(t-65)/35)+.23*max(0,1-abs(t-135)/25)
            if h=='J01':return .03+.26*max(0,1-abs(t-65)/45)
            if h=='J02':return .03+.18*max(0,1-abs(t-45)/25)+.28*max(0,1-abs(t-125)/30)
            raise ValueError(h)
        # Fixed synthetic stage/momentum boundary hypotheses, not measured street inflow.
        left=anuga.Transmissive_momentum_set_stage_boundary(d,lambda t:zl+JOB['amplitude']*pulse(t))
        right=anuga.Transmissive_momentum_set_stage_boundary(d,lambda t:zr+.02+(.08*max(0,1-abs(t-115)/40) if base=='C_H05' else 0))
        d.set_boundary({'left':left,'right':right,'wall':anuga.Reflective_boundary(d)})
    initial=d.get_water_volume();rows=[];values=[]
    for t in d.evolve(yieldstep=output_dt,finaltime=20 if base.startswith('C_H01') else 180):
        q=d.quantities;eta=q['stage'].centroid_values.copy();h=np.maximum(eta-z,0);hu=q['xmomentum'].centroid_values.copy();hv=q['ymomentum'].centroid_values.copy();u=np.divide(hu,h,out=np.zeros_like(h),where=h>.001);v=np.divide(hv,h,out=np.zeros_like(h),where=h>.001);flux=d.get_boundary_flux_integral();vol=d.get_water_volume();rows.append([t,vol,flux,vol-initial-flux,np.min(eta-z),np.max(np.hypot(u,v)),d.timestep]);values.append(np.stack([h,eta,u,v,hu,hv],-1))
    np.savez_compressed(path,values=np.array(values,dtype='f4'),times=np.array(rows)[:,0],mass_balance=np.array(rows),xy=xy,area=area,bed=z,points=points,triangles=triangles,runtime_s=time.perf_counter()-start,solver='ANUGA4.2.0_DE1',initial_volume_m3=initial,model_rotation=rotation,model_origin=origin,dx_m=dx,output_dt_s=output_dt,CFL=cfl)
    print('CITY_HYDRO_DONE',path.name,'cells',len(xy),'seconds',time.perf_counter()-start,'mass',np.max(abs(np.array(rows)[:,3])),flush=True)


if __name__=="__main__":run(JOB["id"],JOB["dx"])
