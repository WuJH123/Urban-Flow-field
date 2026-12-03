"""Conditional frozen-depth divergence penalty; no claim of full h/Q assimilation."""
from .common import *
from .fusion import map_geometry,graph_precision,observation_operator,state
from scipy import sparse
from scipy.sparse.linalg import cg,LinearOperator

def divergence(xy,depth,edges):
    nt,nx=depth.shape;neighbors={i:[] for i in range(nx)}
    for a,b in edges:neighbors[a].append(b);neighbors[b].append(a)
    rr=[];cc=[];vv=[]
    for i,js in neighbors.items():
        if len(js)<2:continue
        x=xy[js]-xy[i]
        if np.linalg.matrix_rank(x)<2:continue
        G=np.linalg.pinv(x)
        for t in range(nt):
            row=t*nx+i
            for c in range(2):
                offset=c*nt*nx+t*nx
                for k,j in enumerate(js):rr.append(row);cc.append(offset+j);vv.append(G[c,k]*depth[t,j])
                rr.append(row);cc.append(offset+i);vv.append(-sum(G[c])*depth[t,i])
    return sparse.csr_matrix((vv,(rr,cc)),shape=(nt*nx,2*nt*nx))

def run():
    model=json.loads((OUT/'configs/frozen_fusion_model.json').read_text(encoding='utf8'));geo=map_geometry();rows=[]
    for case in ['CEUS_H06','CEUS_H07']:
        q=pd.read_parquet(OUT/f'experiments/fusion/{case}_ALL_input.parquet');p=OUT/'experiments/hydrodynamics/city/transient';h=load(p/f'{case}_dx3_dt1_cfl0.9.npz');b=load(p/f'{case}_BG_dx3_dt1_cfl0.9.npz');xy,ts,target,bg,ids=state(h,b);H,q=observation_operator(q,xy,ts,geo);nt,nx=target.shape[:2];n=nt*nx;P,edges=graph_precision(xy,ts,geo);P=(sparse.eye(n)+.1*P)/model['background_variance'];D=divergence(xy,bg[:,:,0],edges);group,idx=np.unique(q.clip_id,return_inverse=True);ng=len(group);Z=sparse.csr_matrix((np.ones(len(q)),(np.arange(len(q)),idx)),shape=(len(q),ng));A=sparse.block_diag([sparse.hstack([H,Z]),sparse.hstack([H,Z])],format='csr');base=bg[:,:,2:4].reshape(n,2);y=q[['u_surface_m_s','v_surface_m_s']].to_numpy()-H@base-np.asarray(model['bias']);var=np.ones_like(y)
        for bn in model['bins']:var[(q.correlation>=bn['lo'])&(q.correlation<bn['hi'])]=bn['variance']
        weights=1/var.T.ravel();prior=sparse.block_diag([sparse.block_diag([P,sparse.eye(ng)/model['shared_variance'][c]]) for c in range(2)],format='csr');mapping=np.r_[np.arange(n),np.arange(n)+n+ng];extra=sparse.csr_matrix((2*(n+ng),2*(n+ng)));DD=sparse.coo_matrix(D.T@D);extra=sparse.csr_matrix((DD.data,(mapping[DD.row],mapping[DD.col])),shape=extra.shape)
        for lam in [0.,.1,1.]:
            Q=prior+A.T@sparse.diags(weights)@A+lam*extra/model['background_variance'];rhs=A.T@(weights*y.T.ravel());diag=Q.diagonal();sol,info=cg(Q,rhs,M=LinearOperator(Q.shape,matvec=lambda x:x/diag),rtol=1e-7,maxiter=1000);delta=np.c_[sol[:n],sol[n+ng:n+ng+n]];pred=(base+delta).reshape(nt,nx,2);wet=target[:,:,0]>.001;err=np.linalg.norm(pred-target[:,:,2:4],axis=-1);rows.append(dict(case=case,lambda_divergence=lam,EPE_m_s=err[wet].mean(),cg_info=info,increment_divergence_rms_m_s=np.sqrt(np.mean((D@delta.T.ravel())**2)),scope='frozen background depth, divergence of increment only; not complete continuity conservation',selection='report all fixed sensitivity values; no test-optimal choice'));np.savez_compressed(OUT/f'experiments/fusion/{case}_div{lam:g}.npz',prediction=pred)
    table(OUT/'tables/conditional_physics_ablation.csv',rows)
if __name__=='__main__':run()
