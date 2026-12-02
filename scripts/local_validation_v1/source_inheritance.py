"""Author-calibrated field branch, distinct from new DLT/NCC diagnostics.

Raw pixel displacement is reordered using the source grid's row/column mapping.
No velocity reference is used to estimate the scale or the time interval.
"""
from .common import *
import zipfile,io,re
import xarray as xr

def process(archive):
        project=archive.name.split('.lspiv')[0];folder=OUT/'field'/project
        with zipfile.ZipFile(archive) as source:
            def read(name):return np.loadtxt(io.StringIO(source.read(name).decode('utf8').replace('\r','')))
            p=source.read('outputs.dir/PIV_param.dat').decode().replace('\r','').splitlines();dt=float(p[p.index('Time interval / Under sampling period')+1].split()[0]);g=source.read('outputs.dir/img_ref.dat').decode().replace('\r','').splitlines();gsd=float(g[g.index('resolution')+1]);files=sorted(n for n in source.namelist() if n.startswith('vel_filter/filter_piv') and n.endswith('.dat'));vel=[];raw=[];correlation=[];provenance=[];xy=None
            for name in files:
                f=read(name);number=int(re.search(r'piv(\d+)',name).group(1));rname=f'vel_raw/piv{number:04}.dat';r=read(rname)
                if xy is None:xy=f[:,:2]
                if len(f)!=len(xy) or not np.allclose(f[:,:2],xy):raise ValueError('Source coordinate grid changes; explicit remapping required')
                valid=np.linalg.norm(f[:,2:4],axis=-1)>0
                # row i / column j → world X from j, Y from i, as source grid proves.
                expected=r[:,[3,2]]*gsd/dt
                if valid.any() and not np.allclose(expected[valid],f[valid,2:4],rtol=1e-7,atol=1e-7):raise ValueError('Source displacement/physical velocity semantics differ: '+project+' '+name+' max_delta='+str(np.max(abs(expected[valid]-f[valid,2:4]))))
                v=f[:,2:4].copy();v[~valid]=np.nan;vel.append(v);raw.append(r[:,[3,2]]);correlation.append(f[:,4]);provenance.append(dict(member=name,raw_member=rname,source_file_sha256=__import__('hashlib').sha256(source.read(name)).hexdigest(),raw_file_sha256=__import__('hashlib').sha256(source.read(rname)).hexdigest()))
            velocity=np.array(vel);raw=np.array(raw);valid=np.isfinite(velocity).all(-1);starts=np.arange(len(files))*dt;ends=starts+dt
            ds=xr.Dataset(dict(velocity=(('time','node','component'),velocity),displacement=(('time','node','component'),raw),motion_valid=(('time','node'),valid),correlation=(('time','node'),correlation),world_xy=(('node','component'),xy),t_start=('time',starts),t_end=('time',ends)),attrs=dict(source_doi='10.57745/EITAMZ',source_version='1.0',license='Etalab-2.0',source_class='REAL_FIELD',method='AUTHOR_FILTERED_VECTOR_INHERITANCE_NOT_NEW_MEASUREMENT',certification_level='V1',scale_m_px=gsd,time_basis='source project sequence and declared PIV interval; raw video absolute crop unknown',zero_semantics='source both-components-zero treated as ambiguous rejected/missing; not measured zero',geometry='author-calibrated world coordinate inheritance, independent metric uncertainty UNKNOWN',reference_type='PUBLISHED_IMAGE_VELOCIMETRY'))
            ds.to_zarr(OUT/'field/source_inherited_velocity.zarr',group=project,mode='a',zarr_format=2)
            from .temporal import aggregate
            aggregate(ds,OUT/'field/source_inherited_time_windows.zarr',project,[.5,1,2,5])
            table(folder/'inherited_source_member_hashes.csv',provenance)
            np.savez_compressed(folder/'inherited_source_vector_audit.npz',velocity=velocity,raw_displacement_xy_px=raw,world_xy=xy,valid=valid,scale_m_px=gsd,dt_s=dt,t_start=starts,t_end=ends)
            row=dict(project=project,source_pairs=len(files),nodes=len(xy),time_support_s=float(ends[-1]),coverage=float(valid.mean()),median_speed_m_s=float(np.median(np.linalg.norm(velocity[valid],axis=-1))) if valid.any() else None,maximum_unit_conversion_error_m_s=float(np.max(abs(velocity[valid]-(raw*gsd/dt)[valid]))) if valid.any() else None,certification_level='V1',scope='author-calibrated conditional field observations; source filtering inherited; not new independent accuracy evidence')
            return row

def run():
    rows=[];failed=[]
    for archive in sorted((OUT/'sources/field').glob('*.lspiv.zip')):
        try:rows.append(process(archive))
        except (ValueError,KeyError) as e:failed.append(dict(project=archive.stem,reason=str(e),status='BLOCKED_SOURCE_SEMANTICS'))
    dump(OUT/'validation/source_inheritance_failures.json',failed)
    table(OUT/'field/source_inheritance_metrics.csv',rows);dump(OUT/'reports/source_inheritance_report.json',dict(status='PASS_LIMITED',products=rows,distinct_from_new_DLT_NCC=True,new_independent_physical_truth=False,contribution='standardized reference/QC/time-support interface; source per-pair vectors already public',no_sensor_fit_of_scale_or_timing=True))
    print('INHERITED_SOURCE_PRODUCTS',len(rows),flush=True)

if __name__=='__main__':run()
