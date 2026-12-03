from .common import *
from scipy.spatial import cKDTree,distance_matrix
from scipy.sparse.csgraph import shortest_path,connected_components
from scipy import sparse,linalg
from scipy.interpolate import RBFInterpolator
from shapely.geometry import LineString
def graph(xy,domain,k=6):
 d,ids=cKDTree(xy).query(xy,k=min(k+1,len(xy)));edges={}
 for i in range(len(xy)):
  for j,dist in zip(np.atleast_1d(ids[i])[1:],np.atleast_1d(d[i])[1:]):
   j=int(j)
   if domain.covers(LineString([xy[i],xy[j]])):edges[tuple(sorted([i,j]))]=float(dist)
 r=[];c=[];v=[]
 for (i,j),dist in edges.items():r.extend([i,j]);c.extend([j,i]);v.extend([dist,dist])
 A=sparse.csr_matrix((v,(r,c)),shape=(len(xy),len(xy)));W=A.copy();W.data=1/np.maximum(W.data,1e-6)**2;L=sparse.diags(np.array(W.sum(1)).ravel())-W;return A,L
def covariances(xy,domain,length):
 A,L=graph(xy,domain);C=linalg.inv(np.eye(len(xy))+length**2*L.toarray(),check_finite=False);norm=np.sqrt(np.diag(C));C/=norm[:,None]*norm[None];D=distance_matrix(xy,xy);U=A.copy();U.data[:]=1;Lu=sparse.diags(np.array(U.sum(1)).ravel())-U;v2=linalg.inv(np.eye(len(xy))+.1*Lu.toarray(),check_finite=False)
 return dict(euclidean=np.exp(-D/length),topology=C,v2=v2,distance=D,graph=A)
def update(bg,obs,ids,K,variance=.0004,shared=0.):
 R=np.broadcast_to(variance,len(ids));M=K[np.ix_(ids,ids)]+np.diag(R)+shared*np.ones((len(ids),len(ids)));delta=obs-bg[ids];gain=linalg.solve(M,delta,assume_a='pos',check_finite=False);return bg+K[:,ids]@gain
def predict(method,xy,bg,ref,obsids,kernels,bvar,rvar):
 ids=np.asarray(obsids);obs=ref[ids]
 if method=='background':return bg.copy()
 if method=='idw':
  d=kernels['distance'][:,ids];w=1/np.maximum(d,.005)**2;return w@obs/w.sum(1,keepdims=True)
 if method=='rbf':return RBFInterpolator(xy[ids],obs,kernel='linear',smoothing=.0001,neighbors=min(20,len(ids)),degree=0)(xy)
 if method=='gp':
  mean=obs.mean(0);K=kernels['euclidean']*bvar;return mean+K[:,ids]@linalg.solve(K[np.ix_(ids,ids)]+np.eye(len(ids))*rvar,obs-mean,assume_a='pos')
 key='v2' if method=='v2_topology' else 'topology' if method=='topology_fusion' else 'euclidean';rv=np.full(len(ids),rvar)
 if method in ['reliability_update','topology_fusion']:rv*=1+np.linalg.norm(bg[ids],axis=1)/max(np.median(np.linalg.norm(bg[ids],axis=1)),.01)
 return update(bg,obs,ids,kernels[key]*bvar,rv,shared=.1*rvar if method=='v2_topology' else 0.)
