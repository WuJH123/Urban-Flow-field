"""Eight data-grounded Python figures; SVG, PDF and 600-dpi PNG."""
from .common import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import xarray as xr,tifffile,av,h5py

def run(cfg):
 plan=[('01_sources','The pilot adds time-resolved products on explicitly bounded source images.'),('02_bodart','Particle accuracy is condition-dependent; mesh errors remain larger.'),('03_geometry','Same-condition calibration improves the audit but fails the 2px holdout gate.'),('04_time_support','Short-window coverage and support differ across real regions.'),('05_author_mean','Low error on a small retained subset is not whole-field validation.'),('06_external','External facilities and instruments require explicit geometry and pairing evidence.'),('07_risk_coverage','Observable-rule coverage is distinct from reference error risk.'),('08_sparse','Missingness and reference type determine reconstruction performance.')]
 dump(OUT/'figures/figure_plan.json',dict(backend='Python matplotlib',exports=['SVG','PDF','600dpi PNG'],figures=[dict(name=n,conclusion=c,evidence='actual pilot_v02 numeric arrays; no invented values',review_risks='Conditional geometry, one simulation, visual means not independent instruments, no calibrated confidence intervals') for n,c in plan]))
 plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','savefig.facecolor':'white'})
 colors={'openpiv':'#0072B2','farneback':'#D55E00','ncc':'#009E73'}
 captions=[]
 def save(fig,name,caption):
  fig.savefig(OUT/'figures'/(name+'.svg'),bbox_inches='tight');fig.savefig(OUT/'figures'/(name+'.pdf'),bbox_inches='tight');fig.savefig(OUT/'figures'/(name+'.png'),dpi=600,bbox_inches='tight');plt.close(fig);captions.append(dict(figure=name,caption=caption));print('FIGURE',name,flush=True)
 fig,axes=plt.subplots(1,2,figsize=(7.2,3.4),layout='constrained')
 with av.open(str(ARTICLE/'01_particles.mp4')) as video:image=next(video.decode(video=0)).to_ndarray(format='gray')
 axes[0].imshow(image,cmap='gray');ds=xr.open_zarr(OUT/'velocity_fields/01_particles_expanded/openpiv/pairs.zarr');axes[0].scatter(ds.pixel_x,ds.pixel_y,s=1,c=colors['openpiv']);axes[0].set_title('a  Bodart: expanded native sampling');axes[0].set_xlabel('Source column (px)');axes[0].set_ylabel('Source row (px)')
 inventory=pd.read_parquet(OUT/'sources/washtreet/frame_inventory.parquet');image=tifffile.imread(ROOT/inventory[inventory.test==1].path.iloc[100]);image=np.rot90(image,-1);axes[1].imshow(image,cmap='gray',vmin=0,vmax=max(np.percentile(image,99.8),1))
 for label,(x,y,w,h) in cfg['washtreet']['rois'].items():axes[1].add_patch(Rectangle((5827-y-h,x),h,w,fill=False,lw=1.2,edgecolor='#D55E00',label=label));axes[1].text(5827-y-h,x,label,color='#D55E00',fontsize=7)
 axes[1].set_title('b  WASHTREET: three frozen ROIs');axes[1].set_xlabel('Rotated source image (px)');axes[1].set_ylabel('Rotated source image (px)')
 save(fig,'01_sources','Actual source images and frozen sampling areas. WASH display rotated clockwise and contrast-stretched for visibility; vector processing uses unrotated TIFF arrays. Rectangles are analysis domains, not verified water segmentation.')

 fig,axes=plt.subplots(2,2,figsize=(7.2,5.1),layout='constrained');base=pd.read_csv(OUT/'validation/bodart_source_parameter_baseline.csv')
 for j,case in enumerate(['01_particles','01_mesh']):
  z=np.load(OUT/'references/bodart_source_baseline'/(case+'.npz'));test=z['t_start']>=2;error=np.linalg.norm(z['prediction'][test]-z['reference'][test],axis=-1);mask=z['valid'][test];mean=np.divide(np.where(mask,error,0).sum(0),mask.sum(0),out=np.full(error.shape[1],np.nan),where=mask.sum(0)>0);artist=axes[0,j].scatter(*z['xy'].T,c=mean,s=12,cmap='viridis',vmin=0,vmax=.25);fig.colorbar(artist,ax=axes[0,j],label='Mean EPE (m/s)');axes[0,j].set(xlabel='World X (m)',ylabel='World Y (m)',title=f'{chr(97+j)}  {case}: source-parameter NCC');axes[0,j].set_aspect('equal')
 q=pd.read_csv(OUT/'uncertainty/quality_comparison.csv');q=q[q['mask']=='production_fixed_visual_rules']
 for j,case in enumerate(['01_particles','01_mesh']):
  values=[float(q[(q.sequence==case+'_expanded')&(q.method==m)].epe.iloc[0]) for m in ['openpiv','farneback']];values.append(float(base[(base.case==case)&(base.scope=='held_out_test')&(base.reference_alignment=='forward_i')].epe.iloc[0]));axes[1,j].bar(['OpenPIV','Farneback','Source NCC'],values,color=list(colors.values()));axes[1,j].set(ylabel='Held-out EPE (m/s)',title=f'{chr(99+j)}  Expanded support; different valid masks')
 save(fig,'02_bodart','Held-out times >=2s. Source Case1 NCC uses IA60, asymmetric search, coefficient>.85 and750points on a declared full-reference-domain grid with.01m border. Exact author grid coordinates are unavailable. Spatial grids and valid masks differ from expanded OpenPIV/Farneback; the v3 forward time convention remains conditional. Case2 coefficient/speed filters are not transferred to Case1.')

 fig,axes=plt.subplots(1,2,figsize=(7.2,3.4),layout='constrained');image=plt.imread(OUT/'calibration/washtreet/test4_cam1_numbered_controls_for_review.png');axes[0].imshow(image);axes[0].axis('off');axes[0].set_title('a  Same-condition Cam1 candidate controls')
 old=json.loads((OUT/'calibration/washtreet/cam2_refinement_audit.json').read_text(encoding='utf8'));new=json.loads((OUT/'calibration/washtreet/test4_cam1_control_hypothesis.json').read_text(encoding='utf8'));radial=json.loads((OUT/'calibration/washtreet/test4_radial_sensitivity.json').read_text(encoding='utf8'));axes[1].bar(['v0.1 Cam2','Cam2 refined','Test4 Cam1','Cam1 radial\nsensitivity'],[old['old_holdout_rmse_px'],old['new_holdout_rmse_px'],new['heldout_reprojection_rmse_px'],radial['heldout_rmse_px']],color=['.7','.6',colors['openpiv'],colors['farneback']]);axes[1].axhline(2,color='black',ls='--',label='Frozen gate: 2px');axes[1].set(ylabel='Held-out reprojection RMSE (px)',title='b  No geometry model passes');axes[1].tick_params(axis='x',labelsize=7);axes[1].legend(fontsize=7)
 save(fig,'03_geometry','Control hypotheses are editable and tied to the source numbered layout, with frozen held-out locations. Neither homography nor radial sensitivity passes the 2px internal gate. The single-photo radial model does not establish independently calibrated intrinsics. Cam2 Test3 is not used to certify Test4.')

 fig,axes=plt.subplots(2,2,figsize=(7.2,5.1),layout='constrained')
 for j,test in enumerate([1,4]):
  for roi,color in zip(cfg['washtreet']['rois'],['#0072B2','#D55E00','#009E73']):
   folder=OUT/'velocity_fields'/f'washtreet_test{test}_{roi}'/'openpiv';ds=xr.open_zarr(folder/'window_1s.zarr');speed=np.linalg.norm(ds.velocity.values,axis=-1);median=np.array([np.median(v[np.isfinite(v)]) if np.isfinite(v).any() else np.nan for v in speed]);axes[0,j].plot(ds.time,median,label=roi,color=color,lw=1)
   coverage=[]
   for length in cfg['windows_s']:
    a=xr.open_zarr(folder/f'window_{length:g}s.zarr').velocity.values;coverage.append(np.isfinite(a).all(-1).mean())
   axes[1,j].plot(cfg['windows_s'],coverage,'o-',label=roi,color=color,lw=1,ms=3)
  axes[0,j].set(title=f'{chr(97+j)}  Test{test}: OpenPIV 1s windows',xlabel='Time (s)',ylabel='Median retained speed (m/s)');axes[0,j].legend(fontsize=6);axes[1,j].set(xscale='log',ylim=(0,1),xlabel='Aggregation window (s)',ylabel='Retained vector fraction',title=f'{chr(99+j)}  At least 80% interval support')
 save(fig,'04_time_support','1500 frames at25Hz yield1499 adjacent intervals and59.96s measured support; nominal60s exposure is not fabricated as60s of pairs. Finite means require80% support over actual clipped windows. Gaps indicate abstention; retained-point speed does not represent all water.')

 fig,axes=plt.subplots(2,2,figsize=(7.2,5.2),layout='constrained');means=pd.read_csv(OUT/'validation/washtreet_author_mean_comparison.csv')
 for j,test in enumerate([1,4]):
  for method in ['openpiv','farneback']:
   for roi in cfg['washtreet']['rois']:
    z=np.load(OUT/'references'/f'washtreet_test{test}_{roi}_{method}_mean_reference.npz');mask=z['valid'];r=np.linalg.norm(z['reference'][mask],axis=-1);p=np.linalg.norm(z['prediction'][mask],axis=-1);axes[0,j].scatter(r,p,s=7,alpha=.65,c=colors[method],marker='o' if method=='openpiv' else 'x')
  axes[0,j].plot([0,.2],[0,.2],c='.4',ls='--',lw=.7);axes[0,j].set(xlabel='Author visual mean speed (m/s)',ylabel='New retained mean speed (m/s)',title=f'{chr(97+j)}  Test{test}: conditional source axes',xlim=(0,.2),ylim=(0,.2))
  sub=means[means.test==test];labels=[str(r.roi)+'\n'+str(r.method) for r in sub.itertuples()];axes[1,j].bar(np.arange(len(sub)),sub.roi_coverage,color=[colors[x] for x in sub.method]);axes[1,j].set_xticks(np.arange(len(sub)),labels,rotation=55,ha='right',fontsize=6);axes[1,j].set(ylim=(0,1.05),ylabel='60s retained area fraction',title=f'{chr(99+j)}  Coverage accompanies every error')
 save(fig,'05_author_mean','Published reference matrices are transposed and interpolated on their documented1mm grid with one-based centering. Absolute axis identity remains provisional. This compares visual means with different methods/support, not independent instantaneous physical truth. Empty OpenPIV subsets are not displayed as zero-error points.')

 fig,axes=plt.subplots(1,2,figsize=(7.2,3.5),layout='constrained')
 with h5py.File(OUT/'sources/liege/Dataset 2/Dataset 2/Config_BU.h5') as f:speed=np.array(f['BU/V'])
 image=axes[0].imshow(np.ma.masked_invalid(speed),origin='lower',cmap='viridis');fig.colorbar(image,ax=axes[0],label='Published surface speed (m/s)');axes[0].set(title='a  Liege BU: source visual mean',xlabel='Source matrix column',ylabel='Source matrix row')
 for method in ['openpiv','farneback']:
  z=np.load(OUT/'references/liege'/(method+'_mean_comparison.npz'));m=z['valid'];r=z['reference'][m];p=z['prediction'][m];axes[1].scatter(r[:,0],p[:,0],s=10,c=colors[method],label=method,alpha=.7)
 axes[1].plot([-.05,.4],[-.05,.4],c='.4',ls='--',lw=.8);axes[1].set(xlabel='Author mean u (m/s)',ylabel='New mean u (m/s)',title='b  Liege BU/P1/A1: one 55s subview');axes[1].legend(fontsize=7)
 save(fig,'06_external','Left reads source HDF5 combined steady visual mean, not a newly synchronized district field. Right compares newly computed single-view55s means to same-view author visual reference after source-axis swap and image-target verification of the actual pixel origin. 3.38px GRP holdout exceeds the2px internal gate; independent instrument truth and synchronous multi-view reconstruction are not claimed.')

 curve=pd.read_csv(OUT/'uncertainty/risk_coverage.csv');fig,axes=plt.subplots(1,2,figsize=(7.2,3.3),layout='constrained')
 for j,case in enumerate(['01_particles_expanded','01_mesh_expanded']):
  for method in ['openpiv','farneback']:
   sub=curve[(curve.sequence==case)&(curve.method==method)];axes[j].plot(sub.roi_coverage,sub.test_failure_risk,'o-',ms=3,lw=1,label=method,color=colors[method])
  axes[j].axhline(.1,color='.4',ls='--',lw=.7);axes[j].set(xlabel='Held-out retained ROI fraction',ylabel='Held-out fraction EPE >1px',ylim=(0,1),xlim=(0,1),title=f'{chr(97+j)}  {case}');axes[j].legend(fontsize=7)
 save(fig,'07_risk_coverage','Threshold candidates use development-only score quantiles; the test curves are evaluation, not threshold fitting. Mesh cases lack a threshold satisfying the development risk gate and explicitly abstain. Quality scores are empirical on one simulation, not calibrated confidence intervals or proven real-water risk predictors.')

 sparse=pd.read_csv(OUT/'reconstruction/sparse_metrics.csv');fig,axes=plt.subplots(1,2,figsize=(7.2,3.6),layout='constrained');methods=cfg['sparse']['methods']
 for axis,name,field in [(axes[0],'EPE conditional on predicted targets (m/s)','epe'),(axes[1],'Prediction coverage over held-out targets','roi_coverage')]:
  for index,(context,sub) in enumerate(sparse.groupby('context')):
   values=[sub[sub.method==m][field].mean() for m in methods];axis.plot(np.arange(len(methods)),values,'o-',ms=3,lw=.8,label=context)
  axis.set_xticks(np.arange(len(methods)),methods,rotation=50,ha='right',fontsize=7);axis.set_ylabel(name);axis.grid(axis='y',alpha=.2)
 axes[0].set_title('a  Separate reference and visual tasks');axes[1].set_title('b  Missing predictions remain missing');axes[1].set_ylim(0,1.05);axes[0].legend(fontsize=5,loc='upper left')
 save(fig,'08_sparse','All3360 trials use frozen masks, five seeds and development-only historical means. Values average across frozen rates/tasks/seeds without implying independent hydrodynamic replications. EPE is conditional on finite predictions and must be read with coverage. WASHTREET targets are visual holdouts, not independent physical truth; true road obstacle topology remains unverified.')
 table(OUT/'figures/captions.csv',captions)

if __name__=='__main__':run(yaml.safe_load((ROOT/'configs/pilot_v02.yaml').read_text(encoding='utf8')))
