"""Seven evidence-led figures, Python/matplotlib only; no simulated plot data."""
from .common import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Polygon as PatchPolygon
COLORS=['#65778c','#d19070','#7ba7a0','#a497ba','#b79b52','#6d9ec2','#c6767b','#4e826f']

def run():
 init();plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42,'axes.prop_cycle':matplotlib.cycler(color=COLORS)})
 liege=pd.read_csv(OUT/'tables/liege_layout_fusion_metrics.csv');bfh=pd.read_csv(OUT/'tables/bfh_temporal_holdout_metrics.csv');att=pd.read_csv(OUT/'tables/observation_error_attribution.csv');city=pd.read_csv(OUT/'tables/city_joint_gain_response.csv');ind=pd.read_csv(OUT/'tables/independent_validation_metrics.csv');topo=pd.read_csv(OUT/'tables/urban_topology_indicators.csv');contracts=[]
 def save(fig,i,title,sources,conclusion,risk):
  fig.suptitle(title,fontsize=12,fontweight='bold');fig.tight_layout(rect=[0,0,1,.94]);
  for ext in ['png','svg','pdf']:fig.savefig(OUT/f'figures/Figure_{i}.{ext}',dpi=240,bbox_inches='tight')
  plt.close(fig);contracts.append(dict(figure=i,conclusion=conclusion,evidence=';'.join(sources),review_risk=risk,backend='Python matplotlib',size='180mm equivalent; editable SVG/PDF text'))
  for source in sources:
   p=OUT/source
   if p.suffix=='.csv':
    dest=OUT/f'figures/source_data/Figure_{i}';dest.mkdir(parents=True,exist_ok=True);pd.read_csv(p).to_csv(dest/p.name,index=False)
 # 1: explicit hierarchy and uncertainty boundary.
 fig,axs=plt.subplots(1,3,figsize=(10.2,3.6))
 text=[('E1 | Experimental information',f'{liege.layout.nunique()} real urban layouts\n3 unsteady storage experiments\nSource visual references (B)\nSpace/time block holdout\nSurface mapping sensitivity'),('E2 | Measurement loss','Actual rendered images and NCC\nO0: material / O1: image motion\nO2: pose / O3: water geometry\nO4: support / O5: map proxy\nShared error and solver diagnostics'),('E3–E4 | Spatial sensing value',f'{city.case.nunique()} exposed numerical histories\n2 new frozen-test histories\nMatched 120-vector designs\nQuality × coverage × revisit\nFine-grid sensitivity; no field claim')]
 for ax,(title,body),c in zip(axs,text,COLORS):
  ax.axis('off');ax.add_patch(Rectangle((.02,.05),.96,.9,transform=ax.transAxes,fc=c,alpha=.15,ec=c));ax.text(.07,.86,title,transform=ax.transAxes,fontweight='bold');ax.text(.07,.69,body,transform=ax.transAxes,va='top',linespacing=1.8);ax.text(.07,.13,'Inference inputs ≠ diagnostic reference',transform=ax.transAxes,fontsize=7)
 save(fig,1,'Evidence hierarchy for urban visual sensing value',['tables/liege_layout_fusion_metrics.csv','tables/city_joint_gain_response.csv'],'Physical information, image loss and spatial value are tested separately.','Real visual reference is not instrument truth.')
 # 2: actual layouts and time support.
 fig,axs=plt.subplots(2,2,figsize=(9,6))
 for ax,name in zip(axs[0],['CO','Ref']):
  z=load(OUT/f'experiments/liege_fusion/{name}_spatial_block_unit.npz');x=z['xy'];m=z['test_mask'];ids=z['observation_ids'];ax.scatter(x[:,0],x[:,1],s=3,c='#c9ced3');ax.scatter(x[m,0],x[m,1],s=5,label='Held-out target');ax.scatter(x[ids,0],x[ids,1],s=9,marker='x',label='Input reference');ax.set(title=f'{name}: source LSPIV steady mean',xlabel='Paper x (m)',ylabel='Paper y (m)',aspect='equal');ax.legend(fontsize=7)
 from .bfh import data
 for ax,phi in zip(axs[1],[50,100]):
  t,l,r,b=data(phi)
  for loc,c in [(0,COLORS[1]),(1,COLORS[2])]:
   mm=l==loc;ax.plot(t[mm],r[mm],color=c,label=['PRS source PIV','PLS source PIV'][loc]);ax.plot(t[mm],b[mm],color=c,ls='--',alpha=.7)
  ax.axvspan(90,130,color='grey',alpha=.15,label='Time holdout');ax.set(title=f'Phi{phi}: 2 s source support; unknown anchor',xlabel='Source relative time (s)',ylabel='Surface speed / proxy (m/s)');ax.legend(fontsize=6)
 save(fig,2,'Experimental geometry, block holdout and source time support',['tables/bfh_velocity_reference_registry.csv'],'Source support and independent units define the comparisons.','Steady Liège viewpoints are not synchronous; BFH anchor uncertain.')
 # 3: paired methods, all seven layouts and two validation storage configurations.
 fig,axs=plt.subplots(1,2,figsize=(10,4));d=liege[(liege.task=='spatial_block')&(liege.alpha_case=='unit')&(liege.layout!='CO')];methods=['residual_update','reliability_update','v2_topology','topology_fusion'];names=sorted(d.layout.unique())
 for j,m in enumerate(methods):
  v=d[d.method==m].set_index('layout').loc[names];axs[0].plot(names,v.gain*100,'o-',ms=3,label=m)
 axs[0].axhline(0,c='grey',lw=.7);axs[0].set(title='Liège: unit surface mapping',ylabel='Gain over background (%)');axs[0].legend(fontsize=6)
 d=bfh[(bfh.alpha==1)&(bfh.block_start==90)&(bfh.revisit_s==10)&(bfh.observations=='both_locations')&(bfh.case!='Phi0_HLSS')&(bfh.method.isin(['residual_update','topology_fusion']))]
 labels=[];vals=[]
 for r in d.itertuples():labels.append(r.case.replace('_HLSS','')+'\n'+r['mode'] if False else r.case.replace('_HLSS','')+'\n'+r.mode+'\n'+r.method.replace('_update','').replace('_fusion',''));vals.append(r.gain*100)
 axs[1].bar(np.arange(len(vals)),vals,color=[COLORS[i%2+1] for i in range(len(vals))]);axs[1].set_xticks(np.arange(len(vals)),labels,fontsize=6,rotation=45,ha='right');axs[1].set(title='BFH: 90–130 s; 10 s revisit',ylabel='Gain over background (%)');axs[1].axhline(0,c='grey',lw=.7)
 save(fig,3,'Real velocity information is useful; method superiority is conditional',['tables/liege_layout_fusion_metrics.csv','tables/bfh_temporal_holdout_metrics.csv'],'Residual information can improve real-reference holdout reconstruction.','Displayed primary condition; all alpha/time blocks remain in source data.')
 # 4: loss and conservative weighting, fixed common support.
 fig,axs=plt.subplots(2,2,figsize=(10,6));tiers=['O0','O1','O2','O3','O4_POINT','O4_SYNC','O5'];d=att[(att.support=='common')&(att.treatment=='frozen_v20')]
 for case,g in d.groupby('case'):
  q=g.set_index('tier').reindex(tiers);axs[0,0].plot(tiers,q.observation_EPE,'o-',label=case);axs[0,1].plot(tiers,q.gain*100,'o-',label=case)
 axs[0,0].set(ylabel='Observation EPE (m/s)',title='Actual image-chain error');axs[0,1].set(ylabel='Area-weighted gain (%)',title='Same common-query support');axs[0,1].axhline(0,c='grey',lw=.7)
 diag=pd.read_csv(OUT/'tables/objective_term_diagnostics.csv');dd=diag[(diag.tier=='O5')&(diag.support=='common')&(diag.treatment=='frozen_v20')];labels=dd.case.str.replace('CEUS_','')+' u/v'+dd.component.astype(str);axs[1,0].bar(labels,dd.R_over_B,color=COLORS[1]);axs[1,0].set(ylabel='Working R / B',title='Conservative observation weighting');axs[1,1].bar(np.arange(len(dd))-.16,dd.state_update_RMS,width=.32,label='State update');axs[1,1].bar(np.arange(len(dd))+.16,dd.shared_latent_RMS,width=.32,label='Shared latent');axs[1,1].set_xticks(np.arange(len(dd)),labels);axs[1,1].set(ylabel='RMS (m/s)',title='Shared bias absorbs much of the innovation');axs[1,1].legend(fontsize=7)
 for ax in axs.flat:ax.tick_params(axis='x',labelsize=6)
 axs[0,0].legend(fontsize=7)
 save(fig,4,'Visual loss and conservative updates explain near-zero gain',['tables/observation_error_attribution.csv','tables/objective_term_diagnostics.csv'],'Measurement degradation and unused information are distinct.','Tier differences are order-dependent, not additive error components.')
 # 5: topological error maps; one declared representative layout, not best selected.
 fig,axs=plt.subplots(1,3,figsize=(10,3.6));z=load(OUT/'experiments/liege_fusion/Ref_spatial_block_unit.npz');x=z['xy'];r=z['reference'];mx=max(np.quantile(np.linalg.norm(z[m]-r,axis=-1),.95) for m in ['background','residual_update','topology_fusion'])
 for ax,m in zip(axs,['background','residual_update','topology_fusion']):
  sc=ax.scatter(x[:,0],x[:,1],c=np.linalg.norm(z[m]-r,axis=-1),s=7,vmin=0,vmax=mx,cmap='magma');ax.scatter(x[z['observation_ids'],0],x[z['observation_ids'],1],c='cyan',s=8,marker='x');ax.set(title=m.replace('_',' '),xlabel='x (m)',ylabel='y (m)',aspect='equal')
 fig.colorbar(sc,ax=axs[-1],shrink=.7,label='EPE vs source visual mean (m/s)')
 save(fig,5,'Urban support changes residual propagation: Ref layout',['tables/liege_topology_ablation.csv','tables/urban_topology_indicators.csv'],'Solid-aware propagation changes error spatially, without uniform dominance.','Hydraulic graph is not a vehicle road network.')
 # 6: actual points, no invented critical boundary.
 fig,axs=plt.subplots(1,3,figsize=(10,3.5));s=pd.read_csv(OUT/'tables/observation_gain_response.csv');s=s[(s.method=='topology_fusion')&(s.requested_budget==30)]
 for name,g in s.groupby('layout'):axs[0].plot(g.groupby('error_factor').Pi_e.mean(),g.groupby('error_factor').gain.mean()*100,'o-',ms=3,label=name)
 axs[0].set(xlabel='Added-error diagnostic Pi_e',ylabel='Mean gain (%)',title='Real-layout spatial response');axs[0].legend(fontsize=5,ncol=2)
 for name,g in city.groupby('error_structure'):axs[1].scatter(g.Pi_t,g.gain*100,s=14,label=name,alpha=.7)
 axs[1].set(xlabel='Revisit / background flow timescale',ylabel='Gain (%)',title='Exposed nonsteady response');axs[1].legend(fontsize=6)
 sc=axs[2].scatter(city.Pi_c,city.gain*100,c=city.Pi_e,cmap='viridis',s=16);axs[2].set(xlabel='Conditional space-time coverage',ylabel='Gain (%)',title='Coverage is not sufficient');fig.colorbar(sc,ax=axs[2],label='Reference-diagnostic Pi_e')
 for ax in axs:ax.axhline(0,c='grey',lw=.7)
 save(fig,6,'Gain depends jointly on error, revisit and spatial support',['tables/observation_gain_response.csv','tables/city_joint_gain_response.csv'],'Actual responses are heterogeneous; no universal transition is certified.','Controlled added error excludes unknown native PIV error; coverage proxy explicit.')
 # 7: independent images, matched budget and coarse/fine sensitivity.
 fig,axs=plt.subplots(1,3,figsize=(10,3.7));d=ind[(ind.error_structure=='ideal')&(ind.revisit_s==24)]
 for case,g in d.groupby('case'):axs[0].plot(g.strategy,g.gain*100,'o-',label=case)
 axs[0].set(title='New histories: 120 vectors',ylabel='Gain (%)');axs[0].legend(fontsize=7)
 images=pd.read_csv(OUT/'tables/independent_image_chain_metrics.csv');d=images[images['mode'].isin(['frozen_v20','development_error_revision'])]
 for mode,g in d.groupby('mode'):axs[1].plot(g.case,g.gain*100,'o-',label=mode)
 axs[1].set(title='Four actual new rendered clips',ylabel='Image-fusion gain (%)');axs[1].legend(fontsize=6)
 grid=json.loads((OUT/'validation/independent_grid_sensitivity.json').read_text(encoding='utf8'));means=d.groupby('case').apply(lambda g:g.background_EPE_m_s.iloc[0]-g.EPE_m_s.min());axs[2].bar(['H08 fine-grid\nvelocity difference','H08 image\nimprovement','H09 image\nimprovement'],[grid['velocity_EPE_m_s'],means['V21_H08'],means['V21_H09']],color=[COLORS[1],COLORS[2],COLORS[2]]);axs[2].set(ylabel='Velocity difference (m/s)',title='Physical precision remains limited');axs[2].tick_params(axis='x',labelsize=6)
 for ax in axs[:2]:ax.axhline(0,c='grey',lw=.7)
 save(fig,7,'Independent tests retain strategy reversals and near-zero image gain',['tables/independent_validation_metrics.csv','tables/independent_image_chain_metrics.csv'],'New histories support conditional mechanisms, not a robust operational improvement.','Same city; controlled numerical reference; fine-grid differences exceed small gains.')
 table(OUT/'metadata/figure_contracts.csv',contracts)
 # A Python-rendered contact sheet for visual QA.
 fig,axs=plt.subplots(4,2,figsize=(12,15))
 for i,ax in enumerate(axs.flat):
  ax.axis('off')
  if i<7:ax.imshow(plt.imread(OUT/f'figures/Figure_{i+1}.png'))
 fig.tight_layout();fig.savefig(OUT/'figures/contact_sheet.png',dpi=120);plt.close(fig)

if __name__=='__main__':run()
