from .common import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm

COLORS=['#4c78a8','#f2a65a','#79a896','#a885b5','#cc6b6b']
def save(fig,n):
    fig.savefig(OUT/f'figures/Figure_{n}.png',dpi=300,bbox_inches='tight');fig.savefig(OUT/f'figures/Figure_{n}.svg',bbox_inches='tight');fig.savefig(OUT/f'figures/Figure_{n}.pdf',bbox_inches='tight');plt.close(fig)

def run():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42,'legend.frameon':False})
    contracts=[dict(figure=i,claim=s,export='English; SVG/PDF/PNG; source tables; 180mm width',review_risk=r) for i,s,r in [(1,'Sources have different independent units and reference types','do not equate visual with instrument reference'),(2,'Tweed disagreement varies across surveys and processing conditions','width pairing uncertain; 10min acquisition mismatch'),(3,'Coverage alone does not establish velocity accuracy','historically exposed synthetic regression; visual STIV has limited time support'),(4,'Instrument h/Q test actual experimental geometries','surface speed is not a depth-average validation'),(5,'Moving-camera compensation has condition-dependent failure modes','synthetic map/initial segmentation; no real mobile ground truth'),(6,'Image-derived updates must outperform the unaltered background','negative gains retained; two independent numerical histories only'),(7,'Known-noise oracle capacity does not certify operational image gains','post-primary-test mechanistic diagnostics, not blind success')]]
    dump(OUT/'figures/figure_contracts.json',contracts)
    dump(OUT/'figures/source_table_map.json',{'Figure1':['data_registry/source_evidence_registry.csv'],'Figure2':['tables/tweed_survey_metrics.csv','tables/tweed_grouped_statistics.csv'],'Figure3':['tables/risk_coverage.csv','tables/vgc_visual_metrics.csv'],'Figure4':['tables/liege_selected_holdout_metrics.csv','data_processed/bfh_model_reference_pairs.parquet'],'Figure5':['tables/mobile_pose_common_support.csv','experiments/fusion/CEUS_H06_ALL_target.npz','experiments/fusion/CEUS_H06_ALL_predictions.npz'],'Figure6':['tables/fusion_metrics.csv'],'Figure7':['tables/mobile_capacity_metrics.csv','tables/mode_comparison.csv','tables/asynchronous_support_ablation.csv']})
    fig,ax=plt.subplots(figsize=(7.1,3.5),layout='constrained');ax.axis('off');cells=[['Tweed','5 surveys / 50 meter positions','Near-surface meter; assumed width pairing'],['VGC + IVyTools','8 shared videos, one source family','Discharge instruments / external visual STIV'],['Liège','8 urban layouts','Instrument depths and discharges; visual mean speed'],['BFHGO3','15 hydrographs; 3 modeled cases','Ensemble instrument h/Q; surface PIV separate'],['Fagour','65 vertical profiles / 5 sections','Conditional top extrapolation and integration'],['Rive real / inherited','6 videos; 31,405 V1 / 79,919 Q','Conditional source observations / rejected geometry'],['Rive / new controls','2 new numerical histories; 32 clips','Geographic simulation and rendered motion'],['Bodart','Existing particle and mesh cases','Dense numerical reference; historical regression']];tb=ax.table(cellText=cells,colLabels=['Source','Independent support','Evidence boundary'],loc='center',cellLoc='left',colWidths=[.18,.32,.5]);tb.auto_set_font_size(False);tb.set_fontsize(7);tb.scale(1,2.15);ax.set_title('Evidence hierarchy and independent sampling units',loc='left');save(fig,1);table(OUT/'figures/Figure_1_source_data.csv',[dict(zip(['source','support','boundary'],c)) for c in cells])
    d=pd.read_csv(OUT/'tables/tweed_survey_metrics.csv');g=pd.read_csv(OUT/'tables/tweed_grouped_statistics.csv');fig,axs=plt.subplots(1,2,figsize=(7.1,3.1),layout='constrained')
    for k,(name,s) in enumerate(d.groupby('software')):
        a=s.groupby('survey').MAE_m_s.mean();axs[0].plot(a.index,a.values,'o-',label=name,color=COLORS[k])
    axs[0].set(xlabel='Independent survey',ylabel='Mean group MAE (m/s)',title='a  Author paired visual estimates');axs[0].legend(fontsize=7)
    for k,row in enumerate(g.itertuples()):axs[1].errorbar(row.paired_MAE_reduction_m_s,k,xerr=[[row.paired_MAE_reduction_m_s-row.group_bootstrap_p025],[row.group_bootstrap_p975-row.paired_MAE_reduction_m_s]],fmt='o',color=COLORS[k%3],capsize=2)
    axs[1].set_yticks(range(len(g)),[f'{r.software} / {r.condition.replace("oblique_","O-").replace("nadir_scale","nadir")}' for r in g.itertuples()],fontsize=6);axs[1].axvline(0,color='.5',lw=.7);axs[1].set(xlabel='LOSO MAE reduction (m/s)',title='b  Survey bootstrap; 4–5 groups');save(fig,2)
    r=pd.read_csv(OUT/'tables/risk_coverage.csv');v=pd.read_csv(OUT/'tables/vgc_visual_metrics.csv');fig,axs=plt.subplots(1,2,figsize=(7.1,2.8),layout='constrained')
    for k,(name,s) in enumerate(r[r.scene=='particles'].groupby('algorithm')):axs[0].plot(s.coverage_of_reference,s.EPE_m_s,'o-',label=name,color=COLORS[k])
    axs[0].set(xlabel='Coverage of historical reference domain',ylabel='EPE (m/s)',title='a  Bodart particle regression');axs[0].legend(fontsize=7)
    for k,(name,s) in enumerate(v.groupby('algorithm')):axs[1].plot(s.video,s.MAE_m_s,'o-',label=name,color=COLORS[k])
    axs[1].set(xlabel='VGC video',ylabel='Magnitude MAE against STIV (m/s)',title='b  External visual agreement only',xticks=[2,4]);axs[1].legend(fontsize=7);save(fig,3)
    fig,axs=plt.subplots(2,2,figsize=(7.1,5.0),layout='constrained');d=pd.read_csv(OUT/'tables/liege_selected_holdout_metrics.csv')
    for ax,unit,title in zip(axs[0],['m','m3/s'],['a  Liège inlet depths','b  Liège outlet discharges']):
        s=d[(d.unit==unit)&(d.split=='layout_holdout')];ax.scatter(s.reference,s.predicted,s=14,c=COLORS[0]);lo=min(s.reference.min(),s.predicted.min());hi=max(s.reference.max(),s.predicted.max());ax.plot([lo,hi],[lo,hi],color='.5',lw=.7);ax.set(xlabel=f'Instrument ({unit})',ylabel=f'Model ({unit})',title=title)
    bf=pd.read_parquet(OUT/'data_processed/bfh_model_reference_pairs.parquet')
    for ax,case in zip(axs[1],['BFH_Phi50_HSLS','BFH_Phi100_HLLL']):
        s=bf[(bf.case==case)&(bf.quantity=='PRS')];ax.plot(s.time_s,s.reference,label='Instrument',color='.25');ax.plot(s.time_s,s.predicted,label='Model',color=COLORS[0]);ax.set(xlabel='Source-relative time (s)',ylabel='Depth (m)',title=case.replace('BFH_',''));ax.legend(fontsize=6)
    save(fig,4)
    d=pd.read_csv(OUT/'tables/mobile_pose_common_support.csv');fig,axs=plt.subplots(1,2,figsize=(7.1,3),layout='constrained')
    for k,(mode,s) in enumerate(d.groupby('mode')):
        a=s.groupby('path').clip_mean_common_EPE_m_s.mean();axs[0].plot(range(len(a)),a.values,'o-',label=mode,color=COLORS[k]);axs[0].set_xticks(range(len(a)),a.index,rotation=20)
    axs[0].set(ylabel='Mean clip common-support EPE (m/s)',title='a  Rendered-image camera controls');axs[0].legend(fontsize=6)
    z=load(OUT/'experiments/fusion/CEUS_H06_ALL_target.npz');pred=load(OUT/'experiments/fusion/CEUS_H06_ALL_predictions.npz');i=np.argmin(abs(z['times']-80));e=np.linalg.norm(pred['topology_fusion'][i]-z['target'][i],axis=-1);sc=axs[1].scatter(z['xy'][:,0],z['xy'][:,1],c=e,s=16,cmap='magma',vmin=0,vmax=np.quantile(e,.95));axs[1].set(xlabel='Local x (m)',ylabel='Local y (m)',title='b  H06 map-assisted proxy, t = 80 s',aspect='equal');fig.colorbar(sc,ax=axs[1],label='EPE (m/s)');save(fig,5)
    d=pd.read_csv(OUT/'tables/fusion_metrics.csv');fig,axs=plt.subplots(1,2,figsize=(7.1,3.3),layout='constrained');s=d[d.mechanism=='ALL'];methods=s.method.unique()
    for k,(case,g) in enumerate(s.groupby('case')):
        values=g.set_index('method').reindex(methods);axs[0].plot(values.EPE_m_s,np.arange(len(methods))+.08*k,'o-',label=case,color=COLORS[k]);a=g[g.method.isin(['topology_fusion','no_reliability','no_time_support','no_topology'])];axs[1].plot(a.gain_fraction*100,range(len(a)),'o-',label=case,color=COLORS[k]);axs[1].set_yticks(range(len(a)),a.method.str.replace('_',' '),fontsize=7)
    axs[0].set_yticks(range(len(methods)),[m.replace('_',' ') for m in methods],fontsize=7);axs[0].set(xlabel='EPE (m/s)',title='a  Actual image-observation inputs');axs[0].legend(fontsize=7);axs[1].axvline(0,color='.5',lw=.7);axs[1].set(xlabel='Gain over background (%)',title='b  Small changes, including losses');save(fig,6)
    d=pd.read_csv(OUT/'tables/mobile_capacity_metrics.csv');fig,aa=plt.subplots(2,2,figsize=(7.1,5.3),layout='constrained');axs=aa[0]
    for k,(case,g) in enumerate(d[d.method=='topology_fusion'].groupby('case')):
        a=g[g.variant.isin(['ACCURATE','BASE','NOISY'])].sort_values('noise_sd_m_s');axs[0].plot(a.noise_sd_m_s,a.gain_fraction*100,'o-',label=case,color=COLORS[k]);a=g[g.variant.isin(['FIXED','REVISIT','ASYNC','BASE'])];axs[1].plot(a.variant,a.gain_fraction*100,'o-',label=case,color=COLORS[k])
    axs[0].set(xlabel='Known synthetic noise SD (m/s)',ylabel='Gain over background (%)',title='a  Oracle operator capacity');axs[0].legend(fontsize=7);axs[1].set(ylabel='Gain over background (%)',title='b  Footprints and revisits; oracle control');axs[1].tick_params(axis='x',rotation=20)
    md=pd.read_csv(OUT/'tables/mode_comparison.csv');tm=pd.read_csv(OUT/'tables/asynchronous_support_ablation.csv')
    modes=['MAP_ASSISTED','OPERATIONAL_PROXY_RENDER_ONLY','ORACLE_OPERATOR_CAPACITY']
    for k,(case,g) in enumerate(md.groupby('case')):
        v=g.set_index('mode').reindex(modes);aa[1,0].plot(range(3),v.gain_fraction*100,'o-',label=case,color=COLORS[k])
    aa[1,0].set_xticks(range(3),['Map-assisted','Image-mask proxy','Oracle capacity'],rotation=15,fontsize=6);aa[1,0].axhline(0,color='.5',lw=.6);aa[1,0].set(ylabel='Gain over background (%)',title='c  Mode-specific inputs; same targets')
    for k,(case,g) in enumerate(tm.groupby('case')):aa[1,1].plot(range(len(g)),g.gain_fraction*100,'o-',label=case,color=COLORS[k])
    aa[1,1].set_xticks(range(3),['True interval','Time snapping','Synchronous collapse'],rotation=15,fontsize=6);aa[1,1].set(ylabel='Gain over background (%)',title='d  Timing ablation; oracle control');save(fig,7)
    print('FIGURES 7 x SVG/PDF/PNG',flush=True)
if __name__=='__main__':run()
