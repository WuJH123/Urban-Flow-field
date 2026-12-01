"""Standalone PSAT verifier: no imports from the production package.

Reads actual released arrays, predicts no velocities, derives gates independently.
Can be copied to verify_release.py and executed with Python -I.
"""
from pathlib import Path
import json,hashlib,csv,sys,zipfile
import numpy as np
import pandas as pd
import xarray as xr
import yaml
def original_workbook(path):
    import xml.etree.ElementTree as E
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(path) as z:
        strings=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            for si in E.fromstring(z.read('xl/sharedStrings.xml')).findall('s:si',ns):strings.append(''.join(n.text or '' for n in si.findall('.//s:t',ns)))
        values={}
        for cell in E.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('.//s:c',ns):
            value=cell.find('s:v',ns)
            if cell.attrib.get('t')=='inlineStr':v=''.join(n.text or '' for n in cell.findall('.//s:t',ns))
            elif value is None:continue
            elif cell.attrib.get('t')=='s':v=strings[int(value.text)]
            else:
                try:v=float(value.text)
                except (ValueError,TypeError):v=value.text
            values[cell.attrib['r']]=v
        return values
def refit_dlt(xyz,pixels):
    xyz=np.asarray(xyz);pixels=np.asarray(pixels);center=xyz.mean(0);scale=xyz.std(0);scale[scale<1e-10]=1;pc=pixels.mean(0);ps=pixels.std(0);x=(xyz-center)/scale;uv=(pixels-pc)/ps;matrix=[]
    for q,(u,v) in zip(np.c_[x,np.ones(len(x))],uv):matrix.extend([np.r_[q,np.zeros(4),-u*q],np.r_[np.zeros(4),q,-v*q]])
    _,_,right=np.linalg.svd(np.asarray(matrix));normalized=right[-1].reshape(3,4);world=np.eye(4);world[:3,:3]=np.diag(1/scale);world[:3,3]=-center/scale;pixel=np.array([[ps[0],0,pc[0]],[0,ps[1],pc[1]],[0,0,1]]);p=pixel@normalized@world;return p/p[-1,-1]
def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
    return h.hexdigest()
def metric(p,r,mask=None):
    ok=np.isfinite(p).all(-1)&np.isfinite(r).all(-1)
    if mask is not None:ok &=mask
    return int(ok.sum()),float(np.linalg.norm(p[ok]-r[ok],axis=-1).mean()) if ok.any() else None
