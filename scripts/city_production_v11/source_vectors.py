"""Coordinate-keyed, per-vector provenance; one anomaly never rejects a project."""
from .common import *
import zipfile,io,re,xml.etree.ElementTree as ET
import xarray as xr

def parse(z,name,skip=0):return np.loadtxt(io.StringIO(z.read(name).decode('utf8').replace('\r','')),skiprows=skip,ndmin=2)
def key(xy):return tuple(np.rint(np.asarray(xy)*1e8).astype('i8'))
def unique_map(xy):
    d={};duplicates=set()
    for i,p in enumerate(xy):
        k=key(p)
        if k in d:duplicates.add(k)
        d[k]=i
    return d,duplicates

def run():
    init();lineage=[];differences=[];projects=[];members=[];manual=[]
    for archive in sorted((OLD/'sources/field').glob('*.lspiv.zip')):
        project=archive.name.split('.lspiv')[0];archive_hash=sha(archive)
        with zipfile.ZipFile(archive) as z:
            p=[x.strip() for x in z.read('outputs.dir/PIV_param.dat').decode().replace('\r','').splitlines() if x.strip()];dt=float(p[p.index('Time interval / Under sampling period')+1].split()[0]);img=[s.strip() for s in z.read('outputs.dir/img_ref.dat').decode().replace('\r','').splitlines() if s.strip()];xmin,ymin=map(float,img[1].split());gsd=float(img[img.index('resolution')+1]);xml=ET.fromstring(z.read('project.xml'));version=xml.findtext('software.version');glob=ET.fromstring(z.read('outputs.dir/global.xml'));image_names=[e.text for e in glob.findall('srcImages/image')];raw_names=sorted(n for n in z.namelist() if n.startswith('vel_raw/piv') and n.endswith('.dat'));bundle=[];allxy={}
            for name in raw_names:
                number=int(re.search(r'piv(\d+)',name).group(1));filtered=f'vel_filter/filter_piv{number:04}.dat';real=f'vel_real/real_piv{number:04}.dat';raw=parse(z,name);f=parse(z,filtered);rxy=np.c_[xmin+raw[:,1]*gsd,ymin+raw[:,0]*gsd]
                for q in np.r_[rxy,f[:,:2]]:allxy[key(q)]=q
                hashes={n:hashlib.sha256(z.read(n)).hexdigest() for n in [name,filtered]+([real] if real in z.namelist() else [])};members.extend(dict(project_id=project,archive_sha256=archive_hash,member=n,member_sha256=h) for n,h in hashes.items());bundle.append((number,name,filtered,raw,rxy,f,parse(z,real) if real in z.namelist() else None,hashes))
            xy=np.asarray([allxy[k] for k in sorted(allxy)]);lookup={key(q):i for i,q in enumerate(xy)};T,N=len(bundle),len(xy);disp=np.full((T,N,2),np.nan);metric=np.full_like(disp,np.nan);filtered_v=np.full_like(disp,np.nan);verified=np.full_like(disp,np.nan);state=np.zeros((T,N),np.uint8);pairids=[];pair_rows=[]
            for t,(number,name,fname,raw,rxy,f,real,hashes) in enumerate(bundle):
                rm,rd=unique_map(rxy);fm,fd=unique_map(f[:,:2]);realmap,realdup=unique_map(real[:,:2]) if real is not None else ({},set());dif=[];changed=[];status_counts={}
                pairid=f'{project}:piv{number:04}';pairids.append(pairid)
                for n,q in enumerate(xy):
                    k=key(q);ri=rm.get(k);fi=fm.get(k);status='GRID_MISMATCH';error=None;reason='no unique coordinate match';original=[None,None];published=[None,None];stage_match=None
                    if ri is not None:disp[t,n]=raw[ri,[3,2]];metric[t,n]=disp[t,n]*gsd/dt;original=metric[t,n].tolist()
                    if fi is not None:filtered_v[t,n]=f[fi,2:4];published=filtered_v[t,n].tolist()
                    if ri is not None and fi is not None and k not in rd|fd:
                        if np.linalg.norm(f[fi,2:4])==0:status='ZERO_AMBIGUOUS';reason='published both-components-zero; rejection versus physical rest not identifiable'
                        else:
                            error=float(np.max(abs(metric[t,n]-f[fi,2:4])));dif.append(error)
                            if error<=1e-7:status='VERIFIED_UNCHANGED';reason='coordinate-pair identity and raw displacement*declared GSD/dt';verified[t,n]=f[fi,2:4]
                            else:
                                status='UNRESOLVED';reason='raw/physical/filtered relationship not yet documented for this vector';changed.append(n)
                                if k in realmap and k not in realdup:stage_match=bool(np.allclose(real[realmap[k],2:4],f[fi,2:4],rtol=0,atol=1e-7));reason+='; filtered equals published vel_real stage' if stage_match else '; filtered also differs from published vel_real stage'
                    codes={'GRID_MISMATCH':1,'ZERO_AMBIGUOUS':2,'VERIFIED_UNCHANGED':3,'UNRESOLVED':4,'DOCUMENTED_MODIFIED':5,'REFERENCE_ONLY':6,'TIME_MISMATCH':7};state[t,n]=codes[status];status_counts[status]=status_counts.get(status,0)+1
                    lineage.append(dict(source_id='EITAMZ_V1',source_doi='10.57745/EITAMZ',source_version='1.0',project_id=project,software_version=version,frame_pair_id=pairid,pair_index=t,node_id=n,world_x_m=q[0],world_y_m=q[1],raw_row=ri,filtered_row=fi,status=status,raw_u_m_s=original[0],raw_v_m_s=original[1],published_u_m_s=published[0],published_v_m_s=published[1],component_difference_max_m_s=error,published_physical_stage_matches=stage_match,reason=reason,declared_dt_s=dt,t_start_project_s=t*dt,t_end_project_s=(t+1)*dt,raw_member=name,filtered_member=fname,source_member_sha256=hashes[fname],raw_member_sha256=hashes[name],reference_type='PUBLISHED_SOURCE_REFERENCE',certification_level='V1' if status=='VERIFIED_UNCHANGED' else 'Q'))
                pair_rows.append(dict(project_id=project,frame_pair_id=pairid,pair_index=t,source_first_image=image_names[t] if t<len(image_names) else None,source_second_image=image_names[t+1] if t+1<len(image_names) else None,declared_dt_s=dt))
                differences.append(dict(project_id=project,frame_pair_id=pairid,coordinate_matched_nonzero=len(dif),unresolved_vectors=len(changed),maximum_difference_m_s=max(dif,default=None),median_difference_m_s=float(np.median(dif)) if dif else None,first_unresolved_node=changed[0] if changed else None,**status_counts))
            for kind,values,units in [('source_raw_displacement',disp,'px'),('source_raw_metric_velocity',metric,'m/s'),('source_filtered_velocity',filtered_v,'m/s'),('source_verified_velocity',verified,'m/s')]:
                ds=xr.Dataset(dict(values=(('time','node','component'),values),world_xy=(('node','component'),xy),vector_status=(('time','node'),state),t_start=('time',np.arange(T)*dt),t_end=('time',(np.arange(T)+1)*dt)),coords=dict(frame_pair_id=('time',pairids)),attrs=dict(project_id=project,source_doi='10.57745/EITAMZ',source_version='1.0',software_version=version,source_class='PUBLISHED_SOURCE_REFERENCE',unit=units,time_basis='declared project pair interval; actual video correspondence stored separately',coordinate_system='author local survey; not EPSG2154',scale_m_px=gsd,status_dictionary=codes,source_zero_ambiguous=True))
                ds.to_zarr(OUT/'references'/f'{kind}.zarr',group=project,mode='a',zarr_format=2)
            table(OUT/'references'/(project+'_pair_registry.csv'),pair_rows)
            # Existing author manual tracks are published visual references, not new user review.
            if 'outputs.dir/manual_tracking.dat' in z.namelist():
                tracks=parse(z,'outputs.dir/manual_tracking.dat',3);vel=parse(z,'outputs.dir/manual_vel.out') if 'outputs.dir/manual_vel.out' in z.namelist() else None
                for j,r in enumerate(tracks):
                    if len(r)>=5 and r[4]>0:manual.append(dict(project_id=project,manual_index=j,x0_m=r[0],y0_m=r[1],x1_m=r[2],y1_m=r[3],declared_dt_s=r[4],u_m_s=(r[2]-r[0])/r[4],v_m_s=(r[3]-r[1])/r[4],source='PUBLISHED_AUTHOR_MANUAL_TRACK_NOT_NEW_REVIEW',raw_member_sha256=hashlib.sha256(z.read('outputs.dir/manual_tracking.dat')).hexdigest()))
            counts={k:int((state==v).sum()) for k,v in codes.items()};projects.append(dict(project_id=project,software_version=version,pairs=T,nodes=N,counts=counts,combined_manual_mean=glob.findtext('directVelocities/combined'),manual_tracking_present='outputs.dir/manual_tracking.dat' in z.namelist(),not_all_differences_explained_by_manual_combination=True));print('SOURCE_VECTOR_AUDIT',project,counts,flush=True)
    table(OUT/'references/source_vector_lineage.parquet',lineage);table(OUT/'references/source_member_registry.csv',members);table(OUT/'references/published_manual_tracks.parquet',manual);table(OUT/'validation/source_semantic_difference_report.csv',differences);dump(OUT/'validation/source_project_audit.json',dict(projects=projects,numeric_identity_tolerance_m_s=1e-7,tolerance_scope='serialized equation consistency, not a physical accuracy target',matching='unique local coordinates and explicit pair IDs; never velocity-nearest',unresolved_not_deleted=True))
if __name__=='__main__':run()
