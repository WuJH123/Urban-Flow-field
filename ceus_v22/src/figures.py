from .common import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
COL=['#64788f','#cc8a67','#5d9e91','#a18bb9']
def run():
 init();plt.rcParams.update({'font.size':8,'font.family':'DejaVu Sans','svg.fonttype':'none','pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.prop_cycle':matplotlib.cycler(color=COL)})
 sources=[]
 def save(fig,n,title,paths,claim):
  fig.suptitle(title,fontweight='bold',fontsize=11);fig.tight_layout(rect=[0,0,1,.93])
  for ext in ['png','svg','pdf']:fig.savefig(OUT/f'figures/Figure_{n}.{ext}',dpi=220,bbox_inches='tight')
  plt.close(fig);sources.append(dict(figure=n,source_tables=';'.join(paths),conclusion=claim,backend='Python matplotlib',statistics='descriptive grouped results; designs are not independent floods'))
  for p in paths:
   target=OUT/f'figures/source_data/Figure_{n}';target.mkdir(parents=True,exist_ok=True)
   if (OUT/p).suffix=='.csv':pd.read_csv(OUT/p).to_csv(target/Path(p).name,index=False)
 fig,axs=plt.subplots(1,3,figsize=(10,3.3))
 for ax,title,text in zip(axs,['Physical evidence','Predictive use','Geospatial mechanism'],['Full source-supported laboratory means\nMissing forcing explicitly bracketed\nCE included / excluded\nSurface mapping sensitivity','Background ensemble + observed quality\nNo held-out velocity / wetness input\nValue = predicted MSE reduction\nSafe acceptance remains unsupported','Crossed hydrographs × error types\nMatched attempts and retained vectors\nSame-support age intervention\nTwo new frozen-test histories']):
  ax.axis('off');ax.text(.05,.87,title,fontweight='bold',fontsize=10);ax.text(.05,.65,text,va='top',linespacing=1.8);ax.text(.05,.08,'Scientific claim is narrower than code completion',fontsize=7)
 save(fig,1,'Evidence chain and the boundary of predictive observation value',['tables/predictive_value_summary.csv'],'Ranking, calibration and safe acceptance require separate evidence.')
 fig,axs=plt.subplots(1,3,figsize=(10,3.3))
 for ax,name in zip(axs[:2],['CO','CE']):
  z=load(OUT/f'experiments/real/legacy_liege/{name}_spatial_block_unit.npz');xy=z['xy'];ax.scatter(xy[:,0],xy[:,1],c=np.linalg.norm(z['reference'],axis=1),s=6,cmap='viridis',vmin=0,vmax=.3);ax.scatter(xy[z['observation_ids'],0],xy[z['observation_ids'],1],s=10,marker='x',c='black');ax.set(title=name+(' (source extent unresolved)' if name=='CE' else ' laboratory source mean'),xlabel='Paper x (m)',ylabel='Paper y (m)',aspect='equal')
 d=pd.read_csv(OUT/'tables/bfh_forcing_support.csv');axs[2].bar(d.phi.astype(str),d.velocity_end-d.inflow_start,label='Velocity-supported span');axs[2].bar(d.phi.astype(str),d.inflow_end-d.inflow_start,alpha=.65,label='Recorded Qin span');axs[2].set(xlabel='BFH storage configuration',ylabel='Support duration (s)',title='Missing inflow tail is not measured zero');axs[2].legend(fontsize=6)
 save(fig,2,'Experimental support is explicit, including unresolved source limits',['tables/bfh_forcing_support.csv','tables/source_PIV_support_audit.csv'],'Source availability and geometry constraints remain visible.')
 fig,axs=plt.subplots(1,2,figsize=(9,3.8));d=pd.read_csv(OUT/'tables/surface_conversion_robustness.csv');d=d[(d.task=='spatial_block')&(d.method=='topology_fusion')]
 for flag,g in d.groupby('exclude_CE'):axs[0].plot(g.alpha_case,g.mean_gain*100,'o-',label='Exclude CE' if flag else 'Include CE')
 axs[0].set(ylabel='Mean gain (%)',title='Seven/six fusion-held-out layouts');axs[0].tick_params(axis='x',rotation=25,labelsize=6);axs[0].legend(fontsize=7)
 d=pd.read_csv(OUT/'tables/bfh_full_support.csv');d=d[(d.alpha_case=='unit')&(d.anchor_s==0)&(d.method=='topology_fusion')&(d.stage=='full')]
 for (tail,mode),g in d.groupby(['tail','mode']):axs[1].plot(g.case+' L'+g.location.astype(str),g.gain*100,'o-',label=tail+' / '+mode,ms=3)
 axs[1].set(ylabel='Full-source-support gain (%)',title='Actual local scalar PIV targets');axs[1].tick_params(axis='x',rotation=30,labelsize=6);axs[1].legend(fontsize=6)
 for ax in axs:ax.axhline(0,color='grey',lw=.7)
 save(fig,3,'Real experimental information remains conditional on physical support',['tables/surface_conversion_robustness.csv','tables/bfh_full_support.csv'],'No single time block or conversion scenario stands for all experiments.')
 fig,axs=plt.subplots(1,2,figsize=(9,3.7));d=pd.read_csv(OUT/'tables/shared_bias_identifiability.csv');d=d[d.case.isin(['B','C','D'])]
 for name,g in d.groupby('method'):axs[0].plot(g.case,g.signal_retention,'o-',label=name)
 axs[0].axhline(1,c='grey',ls='--',lw=.7);axs[0].set(ylabel='Projection onto true state increment',title='Signal retention under shared-error models');axs[0].legend(fontsize=6)
 d=pd.read_csv(OUT/'tables/visual_frontend_comparison.csv');d=d[d['mode'].str.startswith('ESTIMATED')]
 for name,g in d.groupby('mode'):axs[1].plot(g.history,g.common_EPE,'o-',label=name.replace('ESTIMATED_POSE_',''))
 axs[1].set(ylabel='Common-support EPE (m/s)',title='Same estimated pose across image frontends');axs[1].legend(fontsize=6)
 save(fig,4,'Measurement bias and true state increments remain partly confounded',['tables/shared_bias_identifiability.csv','tables/visual_frontend_comparison.csv'],'Multiple image frontends do not remove geometric uncertainty or rank deficiency.')
 fig,gridaxs=plt.subplots(2,2,figsize=(9,6));axs=gridaxs.ravel();s=pd.read_csv(OUT/'tables/predictive_value_summary.csv')
 for ax,file,title in zip(axs[:2],['lab_predictive_observation_value.csv','final_independent_validation.csv'],['Laboratory holdout, exclude CO and CE','Two frozen-test numerical histories']):
  g=pd.read_csv(OUT/'tables'/file);g=g[(g.method=='V2')&~g.history.isin(['CO','CE'])];ax.scatter(g.predicted_value_m2_s2,g.realized_value_m2_s2,s=9,alpha=.6);lo=min(0,g.predicted_value_m2_s2.min());hi=g.predicted_value_m2_s2.max();ax.plot([lo,hi],[lo,hi],c='grey',ls='--',lw=.7);ax.axhline(0,c='grey',lw=.7);ax.set(xlabel='Predicted MSE reduction (m²/s²)',ylabel='Realized MSE reduction (m²/s²)',title=title);ax.ticklabel_format(style='sci',axis='both',scilimits=(0,0))
 for scope,marker in [('real_lab_holdout_noCE','o'),('frozen_independent','s')]:
  g=s[s.scope==scope];axs[2].plot(g.method,g.rank_correlation,marker+'-',label='Laboratory' if scope.startswith('real') else 'New histories')
 axs[2].set(ylim=(-.1,1),ylabel='Spearman rank correlation',title='Standard V1 remains a strong comparator');axs[2].legend(fontsize=7)
 g=s[s.scope.isin(['real_lab_holdout_noCE','frozen_independent'])& (s.method=='V2')];x=np.arange(len(g));axs[3].bar(x-.17,g.sign_accuracy,width=.34,label='Raw accuracy');axs[3].bar(x+.17,g.balanced_sign_accuracy,width=.34,label='Balanced accuracy');axs[3].set_xticks(x,['Real laboratory','Numerical holdout'],rotation=15);axs[3].set(ylim=(0,1.05),ylabel='Sign classification score',title='Class imbalance can mimic reliability');axs[3].axhline(.5,c='grey',ls='--',lw=.7);axs[3].legend(fontsize=6)
 save(fig,5,'Truth-free rankings do not establish safe observation acceptance',['tables/predictive_value_summary.csv','tables/observation_value_calibration.csv'],'V2 does not reliably identify detrimental real-reference updates or exceed V1 ranking.')
 fig,axs=plt.subplots(1,2,figsize=(9,3.7));d=pd.read_csv(OUT/'tables/paired_mobile_static_effects.csv');d=d[(d.method=='V2')&(d.budget=='effective')&(d.quality=='ideal')];p=d.groupby(['history','kind']).moving_minus_fixed_gain.mean().unstack();sc=axs[0].imshow(p.to_numpy()*100,cmap='RdBu_r',vmin=-8,vmax=8,aspect='auto');axs[0].set_xticks(range(len(p.columns)),p.columns,rotation=25);axs[0].set_yticks(range(len(p.index)),p.index);axs[0].set_title('Moving minus fixed gain: crossed errors');fig.colorbar(sc,ax=axs[0],label='Percentage points')
 d=pd.read_csv(OUT/'tables/observation_age_response.csv');d=d[(d.method=='V2')&(d.target_time_s==120)&(d.strategy=='moving')]
 for h,g in d.groupby('history'):axs[1].plot(g.age_s,g.gain*100,'o-',label=h)
 axs[1].set(xlabel='Measurement age (s)',ylabel='Gain at target t = 120 s (%)',title='Same locations, count and ideal quality');axs[1].legend(fontsize=7);axs[1].axhline(0,c='grey',lw=.7)
 save(fig,6,'Background errors and observation age both alter sensing value',['tables/paired_mobile_static_effects.csv','tables/observation_age_response.csv'],'Hydrograph shape alone cannot explain fixed/mobile ranking reversals.')
 fig,axs=plt.subplots(1,3,figsize=(10,3.5));g=pd.read_csv(OUT/'tables/grid_robustness_paired_metrics.csv');g=g[g.method=='V2']
 for ax,h in zip(axs[:2],['H08','H09']):
  q=g[g.history==h];ax.plot(q.dx,q.fixed_EPE,'o-',label='Fixed');ax.plot(q.dx,q.moving_EPE,'o-',label='Moving');ax.set(xlabel='Mesh spacing parameter (m)',ylabel='Same-target EPE (m/s)',title=h+' ideal controlled measurements');ax.legend(fontsize=7)
 d=pd.read_csv(OUT/'tables/observation_selection_regret.csv');d=d[d.scope=='frozen_independent'];q=d.groupby('method').regret.mean();axs[2].bar(q.index,q.values,color=COL[:3]);axs[2].set(ylabel='Mean selection regret (m²/s²)',title='New histories: no oracle decision input')
 save(fig,7,'Frozen-test evidence and paired grid sensitivity constrain the claims',['tables/grid_robustness_paired_metrics.csv','tables/observation_selection_regret.csv'],'Robust rankings in this grid test do not certify field velocity or predictive calibration.')
 table(OUT/'metadata/figure_contracts.csv',sources);fig,axs=plt.subplots(4,2,figsize=(12,14))
 for i,ax in enumerate(axs.flat):
  ax.axis('off')
  if i<7:ax.imshow(plt.imread(OUT/f'figures/Figure_{i+1}.png'))
 fig.tight_layout();fig.savefig(OUT/'figures/contact_sheet.png',dpi=120);plt.close(fig)
if __name__=='__main__':run()
