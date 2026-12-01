"""Old/new Liège methods compared on exactly the v0.2 native grid and55s support."""
from .common import *
from .audit import error
from scipy.interpolate import LinearNDInterpolator
def run():
    new=np.load(OUT/'references/liege_v03_mean_comparison.npz');old=np.load(OLD/'references/liege/openpiv_mean_comparison.npz');grid=old['world_xy'];p=LinearNDInterpolator(new['world_xy'],new['prediction'])(grid);reference=old['reference'];preds={'v02_openpiv':old['prediction'],'v03_source_ncc':p,'v02_farneback':np.load(OLD/'references/liege/farneback_mean_comparison.npz')['prediction']};common=np.isfinite(reference).all(-1)&np.logical_and.reduce([np.isfinite(v).all(-1) for v in preds.values()]);rows=[]
    for method,value in preds.items():
        for scope,mask in [('own_valid_on_fixed_v02_grid',np.isfinite(value).all(-1)),('common_all_methods',common)]:rows.append(dict(method=method,support=scope,**error(value,reference,mask),grid_nodes=int(np.prod(grid.shape[:-1])),actual_support_s=54.96,reference_type='B_SAME_AUTHOR_VISUAL_MEAN',geometry_certified=False,measurement_kernel_equivalence=False,spatial_support_limit='same output locations/time/reference, but IA20 vs legacyIA40 and source averaging kernels differ'))
        np.savez_compressed(OUT/'references'/('liege_fair_'+method+'.npz'),prediction=value,reference=reference,common_mask=common,world_xy=grid)
    table(OUT/'validation/liege_same_support_metrics.csv',rows);print('LIEGE_FAIR_COMPARISON',rows,flush=True)
if __name__=='__main__':run()
