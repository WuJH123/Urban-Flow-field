"""Python-only technical validation figures from actual stored results."""
from .common import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
import cv2,zipfile
import xarray as xr

def run():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'svg.fonttype':'none','pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False})
    contracts=[]
    def save(fig,n,claim,data,inputs):
        for i,ax in enumerate(fig.axes):
            if ax.get_label()!='<colorbar>':ax.text(-.12,1.04,chr(97+i),transform=ax.transAxes,weight='bold',fontsize=10)
        for ext in ['svg','pdf','png']:fig.savefig(OUT/'figures'/f'figure_{n:02}.{ext}',dpi=240,bbox_inches='tight')
        plt.close(fig);table(OUT/'figures'/f'figure_{n:02}_source_data.csv',data)
        contracts.append(dict(figure=n,conclusion=claim,backend='Python matplotlib',formats=['SVG','PDF','PNG'],input_hashes={str(p.relative_to(OUT)):sha(p) for p in inputs if p.exists()},integrity='Measured/generated arrays only; rejected/conditional results labelled; no invented curve; method supports explicit'))
    # 1: Actual sources and task interfaces.
    s=pd.read_parquet(OUT/'metadata/source_file_inventory.parquet');f=pd.read_parquet(OUT/'field/field_event_registry.parquet');h=json.loads((OUT/'validation/manual_reference_independent_verification.json').read_text(encoding='utf8'))['summary'];m=pd.read_csv(OUT/'motion/motion_baseline_metrics_klt.csv');hyd=pd.read_csv(OUT/'transient/hydro_scenario_registry.csv')
    fig,axs=plt.subplots(1,2,figsize=(7.1,2.9),layout='constrained');counts=[len(f),h['accepted_unique_material_tracks'],m.case.nunique(),3,168];names=['Real flood\nacquisitions','Human-reviewed\ntracks','Kinematic\ncamera cases','Transient hydro\ncases','Reconstruction\ntrials'];axs[0].barh(names,counts,color='#7696af');axs[0].set_xscale('log');axs[0].set_xlabel('Count (different units; not independent scenarios)');axs[0].invert_yaxis()
    text='REAL FIELD → source-linked conditional estimates\n\nREAL LAB → reviewed visual tracks (B)\n\n3D KINEMATIC → controlled motion tasks A/B\n\nANUGA → S02 visual render → path task C\n\nNo real dashcam / moving urban-camera truth';axs[1].text(.03,.94,text,va='top',transform=axs[1].transAxes,linespacing=1.6);axs[1].axis('off');save(fig,1,'Actual heterogeneous sources provide distinct evidence, not interchangeable truth',[dict(product=a,count=b) for a,b in zip(names,counts)],[OUT/'metadata/source_file_inventory.parquet'])
    # 2: Water-only local crop, no people/vehicles/plates in redistributed preview.
    fig,axs=plt.subplots(1,3,figsize=(7.1,2.7),layout='constrained');archive=OUT/'sources/field/cldrivon_132139.lspiv.zip'
    with zipfile.ZipFile(archive) as z:
        member=sorted(n for n in z.namelist() if n.startswith('img_pgm/') and n.endswith('.png') and z.getinfo(n).file_size>0)[0];im=cv2.imdecode(np.frombuffer(z.read(member),np.uint8),0);axs[0].imshow(im[700:1000,700:1300],cmap='gray');axs[0].set_title('Real flood: water-only crop\n17 Oct 2024, source clock 13:21:39');axs[0].set_xlabel('Crop x (px)');axs[0].set_ylabel('Crop y (px)')
    for project,color in [('cldrivon_132139','#4878a8'),('cldrivon_134526','#c88747')]:
        z=np.load(OUT/'field'/project/'field_reference_arrays.npz');v=z['prediction_source_statistic'];valid=np.isfinite(v).all(-1);xy=z['world_xy'];axs[1].quiver(xy[valid,0],xy[valid,1],v[valid,0],v[valid,1],color=color,angles='xy',scale_units='xy',scale=3,width=.006,label=project[-6:])
    axs[1].set_xlabel('Source survey X (m)');axs[1].set_ylabel('Source survey Y (m)');axs[1].set_title('Conditional source-plane\nestimates');axs[1].legend(fontsize=6)
    axs[2].barh(f.project.str.replace('cldrivon_','Cl ').str.replace('republique_','Rep '),f.mean_reference_epe_m_s,color='#8ca2b5');axs[2].set_xscale('log');axs[2].set_xlabel('Difference from source statistic (m/s)');axs[2].set_title('Visual reference B\nAccuracy unverified');save(fig,2,'Genuine city flood observations exist but source-method mismatch remains substantial',f,[OUT/'field/field_event_registry.parquet',archive])
    # 3: Existing human-reviewed figure, generated and independently checked.
    from .verify_manual import verify,report_and_figure
    report_and_figure(verify())
    import shutil
    for ext in ['svg','pdf','png']:shutil.copy2(OUT/'figures'/f'human_trajectory_validation.{ext}',OUT/'figures'/f'figure_03.{ext}')
    shutil.copy2(OUT/'figures/human_trajectory_validation_source_data.csv',OUT/'figures/figure_03_source_data.csv');contracts.append(dict(figure=3,conclusion='Actual human-reviewed short visual references are limited in time/space',backend='Python matplotlib',input='manual_reference_figure_contract.json'))
    # 4: Compensation improves some moving cases but fails moving static water.
    fig,axs=plt.subplots(1,2,figsize=(7.1,3),layout='constrained');cases=['M02','M04','M05','M06','M07_TRANSLATION_HOLDOUT','M08_TURN_HOLDOUT'];x=np.arange(len(cases))
    for j,(mode,color) in enumerate([('UNCOMPENSATED','#b7bec5'),('ORACLE_POSE','#7599ad'),('AUTO_MAP_POSE','#c88747')]):
        values=m[(m['mode']==mode)].set_index('case').loc[cases].common_epe_m_s;axs[0].bar(x+(j-1)*.23,values,width=.23,color=color,label=mode.replace('_',' '))
    axs[0].set_xticks(x,['M02\nStill','M04','M05','M06','M07\nHeld','M08\nHeld']);axs[0].set_ylabel('Common-support EPE (m/s)');axs[0].legend(fontsize=5);axs[0].set_title('KLT / PnP: known initial metric map')
    im=cv2.imdecode(np.fromfile(OUT/'motion/M07_TRANSLATION_HOLDOUT/first_frame.png',np.uint8),1);axs[1].imshow(cv2.cvtColor(im,cv2.COLOR_BGR2RGB));axs[1].set_title('Genuine 3D rendered camera reference\nNot a real urban driving camera');axs[1].axis('off');save(fig,4,'Automatic compensation is condition dependent; oracle pose and image estimation are distinct',m,[OUT/'motion/motion_baseline_metrics_klt.csv'])
    # 5: Actual transient numerical evolution and refinement sensitivity.
    z=np.load(OUT/'transient/S02_dx0.4_dt0.2_dry1mm_boundaryfix.npz');v=z['values'];xy=z['xy'];time=z['times'];area=z['area'];wet=v[:,:,0]>.001
    fig,axs=plt.subplots(2,2,figsize=(7.1,4.7),layout='constrained');axs[0,0].plot(time,z['mass_balance'][:,1],color='#4878a8');axs[0,0].set(xlabel='Time (s)',ylabel='Stored water volume (m³)',title='S02 transient prototype')
    axs[0,1].plot(time,np.sum(wet*area,axis=1),color='#789f8d');axs[0,1].set(xlabel='Time (s)',ylabel='Wet area (m²)',title='Numerical wet mask: h > 1 mm')
    for ax,values,label,cmap in [(axs[1,0],v[40,:,0],'Depth at 8 s (m)','Blues'),(axs[1,1],np.linalg.norm(v[40,:,2:4],axis=-1),'Depth-averaged speed at 8 s (m/s)','viridis')]:
        a=ax.scatter(xy[:,0],xy[:,1],c=values,s=9,cmap=cmap);fig.colorbar(a,ax=ax,label=label);ax.set(xlabel='X (m)',ylabel='Y (m)');ax.set_aspect('equal')
    save(fig,5,'Transient prototype is actually solved; numerical fields do not constitute experiment validation',[dict(t_s=t,volume_m3=vol,wet_area_m2=float(w@area)) for t,vol,w in zip(time,z['mass_balance'][:,1],wet)],[OUT/'transient/S02_dx0.4_dt0.2_dry1mm_boundaryfix.npz'])
    # 6: Same hydraulic source, three actual cameras, reference counterfactuals.
    fig,axs=plt.subplots(2,3,figsize=(7.1,4.5),layout='constrained');source=[]
    for j,camera in enumerate(['FIXED','FORWARD','TURN']):
        p=OUT/'transient/coupled_rk2'/camera;im=cv2.imdecode(np.fromfile(p/'diagnostic_25.png',np.uint8),1);axs[0,j].imshow(cv2.cvtColor(im,cv2.COLOR_BGR2RGB));axs[0,j].set_title(camera+' at 10 s');axs[0,j].axis('off');ref=np.load(p/'reference.npz');ok=ref['pair_valid'][25];a=np.linalg.norm(ref['apparent_displacement'][25,ok],axis=-1);b=np.linalg.norm(ref['material_displacement_px'][25,ok],axis=-1);axs[1,j].scatter(b,a,s=2,alpha=.25,color='#4878a8');axs[1,j].set(xlabel='Fixed-view material motion (px)',ylabel='Apparent motion (px)',title='Actual visible pairs; Δt = 0.4 s');source.extend(dict(camera=camera,material_px=x,apparent_px=y) for x,y in zip(b,a))
    save(fig,6,'Same S02 hydro drives distinct 3D camera views; counterfactual vectors are not naively additive',source,[OUT/'transient/coupled_rk2'/c/'reference.npz' for c in ['FIXED','FORWARD','TURN']])
    # 7: Actual inputs, heldout errors and model-versus-observation comparison.
    r=xr.open_zarr(OUT/'reconstruction/reconstruction_predictions.zarr');inputs=np.load(OUT/'reconstruction/B_IMAGE_ESTIMATED_R03_ASYNC_PATHS_inputs.npz');ref=np.load(OUT/'reconstruction/B_IMAGE_ESTIMATED_R03_ASYNC_PATHS_reference.npz');g=pd.read_csv(OUT/'reconstruction/causal_offline_comparison.csv');gg=g[(g.input_type=='B_IMAGE_ESTIMATED')&(g['mode']=='CAUSAL')];fig,axs=plt.subplots(2,2,figsize=(7.1,4.8),layout='constrained')
    axs[0,0].imshow(inputs['observed_mask'].T,origin='lower',aspect='auto',interpolation='nearest',extent=[0,20,0,len(inputs['xy'])],cmap='Blues');axs[0,0].set(xlabel='Interval end / available time (s)',ylabel='Evaluation node index',title='Alternating FORWARD / TURN inputs')
    pred=r.prediction.sel(trial='B_IMAGE_ESTIMATED_R03_ASYNC_PATHS_CAUSAL_background_update').values;k=25;mask=ref['test_mask'][k]&np.isfinite(pred[k]).all(-1);err=np.linalg.norm(pred[k]-ref['target'][k],axis=-1);p=axs[0,1].scatter(inputs['xy'][mask,0],inputs['xy'][mask,1],c=err[mask],s=15,vmin=0,vmax=.4,cmap='magma');fig.colorbar(p,ax=axs[0,1],label='Heldout EPE (m/s)');axs[0,1].set(xlabel='X (m)',ylabel='Y (m)',title='Image + perturbed background, 10.4 s')
    xx=np.arange(len(gg))
    for j,(col,label,color) in enumerate([('background_epe_m_s','Independent model','#7696af'),('spatial_idw_epe_m_s','Image + spatial IDW','#b8bec4'),('visual_model_update_epe_m_s','Image + model update','#c88747')]):axs[1,0].bar(xx+(j-1)*.25,gg[col],width=.25,label=label,color=color)
    axs[1,0].set_xticks(xx,['Random','Path','Async','h≤.08','h≤.15','h≤.25'],rotation=30);axs[1,0].set_ylabel('Same-support EPE (m/s)');axs[1,0].legend(fontsize=5);axs[1,0].set_title('Image observations worsen model baseline')
    paths=pd.read_csv(OUT/'reconstruction/trajectory_sampling_registry.csv')
    for name,group in paths.groupby('camera_trajectory_id'):axs[1,1].plot(group.camera_x_m,group.camera_y_m,label=name)
    axs[1,1].add_patch(plt.Rectangle((5,1.5),2,1,color='gray'));axs[1,1].set(xlabel='Camera X (m)',ylabel='Camera Y (m)',title='Actual 3D trajectory ground projections');axs[1,1].legend(fontsize=6)
    save(fig,7,'Actual image observations beat simple spatial interpolation but do not improve the background model',gg,[OUT/'reconstruction/causal_offline_comparison.csv',OUT/'reconstruction/B_IMAGE_ESTIMATED_R03_ASYNC_PATHS_inputs.npz'])
    # 8: Continuous risk and explicit certified usage, not a uniform score.
    risk=pd.read_csv(OUT/'quality/risk_coverage_curves.csv');cert=pd.read_csv(OUT/'metadata/product_level_certification.csv');fig,axs=plt.subplots(1,2,figsize=(7.1,3.2),layout='constrained')
    for case in ['M02','M05','M07_TRANSLATION_HOLDOUT','M08_TURN_HOLDOUT']:
        rr=risk[risk.source==case];axs[0].plot(rr.fraction,rr.epe_m_s,'o-',ms=3,label=case.replace('_TRANSLATION_HOLDOUT','').replace('_TURN_HOLDOUT',''))
    axs[0].set(xlabel='Retained fraction',ylabel='Controlled synthetic EPE (m/s)',title='Oracle pixel-error risk diagnostic\nNot a deployable real-domain confidence');axs[0].legend(fontsize=6)
    rows=[('Real field','Q / conditional V1'),('Human visual tracks','V1 / shared calibration'),('3D synthetic reference','V2 / generative scope'),('Numerical hydro','V2 / numerical scope'),('Async reconstruction','R / heldout evaluation'),('Real moving city camera','NOT INCLUDED'),('Dense instrument truth','NOT ESTABLISHED')];axs[1].axis('off');tab=axs[1].table(cellText=rows,colLabels=['Product','Evidence / scope'],loc='center',cellLoc='left',colWidths=[.53,.47]);tab.auto_set_font_size(False);tab.set_fontsize(6);tab.scale(1,1.5);axs[1].set_title('Product-specific certification')
    save(fig,8,'Quality and intended use are separate from source classes and numerical coverage',risk,[OUT/'quality/risk_coverage_curves.csv',OUT/'metadata/product_level_certification.csv'])
    dump(OUT/'figures/figure_contracts.json',contracts)
    print('ACTUAL_FIGURES',len(contracts),'SVG/PDF/PNG plus source tables',flush=True)

if __name__=='__main__':run()
