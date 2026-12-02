"""ANUGA 4.2.0 solver worker; never a newly invented shallow-water solver."""
import os,sys,json,time
from pathlib import Path
os.environ['OMP_NUM_THREADS']='1'
import numpy as np
import anuga
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'local_validation_v1/transient';OUT.mkdir(parents=True,exist_ok=True)
def make(dx,scenario):
    L,W=12.,4.;points,tris,_=anuga.rectangular_cross(round(L/dx),round(W/dx),L,W)
    c=points[tris].mean(1);keep=~((c[:,0]>5)&(c[:,0]<7)&(c[:,1]>1.5)&(c[:,1]<2.5));tris=tris[keep];used=np.unique(tris);mapping=np.full(len(points),-1,int);mapping[used]=np.arange(len(used));points=points[used];tris=mapping[tris]
    edges={}
    for i,tri in enumerate(tris):
        for edge,(a,b) in enumerate([(1,2),(2,0),(0,1)]):edges.setdefault(tuple(sorted([tri[a],tri[b]])),[]).append((i,edge))
    boundary={}
    for (a,b),items in edges.items():
        if len(items)==1:
            xx=points[[a,b],0];yy=points[[a,b],1].mean();boundary[items[0]]='left' if np.allclose(xx,0) and 1<=yy<=3 else 'right' if np.allclose(xx,L) and 1<=yy<=3 else 'wall'
    d=anuga.Domain(points,tris,boundary);d.set_name(scenario+'_'+str(dx));d.set_datadir(str(OUT));d.set_store(False);d.set_flow_algorithm('DE1');d.set_minimum_allowed_height(.001)
    def bed(x,y):return -.005*x+.1*((y<.5)|(y>3.5))
    d.set_quantity('elevation',bed);d.set_quantity('friction',.03 if scenario=='S02_BACKGROUND' else .02)
    d.set_quantity('stage',lambda x,y:np.maximum(bed(x,y),-.005*x+.03))
    if scenario=='LAKE':
        d.set_quantity('stage',.25);b=anuga.Reflective_boundary(d);d.set_boundary({'left':b,'right':b,'wall':b})
    else:
        def pulse(t):return .015 if scenario=='S01' else .015+(.065 if scenario=='S02_BACKGROUND' else .085)*max(0,1-abs(t-8)/6)
        left=anuga.Time_boundary(d,lambda t:[.08+.35*(pulse(t)-.015),pulse(t)/2.0,0.])
        right=anuga.Transmissive_momentum_set_stage_boundary(d,lambda t:-.005*L+.03+(.12*max(0,1-abs(t-12)/5) if scenario=='S03' else 0))
        d.set_boundary({'left':left,'right':right,'wall':anuga.Reflective_boundary(d)})
    return d,points,tris
def run(scenario,dx=.4,dt=.2):
    name=f'{scenario}_dx{dx:g}_dt{dt:g}_dry1mm_boundaryfix';path=OUT/(name+'.npz')
    if path.exists():print('HYDRO_CACHED',name,flush=True);return
    start=time.perf_counter();d,p,tr=make(dx,scenario);xy=p[tr].mean(1);area=d.areas.copy();bed=d.quantities['elevation'].centroid_values.copy();rows=[];fields=[];initial=d.get_water_volume()
    for t in d.evolve(yieldstep=dt,finaltime=3 if scenario=='LAKE' else 20):
        q=d.quantities;eta=q['stage'].centroid_values.copy();h=np.maximum(eta-bed,0);hu=q['xmomentum'].centroid_values.copy();hv=q['ymomentum'].centroid_values.copy();u=np.divide(hu,h,out=np.zeros_like(h),where=h>1e-5);v=np.divide(hv,h,out=np.zeros_like(h),where=h>1e-5);flux=d.get_boundary_flux_integral();volume=d.get_water_volume();fields.append(np.stack([h,eta,u,v,hu,hv],-1));rows.append([t,volume,flux,volume-initial-flux,float(np.min(eta-bed)),float(np.max(np.hypot(u,v))),float(d.timestep)])
    np.savez_compressed(path,values=np.array(fields,dtype='f4'),variables=np.array(['h','eta','u_bar','v_bar','hu','hv']),times=np.array(rows)[:,0],xy=xy,area=area,bed=bed,points=p,triangles=tr,mass_balance=np.array(rows),initial_volume_m3=initial,dx_m=dx,output_dt_s=dt,solver='ANUGA4.2.0_DE1',wall_hole=np.array([5,7,1.5,2.5]),runtime_s=time.perf_counter()-start)
    print('HYDRO_DONE',name,'cells',len(tr),'mass_error',np.max(abs(np.array(rows)[:,3])),'seconds',time.perf_counter()-start,flush=True)
if __name__=='__main__':
    for s in ['LAKE','S01','S02','S03']:run(s)
    run('S02',.2);run('S02',.4,.1)
    run('S02_BACKGROUND')
