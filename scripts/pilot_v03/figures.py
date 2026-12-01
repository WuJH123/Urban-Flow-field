"""Eight quantitative evidence figures, English labels, actual arrays only."""
from .common import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import xarray as xr
from PIL import Image,ImageOps,ImageDraw
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'svg.fonttype':'none','pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False})
COLORS=['#507c9c','#c4845c','#709b86','#8f829f']
def save(fig,name,source,claim):
    fig.supxlabel(source,fontsize=6);fig.set_layout_engine('constrained')
    for ext in ['svg','pdf','png']:fig.savefig(OUT/'figures'/(name+'.'+ext),dpi=600,bbox_inches='tight')
    plt.close(fig)
    return dict(figure=name,claim=claim,source=source,backend='Python matplotlib',formats='SVG/PDF/600dpiPNG',review_risk='conditional estimates and failed gates explicitly labeled')
def run():
    contracts=[];cat=pd.read_csv(OUT/'metadata/product_catalog.csv');increment=pd.read_csv(OUT/'reports/verified_data_increment_statistics.csv')
    #1 actual sources and product counts, no fictitious global coverage.
    fig,ax=plt.subplots(1,2,figsize=(7.2,3.2));g=cat.groupby('source_id').agg(fields=('fields','sum'),finite=('vectors_finite','sum'));g.fields.plot.bar(ax=ax[0],color=COLORS);ax[0].set_ylabel('Stored native / window fields');ax[0].set_xlabel('Source dataset');ax[0].tick_params(axis='x',rotation=0);ax[0].set_title('a  Scope-labeled V0/V1 products')
    labels=['Simulation C','City visual mean B','River instrument A','New visual estimate D'];counts=[1,3,3,4];ax[1].barh(labels,counts,color=COLORS);ax[1].set_xlabel('Source simulations / acquisitions / datasets');ax[1].set_title('b  Evidence roles (not equal truths)');ax[1].set_xlim(0,5)
    table(OUT/'figures/figure01_source_data.csv',g.reset_index());contracts.append(save(fig,'Figure01_sources','Source: metadata/product_catalog.csv; fixed-source reference inventories','New products preserve different evidence roles'))
    #2 Actual held-out error distributions and certified threshold.
    was=json.loads((OUT/'calibration/washtreet/projective_model.json').read_text());lie=json.loads((OUT/'calibration/liege/camera.json').read_text());rad=json.loads((OUT/'calibration/washtreet/radial_sensitivity.json').read_text());fig,ax=plt.subplots(1,3,figsize=(7.2,3.2));pix=np.array(was['source_pixel']);held=np.array(was['heldout']);ax[0].scatter(pix[~held,0],pix[~held,1],s=12,label='Fit');ax[0].scatter(pix[held,0],pix[held,1],s=25,c=COLORS[1],marker='x',label='Frozen holdout');ax[0].invert_yaxis();ax[0].set(xlabel='Source column (px)',ylabel='Source row (px)',title='a  Candidate RP identities');ax[0].legend(fontsize=6)
    groups=[np.array(was['errors_px'])[held],np.array(rad['errors_px'])[held],np.array(lie['errors_px'])[np.array(lie['holdout'])]]
    ax[1].boxplot(groups,tick_labels=['W-B plane','W-B radial','Liege DLT'],showfliers=True);ax[1].axhline(2,c='#b65151',ls='--',label='2 px target');ax[1].set(ylabel='Held-out error (px)',title='b  All models uncertified');ax[1].tick_params(axis='x',rotation=25);ax[1].legend(fontsize=6)
    q=pd.read_csv(OUT/'calibration/washtreet_geometry_uncertainty.csv');ax[2].scatter(q.point_id,q.gsd_min_m_px*1000,s=10,label='Min singular scale');ax[2].scatter(q.point_id,q.gsd_max_m_px*1000,s=10,label='Max singular scale');ax[2].set(xlabel='Candidate RP ID',ylabel='Local scale (mm/px)',title='c  Plane-model sensitivity');ax[2].legend(fontsize=6)
    contracts.append(save(fig,'Figure02_geometry','Source: calibration/washtreet/projective_model.json; liege/camera.json; radial_sensitivity.json','Inherited W-A scale is distinct from failed new raw geometry'))
    #3 Fair common support errors and risk coverage.
    d=pd.read_csv(OUT/'validation/bodart_same_support_metrics.csv');risk=pd.read_csv(OUT/'quality/quality_risk_coverage.csv');fig,ax=plt.subplots(1,3,figsize=(7.2,3.1));dd=d[(d.case=='01_particles')&(d.support=='common_all_algorithms')];ax[0].bar(dd.method,dd.epe,color=COLORS[:3]);ax[0].set(ylabel='Endpoint error (m/s)',title='a  Identical common support');ax[0].tick_params(axis='x',rotation=25)
    dd=d[(d.case=='01_particles')&(d.support=='own_valid_reference_domain')];ax[1].bar(dd.method,100*dd.coverage,color=COLORS[:3]);ax[1].axhline(70,color='#b65151',ls='--');ax[1].set(ylabel='Own-domain coverage (%)',title='b  Rejections remain visible',ylim=(0,105));ax[1].tick_params(axis='x',rotation=25)
    for i,(name,g) in enumerate(risk[risk['product'].str.contains('01_particles')].groupby('product')):
        ax[2].plot(100*g.test_coverage,100*g.test_risk,'.-',ms=3,label=name.split('_')[-1],color=COLORS[i%4])
    ax[2].set(xlabel='Historical test coverage (%)',ylabel='EE >= 1 px (%)',title='c  Synthetic risk, not real CI');ax[2].legend(fontsize=6)
    contracts.append(save(fig,'Figure03_synthetic','Source: validation/bodart_same_support_metrics.csv; quality/quality_risk_coverage.csv','Same-support comparison exposes high-coverage low-accuracy failures'))
    #4 frozen upstream region, fixed12..13s window, no best snapshot selection.
    folder=OUT/'velocity_fields/washtreet_test1_upstream/deformation_piv';ds=xr.open_zarr(folder/'window_1s.zarr');mean=xr.open_zarr(folder/'window_60s.zarr');tidx=int(np.argmin(abs(ds.t_start.values-12)));speed=np.linalg.norm(ds.velocity.values[tidx],axis=-1);ms=np.linalg.norm(mean.velocity.values[0],axis=-1);vmax=max(.01,float(np.nanquantile(ms,.98)) if np.isfinite(ms).any() else .01);fig,ax=plt.subplots(1,3,figsize=(7.2,3.1));cmap=plt.get_cmap('viridis').copy();cmap.set_bad('#dddddd')
    im=ax[0].imshow(speed,cmap=cmap,vmin=0,vmax=vmax,origin='upper');ax[0].set_title('a  12-13 s, V1 estimate');ax[1].imshow(ms,cmap=cmap,vmin=0,vmax=vmax,origin='upper');ax[1].set_title('b  Actual 0-59.96 s mean');fig.colorbar(im,ax=ax[:2],label='Conditional surface speed (m/s)',shrink=.7)
    d=pd.read_csv(OUT/'validation/time_support_validation.csv')
    for i,(name,g) in enumerate(d.groupby('sequence')):ax[2].plot(g.window_s,100*g.analysis_domain_coverage,'.-',label=name.replace('washtreet_',''),color=plt.get_cmap('tab10')(i))
    ax[2].set(xscale='log',xlabel='Nominal window (s)',ylabel='Domain finite coverage (%)',title='c  Union support >= 80%',ylim=(0,105));ax[2].legend(fontsize=5)
    for a in ax[:2]:a.set(xlabel='Native grid column',ylabel='Native grid row')
    contracts.append(save(fig,'Figure04_time_products','Source: WASHTREET Test1 upstream arrays; validation/time_support_validation.csv; grey = rejected','Candidate time resolution is not certified instantaneous water velocity'))
    #5 actual source radar polygon, point comparisons all included.
    fig,ax=plt.subplots(1,3,figsize=(7.2,3.2));image=np.array(Image.open(OUT/'references/perks_Tiber_first_frame.png'));ax[0].imshow(image,cmap='gray');z=np.load(OUT/'references/perks_Tiber_operator.npz');polygon=z['source_polygon'];ax[0].plot(*np.r_[polygon,polygon[:1]].T,c='#c4845c');d=pd.read_csv(OUT/'validation/perks_tiber_validation.csv').iloc[0];ax[0].set_title('a  Tiber radar footprint');ax[0].text(.02,.02,f'Radar {d.reference_m_s:.2f}; visual {d.visual_m_s:.2f} m/s\nActual mean comparison, A reference',transform=ax[0].transAxes,fontsize=6,bbox=dict(facecolor='white',alpha=.85,edgecolor='none'));ax[0].set(xlabel='Source column (px)',ylabel='Source row (px)')
    for a,name,label in zip(ax[1:],['bradano','noce'],['b  Bradano (7 points)','c  Noce external (13 points)']):
        df=pd.read_csv(OUT/f'validation/perks_{name}_validation.csv');df=df[df.primary];a.plot(np.arange(1,len(df)+1),df.reference_m_s,'o-',label='Source instrument A',color=COLORS[0],ms=3);a.plot(np.arange(1,len(df)+1),df.visual_m_s,'x--',label='Visual, radius32px',color=COLORS[1],ms=4);a.set(xlabel='All source point IDs',ylabel='Surface speed (m/s)',title=label);a.legend(fontsize=5)
    contracts.append(save(fig,'Figure05_instruments','Source: actual Perks source workbooks and frozen observation operators; exact averaging times/precision incomplete','Independent river comparisons are scoped and retain large errors'))
    #6 rejection counts and actual automatic annotation image; visually unknown water.
    fig,ax=plt.subplots(1,2,figsize=(7.2,3.4));mm=np.load(OUT/'cache/washtreet_test1_roi_frames.npy',mmap_mode='r');ax[0].imshow(mm[300,1,48:560,48:816],cmap='gray',vmin=0,vmax=80);ax[0].set_title('a  Inherited processed tracers, 12 s');ax[0].text(.02,.03,'Display range 0-80 DN\n0 human-reviewed trajectories',transform=ax[0].transAxes,color='white',fontsize=7);ax[0].set(xlabel='ROI column (px)',ylabel='ROI row (px)')
    d=pd.read_csv(OUT/'quality/velocity_rejection_waterfall.csv');g=d[(d.sequence=='washtreet_test1_upstream')&d.exclusive_rejected.notna()];ax[1].barh(g.reason.str.replace('_',' '),100*g.exclusive_rejected/g.denominator,color=COLORS[0]);ax[1].set(xlabel='Exclusive rejection (% of all vectors)',title='b  Boundary vs matching failures')
    contracts.append(save(fig,'Figure06_observability','Source: original processed frame; quality/velocity_rejection_waterfall.csv; semantic water remains UNKNOWN','Observed matching failure is distinguished from unverified semantic masks'))
    #7 actual saved IDW task, no hand-drawn reconstruction.
    metrics=pd.read_csv(OUT/'reconstruction/sparse_final_metrics.csv');row=metrics[(metrics.context=='bodart_A')&(metrics.retention==.2)&(metrics.task=='random_space')&(metrics.method=='idw')].iloc[0];z=np.load(OUT/row.prediction_file);ctx=np.load(OUT/'reconstruction/bodart_A_context.npz');idx=0;xy=ctx['xy'];fig,ax=plt.subplots(1,3,figsize=(7.2,3.1));lim=float(np.nanquantile(np.linalg.norm(z['target'],axis=-1),.98));m=z['observed_mask'][idx]
    for a,values,title in [(ax[0],z['observed_values'][idx],'a  Frozen 20% observations'),(ax[1],z['target'][idx],'b  Simulation C target'),(ax[2],z['prediction'][idx],'c  Actual IDW prediction')]:
        color=np.linalg.norm(values,axis=-1);im=a.scatter(xy[:,0],xy[:,1],c=color,s=12,cmap='viridis',vmin=0,vmax=lim);a.set(xlabel='x (m)',ylabel='y (m)',title=title);a.set_aspect('equal')
    fig.colorbar(im,ax=ax,label='Surface speed (m/s)',shrink=.6);contracts.append(save(fig,'Figure07_sparse',f'Source: {row.prediction_file}; held-out mean EPE={row.epe:.4f}m/s; one simulation','Observed values, target and actual prediction remain independently auditable'))
    #8 product scopes and actual time-window support.
    fig,ax=plt.subplots(1,2,figsize=(7.2,3.2));g=cat[cat.source_id.isin(['WASHTREET','Liege'])].groupby(['source_id','window_s']).vectors_finite.sum().unstack(0);g.plot(ax=ax[0],marker='o',logx=True,color=COLORS[:2]);ax[0].set(xlabel='Nominal window (s)',ylabel='Finite candidate vectors',title='a  Actual conditional city extent')
    labels=['WASHTREET W-A','WASHTREET W-B','Liege BU/P1/A1','Perks scoped means'];text=['V1: inherited scale; G5 blocked','Raw geometry FAILED','V1: DLT >2 px','A comparison; no blanket V3'];ax[1].axis('off');ax[1].set_title('b  Certification boundary')
    for i,(label,txt) in enumerate(zip(labels,text)):ax[1].text(.02,.86-i*.21,label,fontsize=9,weight='bold');ax[1].text(.02,.76-i*.21,txt,fontsize=8,color=COLORS[1])
    contracts.append(save(fig,'Figure08_certification','Source: metadata/product_catalog.csv; geometry and independent reference arrays; no full production authorization','Products are separated by certified scope rather than uniformly validated'))
    table(OUT/'figures/figure_contract_and_sources.csv',contracts)
    import shutil
    source_data=OUT/'figures/source_data';source_data.mkdir(exist_ok=True)
    for name,source in [('Figure01_products','metadata/product_catalog.csv'),('Figure02_geometry','calibration/washtreet_geometry_uncertainty.csv'),('Figure02_Liege','calibration/liege/grp_reprojection.csv'),('Figure03_common_support','validation/bodart_same_support_metrics.csv'),('Figure03_risk','quality/quality_risk_coverage.csv'),('Figure04_time_support','validation/time_support_validation.csv'),('Figure05_Tiber','validation/perks_tiber_validation.csv'),('Figure05_Bradano','validation/perks_bradano_validation.csv'),('Figure05_Noce','validation/perks_noce_validation.csv'),('Figure06_rejection','quality/velocity_rejection_waterfall.csv'),('Figure07_sparse_metrics','reconstruction/sparse_final_metrics.csv'),('Figure08_certification','metadata/product_catalog.csv')]:shutil.copy2(OUT/source,source_data/(name+'.csv'))
    tiles=[]
    for p in sorted((OUT/'figures').glob('Figure*.png')):
        im=Image.open(p).convert('RGB');im.thumbnail((720,380));tile=Image.new('RGB',(740,410),'white');tile.paste(im,((740-im.width)//2,20));ImageDraw.Draw(tile).text((15,390),p.stem,fill='black');tiles.append(tile)
    sheet=Image.new('RGB',(1480,1640),'#eeeeee')
    for i,im in enumerate(tiles):sheet.paste(im,((i%2)*740,(i//2)*410))
    sheet.save(OUT/'figures/contact_sheet.png');print('FIGURES_ACTUAL',len(contracts),flush=True)
if __name__=='__main__':run()
