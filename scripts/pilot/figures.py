from .pipeline import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','DejaVu Sans'],'font.size':8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none','axes.labelsize':8,'axes.titlesize':9,'legend.frameon':False})
COLORS={'openpiv':'#4C7895','farneback':'#CB9678','reference':'#5F6C5D'}

def save(fig,name):
    fig.savefig(OUT/'figures'/(name+'.svg'),bbox_inches='tight')
    fig.savefig(OUT/'figures'/(name+'.pdf'),bbox_inches='tight')
    fig.savefig(OUT/'figures'/(name+'.png'),dpi=600,bbox_inches='tight')
    plt.close(fig)

def figures(cfg):
    metrics=pd.read_csv(OUT/'validation/pilot_metrics.csv');sm=pd.read_csv(OUT/'reconstruction/sparse_metrics.csv')
    fig,axs=plt.subplots(1,3,figsize=(7.2,2.5),layout='constrained')
    texts=[('A  Sources','Bodart: one simulation\n3 selected visual conditions\n200 unique reference intervals\n\nLeitao: 7 experiments\n9 videos, 3 diagnostic samples\n\nWASHTREET: 2 trials × 51 frames\n+ separate raw calibration clip'),('B  Candidate products','Same-decode image + PTS\nSource camera transformation\nOpenPIV / Farneback\nPair and 0.5 / 1 / 2 s fields\nQuality and missingness retained'),('C  Evidence boundary','Synthetic numerical validation\nHeldout sparse reconstruction\n\nCity calibration / radar: BLOCKED\nPerspective plane: unidentified\nWASHTREET: candidate local fields')]
    for ax,(title,text) in zip(axs,texts):
        ax.axis('off');ax.set_title(title,loc='left',fontweight='bold');ax.text(.02,.92,text,va='top',linespacing=1.65,transform=ax.transAxes)
    save(fig,'Fig1_provenance')
    timing=json.loads((OUT/'validation/timing_validation.json').read_text())['sequences'];city=[t for t in timing if t['sequence'].startswith('E')]
    gcps=pd.read_csv(OUT/'calibration/bodart_gcp_residuals.csv')
    fig,ax=plt.subplots(1,3,figsize=(7.2,2.5),layout='constrained')
    ax[0].bar(np.arange(len(city)),[c['median_decoded_pts_interval_s']*1000 for c in city],color=COLORS['openpiv']);ax[0].set_xticks(np.arange(len(city)),[c['sequence'].replace('_Cam','C') for c in city],rotation=65,ha='right');ax[0].set_ylabel('Median decoded PTS interval (ms)');ax[0].set_title('A  Media timing, not capture clock',loc='left')
    ax[1].plot(np.arange(len(gcps)),gcps.error_direct_px,'o',ms=3,color=COLORS['openpiv']);ax[1].axhline(cfg['gates']['source_gcp_max_px'],ls='--',c='gray');ax[1].set(xlabel='Source control point',ylabel='Projection residual (px)',title='B  Source GCP consistency')
    ax[2].axis('off');ax[2].text(0,1,'C  Unresolved physical quantities',va='top',fontweight='bold');ax[2].text(0,.8,'City world-image geometry\nRadar footprint and direction\nSensor/video clock anchor\nPerspective water elevation\n\nNo radar-derived scale fit',va='top',linespacing=1.8)
    save(fig,'Fig2_time_geometry')
    ds=xr.open_zarr(OUT/'velocity_fields/01_particles/openpiv/pairs.zarr').load();ref=np.load(OUT/'references/bodart_unique.npz')
    fig,ax=plt.subplots(1,3,figsize=(7.2,2.5),layout='constrained')
    im=cv2.imdecode(np.fromfile(OUT/'masks/01_particles_source.png',np.uint8),cv2.IMREAD_GRAYSCALE)
    ax[0].imshow(im,cmap='gray');ax[0].quiver(ds.pixel_x,ds.pixel_y,ds.displacement_px.values[60,:,:,0],ds.displacement_px.values[60,:,:,1],color='#CB9678',angles='xy',scale_units='xy',scale=1);ax[0].set_title('A  Actual image and displacement',loc='left');ax[0].set_axis_off()
    speed=np.linalg.norm(ds.velocity.values[60],axis=-1)
    for aa,value,title in zip(ax[1:],[ds.velocity.values[60],ds.reference.values[60]],['B  Candidate OpenPIV','C  Simulation reference']):
        pc=aa.pcolormesh(ds.world_x,ds.world_y,np.linalg.norm(value,axis=-1),shading='nearest',cmap='cividis',vmin=.6,vmax=2.)
        aa.quiver(ds.world_x,ds.world_y,value[:,:,0],value[:,:,1],color='white',alpha=.6);aa.set(xlabel='World X (m)',ylabel='World Y (m)',title=title,aspect='equal')
    fig.colorbar(pc,ax=ax[1:],label='Speed (m/s)',shrink=.75)
    save(fig,'Fig3_velocity_production')
    fig,ax=plt.subplots(2,3,figsize=(7.2,4.3),layout='constrained')
    for row,(case,times) in enumerate([('01_particles',[.5,1.5,2.5]),('washtreet_test1',[0.,.5,1.])]):
        field=xr.open_zarr(OUT/'velocity_fields'/case/'openpiv/velocity_0p5s.zarr').load()
        for j,t in enumerate(times):
            i=int(np.argmin(abs(field.time.values-t)));v=field.velocity.values[i];s=np.linalg.norm(v,axis=-1)
            pc=ax[row,j].imshow(s,cmap='cividis',origin='upper',aspect='auto',vmin=.6 if row==0 else 0,vmax=2 if row==0 else .3)
            ax[row,j].set_title(f'{case}: {float(field.time.values[i]):.1f}–{float(field.time.values[i])+.5:.1f} s',fontsize=8);ax[row,j].set(xlabel='Native vector column',ylabel='Native vector row')
        fig.colorbar(pc,ax=ax[row,:],label='Candidate speed (m/s)',shrink=.7)
    save(fig,'Fig4_time_resolved_candidates')
    fig,ax=plt.subplots(1,3,figsize=(7.2,2.6),layout='constrained')
    test=metrics[metrics.split=='test'];cases=cfg['bodart']['cases'];pos=np.arange(len(cases))
    for method,offset in [('openpiv',-.17),('farneback',.17)]:
        v=test[test.method==method].set_index('sequence').reindex(cases)
        ax[0].bar(pos+offset,v.epe_m_s,width=.32,color=COLORS[method],label=method)
        ax[1].bar(pos+offset,v.median_rme_percent,width=.32,color=COLORS[method])
    for aa in ax[:2]:aa.set_xticks(pos,['particles','mesh','cloudy*'],rotation=30);aa.axhline(0,c='gray',lw=.5)
    ax[0].set(ylabel='Mean endpoint error (m/s)',title='A  Heldout native-vector error');ax[0].legend(fontsize=7)
    ax[1].set(ylabel='Median magnitude bias (%)',title='B  *Plane-dependent scenario')
    city=pd.read_parquet(OUT/'references/leitao_published_pairs.parquet')
    ax[2].scatter(city.radar_bulk_m_s,city.published_ssiv_m_s,s=6,color=COLORS['openpiv'],alpha=.5);lim=max(city.radar_bulk_m_s.max(),city.published_ssiv_m_s.max());ax[2].plot([0,lim],[0,lim],c='gray',lw=.7);ax[2].set(xlabel='Released radar bulk (m/s)',ylabel='Published SSIV (m/s)',title='C  Original results only')
    save(fig,'Fig5_reference_errors')
    fig,ax=plt.subplots(1,3,figsize=(7.2,2.5),layout='constrained')
    for experiment,ls in [('reference_only','-'),('visual_end_to_end','--')]:
        for method,color in [('idw',COLORS['openpiv']),('rbf',COLORS['farneback']),('spacetime_idw',COLORS['reference'])]:
            sub=sm[(sm.experiment==experiment)&(sm.method==method)&(sm.task=='random_space')].sort_values('retention')
            ax[0].plot(sub.retention,sub.epe_m_s,ls=ls,marker='o',ms=3,color=color,label=method if experiment=='reference_only' else None)
    ax[0].set(xlabel='Requested observation fraction',ylabel='Heldout EPE (m/s)',title='A  Solid: reference; dashed: visual');ax[0].legend(fontsize=6)
    sub=sm[(sm.experiment=='reference_only')&(sm.retention==.5)&(sm.task=='temporal_gap')]
    ax[1].bar(sub.method,sub.prediction_coverage,color=[COLORS['openpiv'],COLORS['farneback'],COLORS['reference']]);ax[1].tick_params(axis='x',rotation=35);ax[1].set(ylabel='Heldout prediction coverage',ylim=(0,1.05),title='B  Whole-time-layer gaps')
    d=np.load(OUT/'reconstruction/reference_only_spatial_block_0.5_spacetime_idw.npz');e=np.linalg.norm(d['prediction'][10]-d['reference'][10],axis=-1);xy=d['xy'];pc=ax[2].scatter(xy[:,0],xy[:,1],c=e,s=10,cmap='magma');ax[2].set(xlabel='World X (m)',ylabel='World Y (m)',title='C  Block-gap error, one time');fig.colorbar(pc,ax=ax[2],label='EPE (m/s)',shrink=.7)
    save(fig,'Fig6_sparse_reconstruction')
    dump(OUT/'figures/figure_contract.json',dict(backend='Python/matplotlib',formats=['svg','pdf','png600dpi'],figures=6,synthetic_data_used_for_artwork=False,quantitative_data='all panels load actual pilot products',blocked_claims='explicit in Fig2 and Fig5',figure4_status='candidate time-resolved fields, not independently validated real-water truth'))
