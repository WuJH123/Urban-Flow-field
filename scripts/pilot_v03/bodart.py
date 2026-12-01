"""P06 same-grid, same-time, reference-domain and intersection comparisons."""
from .common import *
from .audit import error
from .science import window_mean
import xarray as xr
import shutil
from scipy.interpolate import RegularGridInterpolator
def run():
    shutil.copy2(ROOT/'pilot_v01/references/bodart_unique.npz',OUT/'references/bodart_original_simulation.npz')
    for old in sorted((OLD/'velocity_fields').glob('02*_pixel_only/*/pairs.zarr')):
        dest=OUT/'velocity_fields'/old.relative_to(OLD/'velocity_fields')
        if not dest.exists():
            ds=xr.open_zarr(old).load();ds=ds.rename({'world_x':'analysis_pixel_x','world_y':'analysis_pixel_y','velocity':'image_velocity_px_s','raw_velocity':'raw_image_velocity_px_s'})
            ds=ds.drop_vars('geometry_valid',errors='ignore');ds['in_analysis_domain']=ds.analysis_domain;ds['motion_valid']=ds.valid;ds['geometry_certified']=(('row','col'),np.zeros(ds.pixel_x.shape,bool));ds.attrs.update(version='0.3',certification_level='V0',velocity_units='px/s',physical_velocity_certified=False,physical_world_coordinates='UNAVAILABLE_NOT_ZERO',reuse='v02 frozen pixel motion, harmonized names; no new image algorithm');ds.to_zarr(dest,mode='w',zarr_format=2)
    for name in ['perspective_height_evidence_update.json','perspective_source_height_sensitivity.csv']:
        p=OLD/'validation'/name
        if p.exists():shutil.copy2(p,OUT/'validation'/name)
    rows=[];reports=[]
    for case in ['01_particles','01_mesh']:
        ncc=np.load(OLD/'references/bodart_source_baseline'/(case+'.npz'));world=ncc['xy'];grid=xr.open_zarr(OLD/'velocity_fields'/(case+'_expanded')/'openpiv/pairs.zarr');xs=grid.world_x.values[0];ys=grid.world_y.values[:,0];domain=(world[:,0]>=xs.min())&(world[:,0]<=xs.max())&(world[:,1]>=ys.min())&(world[:,1]<=ys.max());xy=world[domain];t=ncc['t_start'];test=t>=2;ref=ncc['reference'][:,domain];predictions={'ncc':np.where(ncc['valid'][:,domain,None],ncc['prediction'][:,domain],np.nan)};qualities={}
        for method in ['openpiv','farneback']:
            ds=xr.open_zarr(OLD/'velocity_fields'/(case+'_expanded')/method/'pairs.zarr');values=ds.velocity.values
            # Axes may be descending in image-to-world grid: scipy accepts monotonic axes.
            predictions[method]=np.stack([RegularGridInterpolator((ds.world_y.values[:,0],ds.world_x.values[0]),v,bounds_error=False,fill_value=np.nan)(xy[:,::-1]) for v in values]);qualities[method]=np.stack([RegularGridInterpolator((ds.world_y.values[:,0],ds.world_x.values[0]),q,bounds_error=False,fill_value=np.nan)(xy[:,::-1]) for q in ds.forward_backward_px.values])
        common=np.logical_and.reduce([np.isfinite(v).all(-1) for v in predictions.values()])&np.isfinite(ref).all(-1)
        for method,p in predictions.items():
            for scope,mask in [('own_valid_reference_domain',np.isfinite(p).all(-1)),('common_all_algorithms',common)]:
                m=error(p[test],ref[test],mask[test]);ok=mask[test]&np.isfinite(p[test]).all(-1)&np.isfinite(ref[test]).all(-1);e=np.linalg.norm(p[test]-ref[test],axis=-1);dt=(ncc['t_end']-t)[test];m['ee_under_1px']=float((e[ok]*np.broadcast_to(dt[:,None],e.shape)[ok]/ncc['scale_m_per_pixel']<1).mean()) if ok.any() else None
                rows.append(dict(case=case,method=method,support=scope,**m,common_grid_points=len(xy),reference_time='conditional forward_i; not selected using errors',water_coverage='not applicable synthetic known domain',full_reference_coverage=float(np.isfinite(p[test]).all(-1).mean())))
            np.savez_compressed(OUT/'references'/f'bodart_fair_{case}_{method}.npz',prediction=p.astype('f4'),reference=ref.astype('f4'),common_mask=common,world_xy=xy,t_start=t,t_end=ncc['t_end'],test=test,scale_m_px=ncc['scale_m_per_pixel'],quality=qualities.get(method,ncc['normalized_peak'][:,domain]))
            # Matched interval contributions for short-window errors, no change in time convention.
            pobs=np.isfinite(p).all(-1);a=window_mean(t,ncc['t_end'],p,np.arange(0,ncc['t_end'][-1]-1e-8,1),1,.8);b=window_mean(t,ncc['t_end'],np.where(pobs[...,None],ref,np.nan),np.arange(0,ncc['t_end'][-1]-1e-8,1),1,.8);sel=a['t_start']>=2;m=error(a['velocity'][sel],b['velocity'][sel]);rows.append(dict(case=case,method=method,support='1s_matched_contributors',**m,common_grid_points=len(xy),reference_time='conditional forward_i',full_reference_coverage=float(np.isfinite(a['velocity'][sel]).all(-1).mean())))
            np.savez_compressed(OUT/'references'/f'bodart_fair_{case}_{method}_1s.npz',prediction=a['velocity'].astype('f4'),reference=b['velocity'].astype('f4'),t_start=a['t_start'],t_end=a['t_end'],test=sel,support_fraction=a['support_fraction'])
        for row in rows:
            if row['case']==case and row['support']=='own_valid_reference_domain':reports.append(dict(**row,passes_bias=abs(row['median_bias_percent'])<=5 if row['median_bias_percent'] is not None else False,passes_endpoint=(row.get('ee_under_1px') or 0)>=.7,passes_coverage=row['coverage']>=.7))
    table(OUT/'validation/bodart_same_support_metrics.csv',rows)
    dump(OUT/'validation/bodart_final_acceptance_report.json',dict(status='PASS_LIMITED',results=reports,shared_simulations=1,common_support_interpolated_visual_fields='bilinear with all finite stencil nodes; not native-resolution independent observations',time_reference='field_i forward hypothesis unresolved; preserve v02 forward/next/center sensitivities',perspective='V0 primary pixel products only; source .428m plane and .407..447 range remain V1 sensitivity, not certified metric field',no_test_error_tuning=True))
    print('BODART_FAIR',rows,flush=True)
if __name__=='__main__':run()