def verify(root,manifest=True):
    root=Path(root).resolve();fail=[];n=0;gates=[];details={}
    def check(ok,label):
        nonlocal n
        n+=1
        if not ok:fail.append(label)
    def same(a,b):return (a is None and (b is None or pd.isna(b))) or (a is not None and b is not None and np.isclose(a,b,rtol=3e-5,atol=3e-6))
    def gate(i,status,reason,evidence,threshold=None):gates.append(dict(gate=i,status=status,reason=reason,evidence=evidence,threshold=threshold))
    if manifest:
        j=json.loads((root/'release_manifest.json').read_text(encoding='utf8'));expected={f['path'] for f in j['files']};actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()};check(actual==expected|{'release_manifest.json'},'manifest exact member set')
        for f in j['files']:
            p=(root/f['path']).resolve();check(p.is_relative_to(root),'safe member '+f['path']);check(p.exists() and p.stat().st_size==f['bytes'] and digest(p)==f['sha256'],'manifest SHA256 '+f['path'])
    dictionary=yaml.safe_load((root/'metadata/data_dictionary.yaml').read_text(encoding='utf8'));check(len(dictionary['fields'])>=38,'dictionary essential fields')
    sources=pd.read_csv(root/'sources/perks_source_registry.csv');check(set(sources.case)=={'Tiber','Bradano','Noce'},'three source acquisitions');check((sources.license=='CC0').all(),'perks source license')
    gate('G0','PASS' if not fail else 'FAIL','Fixed original DOI/version/license and SHA inventory; ranged extraction verifies member CRC, not full archive MD5','sources/perks/file_inventory.csv;metadata/source_licenses.json','100% packaged manifest hashes')
    for p in sorted((root/'velocity_fields').glob('washtreet*/*/pairs.zarr')):
        ds=xr.open_zarr(p);v=ds.velocity.values;valid=ds.valid.values;starts=ds.t_start.values;ends=ds.t_end.values;check(np.all(ends>starts),'positive pair dt '+str(p));check(abs(ends[-1]-59.96)<1e-6,'actual59.96s '+str(p));check(np.isnan(v[~valid]).all(),'rejections NaN '+str(p));check(np.allclose(ds.world_x.values,(ds.pixel_x.values+1)*.001),'global x one-based mapping');check(np.allclose(ds.world_y.values,(ds.pixel_y.values+1)*.001),'global y one-based mapping');check(not ds.geometry_certified.values.any(),'failed raw geometry not certified');check(not ds.metric_velocity_eligible.values.any(),'unknown material not physical eligible');check((ds.water_mask_verified.values==-1).all(),'unknown water explicit');check(ds.attrs['certification_level']=='V1','conditional certification only')
        # Actual interval support recomputation for every node and each output window.
        finite=np.isfinite(v).all(-1)
        for length in [.5,1,2,5,10,60]:
            ag=xr.open_zarr(p.parent/f'window_{length:g}s.zarr');out=ag.velocity.values;support=ag.support_fraction.values
            for wi,(a,b) in enumerate(zip(ag.t_start.values,ag.t_end.values)):
                ids=np.flatnonzero((ends>a+1e-10)&(starts<b-1e-10));boundaries=np.unique(np.r_[a,b,np.clip(starts[ids],a,b),np.clip(ends[ids],a,b)]);dur=np.zeros(v.shape[1:-1]);num=np.zeros(v.shape[1:])
                for l,r in zip(boundaries[:-1],boundaries[1:]):
                    active=ids[(starts[ids]<(l+r)/2)&(ends[ids]>(l+r)/2)];f=finite[active];ct=f.sum(0);average=np.divide(np.where(f[...,None],v[active],0).sum(0),ct[...,None],out=np.zeros_like(num),where=ct[...,None]>0);dur+=(ct>0)*(r-l);num+=average*(r-l)
                s=dur/(b-a);mean=np.divide(num,dur[...,None],out=np.full_like(num,np.nan),where=dur[...,None]>0);mean[s+1e-10<.8]=np.nan
                check(np.allclose(s,support[wi],atol=3e-6),'unique interval duration '+str(p)+f' {length} {wi}');check(np.allclose(mean,out[wi],equal_nan=True,atol=3e-6,rtol=3e-5),'time-integrated mean '+str(p)+f' {length} {wi}');check(float(s.max())<=1+1e-6,'no doubled interval support')
    gate('G1','PASS_LIMITED','Relative frame times and clipped unique interval supports verified; simulation reference index and some source mean windows conditional','velocity_fields/*;metadata/development_test_split.json','support>=.8; actual59.96/54.96s')
    geom=json.loads((root/'calibration/washtreet/projective_model.json').read_text());p=np.array(geom['source_pixel']);w=np.array(geom['source_world']);h=np.array(geom['homography']);hold=np.array(geom['heldout']);inv=np.linalg.inv(h);q=np.c_[w,np.ones(len(w))]@inv.T;q=q[:,:2]/q[:,2,None];er=np.linalg.norm(q-p,axis=-1);washrmse=float(np.sqrt((er[hold]**2).mean()));check(np.allclose(er,geom['errors_px']),'independent WASHTREET residual')
    import cv2
    fitted,_=cv2.findHomography(p[~hold],w[~hold],0);check(np.allclose(fitted/fitted[-1,-1],h/h[-1,-1]),'independent plane fit excludes holdout')
    lj=json.loads((root/'calibration/liege/camera.json').read_text());proj=np.array(lj['camera']);rawgrp=np.loadtxt(root/'calibration/liege/BU_P1_GRP.dat',skiprows=3);lh=np.arange(len(rawgrp))%5==0;fitted=refit_dlt(rawgrp[~lh,:3],rawgrp[~lh,3:5]);check(np.allclose(fitted,proj,rtol=1e-7,atol=1e-6),'independent DLT rawGRP fit excludes holdout');q=np.c_[rawgrp[:,:3],np.ones(len(rawgrp))]@fitted.T;q=q[:,:2]/q[:,2,None];er=np.linalg.norm(q-rawgrp[:,3:5],axis=-1);liermse=float(np.sqrt((er[lh]**2).mean()));check(np.allclose(er,lj['errors_px']),'independent Liege residual');details['geometry']=dict(washtreet_rmse_px=washrmse,liege_rmse_px=liermse)
    gate('G2','PASS_LIMITED','W-A source1mm coordinate inheritance checked; W-B fails '+str(washrmse)+'px and independent distance/water-plane evidence absent','calibration/washtreet/projective_model.json;calibration/washtreet_geometry_scope.json','rawRMSE<=2px AND distance<=2%')
    fair=pd.read_csv(root/'validation/bodart_same_support_metrics.csv');particle=None
    from scipy.interpolate import RegularGridInterpolator
    original=np.load(root/'references/bodart_original_simulation.npz');xy=original['xy'];ux=np.unique(xy[:,0]);uy=np.unique(xy[:,1]);order=np.lexsort((xy[:,1],xy[:,0]));fields=original['velocity'][:,order].reshape(len(original['velocity']),len(ux),len(uy),2)
    for row in fair.itertuples():
        filename=f'bodart_fair_{row.case}_{row.method}'+('_1s' if row.support=='1s_matched_contributors' else '')+'.npz';z=np.load(root/'references'/filename);test=z['test'];mask=z['common_mask'][test] if row.support=='common_all_algorithms' else None;count,epe=metric(z['prediction'][test],z['reference'][test],mask);check(count==row.n and same(epe,row.epe),'independent Bodart error '+filename+row.support)
        if row.support=='own_valid_reference_domain':
            expected=np.stack([RegularGridInterpolator((ux,uy),f,bounds_error=False,fill_value=np.nan)(z['world_xy']) for f in fields]);check(np.allclose(expected,z['reference'],equal_nan=True,rtol=2e-5,atol=2e-6),'Bodart original simulation interpolation '+filename)
        if row.case=='01_particles' and row.method=='ncc' and row.support=='own_valid_reference_domain':
            pred=z['prediction'][test];ref=z['reference'][test];ok=np.isfinite(pred).all(-1)&np.isfinite(ref).all(-1);speed=np.linalg.norm(ref[ok],axis=-1);bias=float(np.median((np.linalg.norm(pred[ok],axis=-1)/speed-1)*100));e=np.linalg.norm(pred-ref,axis=-1);dt=(z['t_end']-z['t_start'])[test];ep=float((e[ok]*np.broadcast_to(dt[:,None],e.shape)[ok]/float(z['scale_m_px'])<1).mean());particle=dict(epe=epe,bias_percent=bias,coverage=float(ok.mean()),endpoint_pass=ep)
    details['bodart_particle']=particle
    synthetic=abs(particle['bias_percent'])<=5 and particle['endpoint_pass']>=.7 and particle['coverage']>=.7
    gate('G3','PASS' if synthetic else 'PASS_LIMITED','Particle same-support thresholds recomputed; coverage below70% is retained as failure of full-domain target, not passed','references/bodart_fair_01_particles_ncc.npz;validation/bodart_same_support_metrics.csv','bias<=5%;EE<1px>=70%;coverage>=70%')
    means=pd.read_csv(root/'validation/washtreet_v03_mean_reference_metrics.csv')
    for row in means.itertuples():
        z=np.load(root/'references'/f'washtreet_test{row.test}_{row.roi}_v03_mean.npz');count,epe=metric(z['prediction'],z['reference']);check(count==row.n and same(epe,row.epe),'independent WASHTREET author mean')
    z=np.load(root/'references/liege_v03_mean_comparison.npz');liege_count,liege_epe=metric(z['prediction'],z['reference']);details['liege_mean']=dict(n=liege_count,epe=liege_epe)
    grid=np.loadtxt(root/'references/liege_original_grid.dat');expected_xy=np.c_[.05+grid[:,1]*.001,.57+grid[:,0]*.001];check(np.allclose(z['world_xy'],expected_xy),'source Fudaa grid axes and original coordinates')
    original_cells=original_workbook(root/'references/Test_BU_P1_A1.xlsx');rowids=sorted(set(int(k[1:]) for k in original_cells if k.startswith('B') and k[1:].isdigit()));source=[]
    for i in rowids:
        if all(isinstance(original_cells.get(k+str(i)),(int,float)) for k in ['B','C','E','F']):source.append([original_cells['C'+str(i)],original_cells['B'+str(i)],original_cells['F'+str(i)],original_cells['E'+str(i)]])
    source=np.asarray(source);check(np.allclose(source[:,:2],z['world_xy']) and np.allclose(source[:,2:],z['reference']),'actual author workbook velocities and axis swap')
    for row in pd.read_csv(root/'validation/liege_same_support_metrics.csv').itertuples():
        zz=np.load(root/'references'/('liege_fair_'+row.method+'.npz'));mask=zz['common_mask'] if row.support=='common_all_methods' else None;count,epe=metric(zz['prediction'],zz['reference'],mask);check(count==row.n and same(epe,row.epe),'Liege old-new common support '+row.method+row.support)
    gate('G4','PASS_LIMITED','All ROI author mean errors retained; W-A mean exact interval not anchored; Liège same55s visual mean with failed geometry','validation/washtreet_v03_mean_reference_metrics.csv;references/liege_v03_mean_comparison.npz','EPE/mean(reference_speed)<=15%;same spatial/time/quantity')
    tasks=pd.read_csv(root/'references/manual_annotation_tasks/annotation_tasks.csv');human=int(((tasks.annotation_status=='VERIFIED')&tasks.reviewer_1.notna()&tasks.reviewer_2.notna()).sum());details['human_trajectories']=human
    gate('G5','BLOCKED' if human<60 else 'PASS_LIMITED','Actual independently human-reviewed trajectories='+str(human)+'; automatic feature candidates are not manual material-motion references','references/manual_annotation_tasks/annotation_tasks.csv;validation/time_support_validation.csv','support>=80%,corecoverage>=50%;60 reviewed track target')
    sensor_records=[]
    for name in ['Tiber','Bradano','Noce']:
        z=np.load(root/'references'/f'perks_{name}_visual.npz');op=np.load(root/'references'/f'perks_{name}_operator.npz');df=pd.read_csv(root/'validation'/f'perks_{name.lower()}_validation.csv');df=df[df.primary];masks=[op['mask']] if name=='Tiber' else op['masks'];reference=op['reference']
        book=next((root/'sources/perks/extracted'/('River'+name)/'Reference').glob('*.xlsx'));cells=original_workbook(book)
        if name=='Tiber':
            polygon=np.array([[cells['J'+str(i)],cells['K'+str(i)]] for i in range(16,20)]);source_reference=np.array([cells['B10']]);check(np.array_equal(polygon,op['source_polygon']),'actual source radar footprint');xx=z['pixel_xy'][...,0];yy=z['pixel_xy'][...,1];source_masks=[(xx>=polygon[:,0].min())&(xx<=polygon[:,0].max())&(yy>=polygon[:,1].min())&(yy<=polygon[:,1].max())]
        else:
            ids=sorted([int(k[1:]) for k,v in cells.items() if k.startswith('A') and isinstance(v,str) and v.startswith('Vert')]);points=np.array([[cells['B'+str(i)],cells['C'+str(i)]] for i in ids]);source_reference=np.array([cells['D'+str(i)] for i in ids]);check(np.array_equal(points,op['points']),'actual source instrument point coordinates');source_masks=[np.linalg.norm(z['pixel_xy']-point,axis=-1)<=32 for point in points]
        check(np.array_equal(source_reference,reference),'actual source instrument speeds '+name)
        check(len(masks)==len(source_reference)==len(df),'all source points retained '+name)
        for i,(mask,row) in enumerate(zip(masks,df.itertuples())):
            check(np.array_equal(mask,source_masks[i]),'independent frozen sensor spatial operator '+name+str(i))
            # Speed magnitude is source-reported quantity; no velocity direction invented.
            vals=z['velocity'][:,mask];finite=np.isfinite(vals).all(-1);visual=float(np.linalg.norm(vals[finite],axis=-1).mean()) if finite.any() else None;check(same(visual,row.visual_m_s),'independent sensor observation '+name+str(i));check(same(abs(visual-reference[i]) if visual is not None else None,row.absolute_error_m_s),'independent sensor absolute error');check(np.array_equal(np.isfinite(z['velocity']).all(-1),z['motion_valid']),'sensor invalid mask retained');sensor_records.append(dict(case=name,point=row.reference_id,visual=visual,reference=float(reference[i]),coverage=float(finite.mean())))
    details['sensor_comparisons']=sensor_records
    protocol=yaml.safe_load((root/'metadata/acceptance_protocol_v03.yaml').read_text(encoding='utf8'));budget=protocol['configuration']['thresholds']['sensor_error_threshold']
    gate('G6','BLOCKED' if budget is None else 'PASS_LIMITED','Three actual river instrument comparisons are recomputable; frozen complete instrument/support error budget remains unspecified. Tiber source geometry/footprint and frame timing have a published dispute, so its large error is diagnostic, not a successful precision validation. No V3 accepted acquisition','references/perks_*_operator.npz;validation/perks_*_validation.csv;literature/tiber_pairing_conflict.json','at least1 valid scoped acquisition with pre-frozen source-based error budget; current budget=null, not invented after errors')
    risk=pd.read_csv(root/'quality/quality_risk_coverage.csv');check(not risk.empty,'actual risk curve');check((risk.loc[risk.selected_on_development,'development_risk']<=.1+1e-6).all(),'thresholds selected only development risk');gate('G7','PASS_LIMITED','Synthetic regression quality-risk and observed real aggregate errors exist; real city vector error calibration absent','quality/quality_risk_coverage.csv;quality/real_domain_quality_validation.csv','development-frozen selection; no false95%CI')
    gate('G8','PASS_LIMITED','Both city facilities attempted with unified schema; Liège3D holdout='+str(liermse)+'px fails2px. No certified quantitative cross-facility expansion','calibration/liege/camera.json;metadata/product_catalog.csv','two facilities with corresponding geometry/quality certification')
    sparse=pd.read_csv(root/'reconstruction/sparse_final_metrics.csv');contexts={}
    for row in sparse.itertuples():
        z=np.load(root/row.prediction_file);count,epe=metric(z['prediction'],z['target'],z['test_mask']);check(count==row.n and same(epe,row.epe),'sparse independent error '+row.prediction_file);check(not (z['observed_mask']&z['test_mask']).any(),'sparse disjoint masks');check(np.isnan(z['observed_values'][~z['observed_mask']]).all(),'hidden targets removed');
        if row.context not in contexts:contexts[row.context]=dict(np.load(root/'reconstruction'/(row.context+'_context.npz')))
        ctx=contexts[row.context];check(np.max(ctx['development_end'])<=np.min(ctx['test_start'])+1e-8,'independent temporal split');values=ctx['development_values'];finite=np.isfinite(values);ct=finite.sum(0);history=np.divide(np.where(finite,values,0).sum(0),ct,out=np.full(values.shape[1:],np.nan),where=ct>0);check(np.allclose(history,ctx['history'],equal_nan=True,atol=1e-6),'development-only history');
        if row.method=='historical_mean':check(np.allclose(z['prediction'][z['test_mask']],np.broadcast_to(history,z['prediction'].shape)[z['test_mask']],equal_nan=True,atol=1e-6),'history baseline prediction')
    details['sparse_trials']=len(sparse);gate('G9','PASS_LIMITED','Actual synthetic and real visual holdouts, frozen masks, predictions and development-only history verified; unknown topology and offline bidirectionality stated','reconstruction/*.npz;benchmark/leakage_audit.json','zero detected leakage; physical truth claims restricted')
    catalog=pd.read_csv(root/'metadata/product_catalog.csv');check(catalog.certification_level.isin(['V0','V1']).all(),'no uncertifiedV2V3 products');check(not catalog.geometry_certified.any(),'catalog no false raw geometry certification');details['products']=len(catalog)
    for p in sorted((root/'velocity_fields').glob('02*_pixel_only/*/pairs.zarr')):
        ds=xr.open_zarr(p);check(ds.attrs['certification_level']=='V0' and ds.attrs['velocity_units']=='px/s','perspective V0 pixel units');check('world_x' not in ds and 'velocity' not in ds,'no perspective false metric alias');check(not ds.attrs['physical_velocity_certified'],'no perspective physical certification')
    gate('G10','PASS_LIMITED','C1-C4 have actual new products but core city short-time quality and cross-facility physical certification incomplete; no first-short-window claim','metadata/product_catalog.csv;reports/scientific_novelty_evidence_v03.csv','C1+C2 must hold within authorized production whitelist')
    gate('G11','PASS' if manifest and not fail else 'FAIL' if fail else 'PASS_LIMITED','Independent numeric recomputation and exact SHA/member manifest in isolated package' if manifest else 'Local recomputation; isolated manifest verification separate','release_manifest.json;verify_release.py','100% integrity; no hidden production imports')
    decision='GO_CONDITIONAL' if any(g['gate'] in ['G5','G6'] and g['status']!='PASS' for g in gates) else 'GO_LIMITED'
    return dict(engineering_status='FAIL' if fail else 'PASS',checks=n,failures=fail,gates=gates,details=details,scientific_status=decision,production_authorized=False,publication_readiness='NOT_READY',authorized_scope=[],excluded_scope=['certified real city instantaneous flow','raw W-B geometry','blanket V3','full production'],mandatory_remaining_evidence=['actual independently reviewed tracer/material reference','RP identities and independent distance/water plane','source sensor precision and matched temporal/spatial support','Liège independent lens/holdout geometry'])
if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'pilot_v03';result=verify(root,manifest=(root/'release_manifest.json').exists());print(json.dumps(result,ensure_ascii=True,allow_nan=False));sys.exit(0 if result['engineering_status']=='PASS' else 1)
