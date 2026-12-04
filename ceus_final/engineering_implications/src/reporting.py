"""Engineering objectives remain separate; no artificial weighted utility score."""
from .common import *
import re

def aggregate(d,keys,scope):
 rows=[]
 for key,g in d.groupby(keys,dropna=False):
  process=g.groupby('history').agg(gain=('gain','mean'),regret=('regret','mean'),EPE=('EPE','mean'),absolute_improvement=('absolute_improvement_m_s','mean'),valid=('valid_observations','mean'),coverage=('node_ever_observed_fraction','mean'),area_coverage=('target_area_ever_represented_fraction','mean'),time_coverage=('target_area_time_support_fraction','mean'),unobserved=('unobserved_node_gain','mean'))
  rows.append(dict(**dict(zip(keys,key if isinstance(key,tuple) else [key])),scope=scope,processes=len(process),design_cases=len(g),mean_gain=process.gain.mean(),median_process_gain=process.gain.median(),worst_case_gain=g.gain.min(),mean_regret=process.regret.mean(),max_regret=g.regret.max(),negative_case_fraction=(g.gain<0).mean(),mean_EPE=process.EPE.mean(),mean_absolute_improvement=process.absolute_improvement.mean(),valid_observations=process.valid.mean(),node_ever_observed_fraction=process.coverage.mean(),target_area_ever_represented_fraction=process.area_coverage.mean(),target_area_time_support_fraction=process.time_coverage.mean(),unobserved_node_gain=process.unobserved.mean(),weighting='equal hydraulic processes, after within-process background-case mean; worst case across declared designs'))
 return pd.DataFrame(rows)

def nondominated(d,maximize=('mean_gain','worst_case_gain'),minimize=('mean_regret','max_regret','total_budget')):
 arr=np.c_[*[d[c].to_numpy() for c in maximize],*[-d[c].to_numpy() for c in minimize]];keep=[]
 for i,a in enumerate(arr):keep.append(not np.any(np.all(arr>=a-1e-12,axis=1)&np.any(arr>a+1e-12,axis=1)))
 return np.asarray(keep)

def synthesis():
 d=pd.read_csv(OUT/'tables/mixed_sensing_all_results.csv');keys=['history','kind','total_budget','resource','quality','method'];d['regret']=d.groupby(keys).gain.transform('max')-d.gain;d['regret_with_background_option']=d.groupby(keys).gain.transform('max').clip(lower=0)-d.gain;table('configuration_regret',d)
 groups=['total_budget','resource','quality','method','mobile_fraction'];a=aggregate(d[d.total_budget<=60],groups,'all8_processes');b=aggregate(d[d.history.str.startswith('H')],groups,'common6_H_processes');agg=pd.concat([a,b],ignore_index=True);table('mixed_sensing_budget_response',agg)
 pareto=[]
 for key,g in agg.groupby(['scope','resource','quality','method']):
  q=g.copy();q['pareto']=nondominated(q);pareto.append(q)
 front=pd.concat(pareto,ignore_index=True);table('configuration_pareto_front',front);table('engineering_pareto_solutions',front[front.pareto])
 held=[]
 for settings,g in d.groupby(['total_budget','resource','quality','method']):
  for h in sorted(g.history.unique()):
   train=g[g.history!=h];test=g[g.history==h];pstats=aggregate(train,['mobile_fraction'],'training_only')
   for criterion,field,ascending in [('mean_gain','mean_gain',False),('worst_case','worst_case_gain',False),('mean_regret','mean_regret',True),('max_regret','max_regret',True)]:
    chosen=pstats.sort_values([field,'mobile_fraction'],ascending=[ascending,True]).iloc[0];q=test[test.mobile_fraction==chosen.mobile_fraction];held.append(dict(total_budget=settings[0],resource=settings[1],quality=settings[2],method=settings[3],split='leave_one_process',held_out_history=h,criterion=criterion,selected_mobile_fraction=chosen.mobile_fraction,training_processes=train.history.nunique(),test_mean_gain=q.gain.mean(),test_worst_gain=q.gain.min(),test_mean_regret=q.regret.mean(),test_max_regret=q.regret.max(),training_histories=';'.join(sorted(train.history.unique())),evaluation='retrospective grouped transfer; exposed histories; no new blind-test claim'))
  train=g[g.history.str.startswith('H')];test=g[g.history.str.startswith('J')]
  if len(test):
   pstats=aggregate(train,['mobile_fraction'],'training_city_geometry_only')
   for criterion,field,ascending in [('mean_gain','mean_gain',False),('worst_case','worst_case_gain',False),('mean_regret','mean_regret',True),('max_regret','max_regret',True)]:
    chosen=pstats.sort_values([field,'mobile_fraction'],ascending=[ascending,True]).iloc[0]
    for h,hh in test.groupby('history'):
     q=hh[hh.mobile_fraction==chosen.mobile_fraction];held.append(dict(total_budget=settings[0],resource=settings[1],quality=settings[2],method=settings[3],split='H_city_to_J_controlled_geometry',held_out_history=h,criterion=criterion,selected_mobile_fraction=chosen.mobile_fraction,training_processes=train.history.nunique(),test_mean_gain=q.gain.mean(),test_worst_gain=q.gain.min(),test_mean_regret=q.regret.mean(),test_max_regret=q.regret.max(),training_histories=';'.join(sorted(train.history.unique())),evaluation='retrospective geometry transfer to controlled streets, not blind second-city validation'))
 table('grouped_configuration_evaluation',held)
 q=pd.read_csv(OUT/'tables/quality_quantity_response.csv');marginal=[];equiv=[]
 for (h,tier),g in q.groupby(['history','quality']):
  g=g.sort_values('N_requested')
  for first,second in zip(g.to_dict('records'),g.to_dict('records')[1:]):marginal.append(dict(history=h,intervention='quantity',quality=tier,N_original=first['N_requested'],N_improved=second['N_requested'],gain_difference=second['gain']-first['gain'],gain_per_extra_vector=(second['gain']-first['gain'])/(second['N_requested']-first['N_requested']),absolute_EPE_improvement=first['EPE']-second['EPE'],scope='same nested common query IDs; same frozen source updater'))
  if tier!='O5':
   base=q[(q.history==h)&(q.quality=='O5')]
   for rr in g.to_dict('records'):
    achieved=base[base.gain>=rr['gain']-1e-12].sort_values('N_requested');equiv.append(dict(history=h,target_quality=tier,target_N=rr['N_requested'],target_gain=rr['gain'],comparison_quality='O5',equivalent_minimum_tested_N=achieved.N_requested.min() if len(achieved) else np.nan,all_tested_N_achieving_target=';'.join(achieved.N_requested.astype(int).astype(str)),maximum_tested_N=base.N_requested.max(),status='ACHIEVED_AT_TESTED_CONFIGURATION' if len(achieved) else 'NOT_REACHED_WITHIN_TESTED_RANGE',interpolation=False,nonmonotonic_response=bool(np.any(np.diff(base.sort_values('N_requested').gain)<0)),scope='tested counts only; no extrapolation or assumed saturation'))
 factors=[('O3','X_idealmotion_bg','image_motion_at_estimated_pose_and_background_surface'),('O2','X_idealmotion_estpose','image_motion_at_estimated_pose_and_reference_surface'),('O2','O1','camera_pose_at_reference_surface'),('O3','O2','water_surface_at_estimated_pose'),('O3','X_truepose_bg','camera_pose_at_background_surface'),('O5','O1','joint_oracle_pose_surface_mapping_not_single_factor')]
 for h,g in q.groupby('history'):
  for N,gg in g.groupby('N_requested'):
   by=gg.set_index('quality')
   for base,target,label in factors:
    if base in by.index and target in by.index:marginal.append(dict(history=h,intervention='quality',quality=base,improved_quality=target,factor=label,N_original=N,N_improved=N,gain_difference=by.loc[target,'gain']-by.loc[base,'gain'],absolute_EPE_improvement=by.loc[base,'EPE']-by.loc[target,'EPE'],scope='controlled replacement with source interaction; oracle is capacity bound, not achieved operational calibration'))
 table('observation_marginal_benefits',marginal);table('equivalent_observation_quantity',equiv)
 enrich_spatial_metadata();spatial_controls(d)
 gap=pd.read_csv(OUT/'tables/spatial_information_gap_summary.csv');joined=d.merge(gap,on='configuration_id',suffixes=('','_street'),validate='one_to_one');attrs=[]
 for key,g in joined.groupby(groups):
  process=g.groupby('history').agg(unobserved_ep=('unobserved_street_EPE','mean'),unobserved_bg=('unobserved_background_EPE','mean'),p90=('street_error_p90','mean'),improved=('improved_street_fraction','mean'));ue=process.unobserved_ep.mean();ub=process.unobserved_bg.mean();attrs.append(dict(**dict(zip(groups,key)),unobserved_street_gain=1-ue/ub if ub>0 else np.nan,unobserved_street_EPE=ue,unobserved_background_EPE=ub,unobserved_absolute_improvement=ub-ue,street_error_p90=process.p90.mean(),improved_street_fraction=process.improved.mean(),unobserved_aggregation='ratio of process-equal mean pooled absolute errors, not mean of near-zero relative street gains'))
 comp=a.merge(pd.DataFrame(attrs),on=groups,how='left');comp['family']='mixed_configuration';comp['budget_interpretation']='vector/attempt proxy, not hardware or travel cost';comp['shared_error_condition']='preserved H04 source clip blocks';comp['anchor_condition']='none';table('engineering_configuration_comparison',comp)
 implications=[]
 for quality in ['empirical','ideal']:
  g=comp[(comp.total_budget==60)&(comp.resource=='effective')&(comp.quality==quality)&(comp.method=='V2')]
  for objective,col,ascending in [('maximum_average','mean_gain',False),('best_worst_case','worst_case_gain',False),('minimum_mean_regret','mean_regret',True),('minimum_max_regret','max_regret',True)]:
   rr=g.sort_values([col,'mobile_fraction'],ascending=[ascending,True]).iloc[0];implications.append(dict(quality=quality,objective=objective,selected_mobile_fraction=rr.mobile_fraction,value=rr[col],budget=60,method='V2',scope='retrospective equal-process comparison; candidate not universal deployment optimum',cost='not monetized'))
 table('engineering_decision_implications',implications)
 table('quality_quantity_level_registry',[dict(quality='Q0/O0',meaning='source ideal material motion, oracle capacity'),dict(quality='Q1/O5',meaning='actual rendered-image operational estimator'),dict(quality='Q2/X_idealmotion_bg',meaning='ideal image displacement at estimated pose/background surface; compare O3, not automatically O5'),dict(quality='Q3/O1',meaning='true pose/reference surface, actual displacement; compare O2 for pose and O3/O2 for surface'),dict(quality='Q4/independent_anchor',meaning='separate controlled numerical field experiment, declared noise/covariance; not same curve or real instrument')])
 figures();print('SYNTHESIS',len(comp),'engineering configurations',len(held),'grouped decisions',flush=True)

def enrich_spatial_metadata():
 """Expose existing sampled-graph components; do not certify full road topology."""
 registry=[]
 for case in cases():
  s=load(OUT/f'experiments/contexts/{case["id"]}_street_support.npz');D=s['geodesic'];component=np.full(len(D),-1,int);number=0
  for i in range(len(D)):
   if component[i]<0:component[np.isfinite(D[i])]=number;number+=1
  units=pd.read_csv(OUT/'metadata/street_unit_registry.csv');units=units[units.case==case['id']]
  for u in units.itertuples():
   ids=np.unique(component[s['street_index']==u.street_index]);registry.append(dict(case=case['id'],street_id=u.street_id,graph_component_ids=';'.join(map(str,ids)) if len(ids) else 'UNKNOWN',n_graph_components=len(ids),connected_component_scope='sampled hydraulic support graph, not complete road/vehicle topology'))
 connectivity=pd.DataFrame(registry);connectivity.to_csv(OUT/'metadata/street_connectivity_registry.csv',index=False);st=pd.read_csv(OUT/'tables/street_segment_reconstruction_metrics.csv');st=st.drop(columns=['graph_component_ids','n_graph_components','connected_component_scope'],errors='ignore').merge(connectivity,on=['case','street_id'],how='left',validate='many_to_one');st.to_csv(OUT/'tables/street_segment_reconstruction_metrics.csv',index=False)
 import geopandas as gpd
 q=connectivity[connectivity.case=='H08_roughness'].drop(columns='case')
 for name in ['observed_street_segments','background_velocity_error','fixed_sensing_gain','mobile_sensing_gain','hybrid_sensing_gain','remaining_information_gaps']:
  p=OUT/f'maps/{name}.gpkg';g=gpd.read_file(p,layer='street_results');g=g.drop(columns=['graph_component_ids','n_graph_components','connected_component_scope'],errors='ignore').merge(q,on='street_id',how='left',validate='one_to_one');g.to_file(p,layer='street_results',driver='GPKG');g.to_crs(4326).to_file(OUT/f'maps/{name}.geojson',driver='GeoJSON')

def spatial_controls(allocation):
 streets=pd.read_csv(OUT/'tables/street_segment_reconstruction_metrics.csv');rows=[];age=[]
 keys=['id','total_budget','resource','quality','method']
 for key,g in allocation.groupby(keys):
  ds=streets[streets.configuration_id.isin(g.configuration_id)];observed_union=set(ds.loc[ds.observed_street,'street_index']);all_streets=set(ds.street_index);fixedrow=g[g.mobile_fraction==0].iloc[0];fixed_obs=set(ds.loc[(ds.configuration_id==fixedrow.configuration_id)&ds.observed_street,'street_index']);z=load(OUT/g.context_file.iloc[0]);support=load(OUT/f'experiments/contexts/{key[0]}_street_support.npz');labels=support['street_index'];D=support['geodesic']
  for group,indices in [('common_unobserved_all_mixtures',all_streets-observed_union),('fixed_blind_streets',all_streets-fixed_obs)]:
   mask=np.isin(labels,list(indices))&(labels>=0)
   for rr in g.to_dict('records'):
    pred=load(OUT/rr['prediction_file'])['prediction'];rows.append(dict(configuration_id=rr['configuration_id'],case=key[0],history=rr['history'],total_budget=key[1],resource=key[2],quality=key[3],method=key[4],mobile_fraction=rr['mobile_fraction'],target_group=group,street_ids=';'.join('S'+str(i).zfill(2) for i in sorted(indices)),n_nodes=int(mask.sum()),**metric(pred,z['reference'],z['background'],z['weights']*mask[None]),support_definition='reference-free observation incidence; identical street target mask across all compared mixtures',prediction_file=rr['prediction_file'],context_file=rr['context_file'],support_file=f'experiments/contexts/{key[0]}_street_support.npz'))
  if key[1]==60 and key[2]=='effective' and key[3]=='empirical' and key[4]=='V2':
   for rr in g[g.mobile_fraction.isin([0,.5,1])].to_dict('records'):
    p=load(OUT/rr['prediction_file'])['prediction'];q=pd.read_parquet(OUT/rr['input_file']);ids=q.node_id.to_numpy(int)
    for t in np.arange(20,181,20):
     it=int(np.argmin(abs(z['times']-t)));available=q.t_end_s.to_numpy()<=t;near=(D[:,ids]<=8)&available[None];last=np.max(np.where(near,q.t_end_s.to_numpy()[None],-np.inf),axis=1) if len(ids) else np.full(len(labels),-np.inf);ages=t-last
     for band,mask in [('0_8s',ages<=8),('8_24s',(ages>8)&(ages<=24)),('24_48s',(ages>24)&(ages<=48)),('over48s',(ages>48)&np.isfinite(ages)),('no_past_support',~np.isfinite(ages))]:
      w=np.zeros_like(z['weights']);w[it]=z['weights'][it]*mask;age.append(dict(configuration_id=rr['configuration_id'],case=key[0],mobile_fraction=rr['mobile_fraction'],target_time_s=t,age_band=band,n_nodes=int(mask.sum()),**metric(p,z['reference'],z['background'],w),interpretation='causal availability age within8m hydraulic distance; estimator remains OFFLINE, so future supports may influence no-past targets'))
 table('common_unobserved_street_benefits',rows);table('street_observation_age_response',age)

def figures():
 import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
 from matplotlib.patches import Polygon as PPoly
 plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'svg.fonttype':'none','pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
 contracts=[]
 def save(fig,letter,title,caption,sources):
  fig.suptitle(title,fontsize=12);fig.tight_layout(rect=[0,0,1,.92])
  for ext in ['png','svg','pdf']:fig.savefig(OUT/f'figures/Engineering_Figure_{letter}.{ext}',dpi=400,bbox_inches='tight')
  plt.close(fig);contracts.append(dict(figure=letter,title=title,caption=caption,source_tables=sources,backend='Python/matplotlib',scope='controlled retrospective information benefit, not construction cost or event safety'))
 d=pd.read_csv(OUT/'tables/mixed_sensing_budget_response.csv');q=d[(d.scope=='all8_processes')&(d.resource=='effective')&(d.quality=='empirical')&(d.method=='V2')];fig,axs=plt.subplots(1,3,figsize=(10,3.4))
 for N,g in q.groupby('total_budget'):
  for ax,col,title in zip(axs,['mean_gain','worst_case_gain','max_regret'],['Equal-process mean gain','Worst declared case','Maximum selection regret']):ax.plot(100*g.mobile_fraction,100*g[col],'o-',label=f'N={int(N)}');ax.set(xlabel='Mobile share (%)',ylabel='Regret (pp)' if col=='max_regret' else 'EPE gain (%)',title=title)
 for ax in axs:ax.axhline(0,c='k',lw=.5);ax.legend()
 save(fig,'A','Fixed–mobile allocation trades average benefit against worst-case loss','V2 with empirical errors. Each mixture is rerun from actual pooled observations. Budgets condition on retained vectors; attempts are separate tables. Background conditions are averaged within each history, then histories receive equal weight. Regret uses retrospective best tested mixture, not an operational oracle.','mixed_sensing_budget_response.csv;configuration_regret.csv;grouped_configuration_evaluation.csv')
 q=pd.read_csv(OUT/'tables/quality_quantity_response.csv');fig,axs=plt.subplots(1,3,figsize=(10,3.4))
 for tier in ['O0','O1','O5','X_idealmotion_bg']:
  g=q[q.quality==tier].groupby('N_requested').gain.mean();axs[0].plot(g.index,100*g,'o-',label=tier)
 axs[0].set(xlabel='Observed vectors',ylabel='Mean EPE gain (%)',title='Actual image-chain common supports');axs[0].legend(fontsize=6);axs[0].axhline(0,c='k',lw=.5)
 a=pd.read_csv(OUT/'tables/independent_anchor_reconstruction.csv');a=a[a.method=='V2'];names=['mobile_only','same_source_exact_repeat','ordinary_fixed_shared','independent_velocity_anchor'];values=[];labels=[]
 for name in names:
  g=a[a.condition==name]
  if name=='independent_velocity_anchor':g=g[g.anchor_sd==.01]
  values.append(100*g.groupby('history').gain.mean().mean());labels.append(name.replace('_','\n'))
 axs[1].bar(range(4),values,color=['#899EB0','#899EB0','#9FC6B3','#638FA9']);axs[1].set(xticks=range(4),xticklabels=labels,ylabel='Equal-process mean gain (%)',title='V2 controlled state-field anchors');axs[1].tick_params(axis='x',labelsize=6)
 r=pd.read_csv(OUT/'tables/real_experiment_resource_sensitivity.csv');r=r[r.facility=='BFHGO3']
 for h,g in r.groupby('history'):axs[2].plot(g.revisit_s,100*g.gain,'o-',label=h)
 axs[2].set(xlabel='Nominal sampling revisit (s)',ylabel='Local scalar EPE gain (%)',title='BFH: blocked causal visual reference');axs[2].legend(fontsize=6)
 save(fig,'B','More measurements and better measurements are different investments','Image substitutions are not monotone quality classes; all use the same frozen sparse updater. Ideal pose/motion are bounds. Anchor comparisons use explicit controlled per-source covariance; ordinary fixed and independent anchors share supports. Exact repeats preserve identical errors. BFH support is2s visual PIV, not instrument truth.','quality_quantity_response.csv;equivalent_observation_quantity.csv;independent_anchor_reconstruction.csv;real_experiment_resource_sensitivity.csv')
 import geopandas as gpd
 files=['background_velocity_error','fixed_sensing_gain','mobile_sensing_gain','hybrid_sensing_gain','remaining_information_gaps','observed_street_segments'];fig,axs=plt.subplots(2,3,figsize=(10,6.2));data={n:gpd.read_file(OUT/f'maps/{n}.gpkg') for n in files};scope=json.loads((OUT/'metadata/map_scope.json').read_text(encoding='utf8'));origin=np.array(scope['origin']);R=np.array(scope['local_to_epsg2154_rotation']);bounds=[]
 from shapely.geometry import box
 bb=data['background_velocity_error'].total_bounds;region=box(*bb);saved=OUT/'maps/engineering_context.gpkg'
 if saved.exists():buildings=gpd.read_file(saved,layer='source_buildings');roads=gpd.read_file(saved,layer='source_roads')
 else:
  contextpath=ROOT/'city_production_v11/rive_de_gier/spatial/city_context.gpkg';buildings=gpd.read_file(contextpath,layer='batiment',bbox=tuple(bb));roads=gpd.read_file(contextpath,layer='troncon_de_route',bbox=tuple(bb));buildings.geometry=buildings.geometry.intersection(region);roads.geometry=roads.geometry.intersection(region);buildings=buildings[~buildings.geometry.is_empty];roads=roads[~roads.geometry.is_empty]
 buildings.to_file(OUT/'maps/engineering_context.gpkg',layer='source_buildings',driver='GPKG');roads.to_file(OUT/'maps/engineering_context.gpkg',layer='source_roads',driver='GPKG')
 for ax,name,title in zip(axs.flat,files,['Background error','Fixed gain','Mobile gain','50% mixed gain','Remaining mixed error','Direct observation supports']):
  g=data[name];field='background_EPE' if name=='background_velocity_error' else 'EPE' if name=='remaining_information_gaps' else 'observation_count' if name=='observed_street_segments' else 'gain';kw=dict(cmap='viridis' if field in ['background_EPE','EPE','observation_count'] else 'coolwarm',edgecolor='#777777',linewidth=.3,legend=True,legend_kwds={'label':'EPE (m/s)' if field in ['background_EPE','EPE'] else 'Vectors' if field=='observation_count' else 'EPE gain'},missing_kwds={'color':'#eeeeee','label':'No target support'})
  if field in ['background_EPE','EPE']:kw.update(vmin=0,vmax=max(data['background_velocity_error'].background_EPE.max(),data['remaining_information_gaps'].EPE.max()))
  elif field=='gain':kw.update(vmin=-1,vmax=1)
  offset=np.floor(origin/100)*100;display=g.copy();display.geometry=display.geometry.translate(xoff=-offset[0],yoff=-offset[1]);bc=buildings.copy();bc.geometry=bc.geometry.translate(xoff=-offset[0],yoff=-offset[1]);bc.plot(ax=ax,color='#d0d0d0',edgecolor='#999999',linewidth=.2);display.plot(column=field,ax=ax,**kw)
  rc=roads.copy();rc.geometry=rc.geometry.translate(xoff=-offset[0],yoff=-offset[1]);rc.plot(ax=ax,color='#333333',linewidth=.35,alpha=.5)
  if name in ['background_velocity_error','remaining_information_gaps']:
   for rr in display[display.street_id.isin(['S10','S11'])].itertuples():
    pos=rr.geometry.representative_point();ax.text(pos.x,pos.y,rr.street_id,fontsize=6,ha='center',bbox=dict(facecolor='white',edgecolor='none',alpha=.8,pad=.4))
  # Actual velocity-support points; these are not camera locations or validated vehicle paths.
  fraction=0 if name=='fixed_sensing_gain' else 1 if name=='mobile_sensing_gain' else .5
  allrows=pd.read_csv(OUT/'tables/mixed_sensing_all_results.csv');rr=allrows[(allrows.id=='H08_roughness')&(allrows.total_budget==60)&(allrows.resource=='effective')&(allrows.quality=='empirical')&(allrows.method=='V2')&(allrows.mobile_fraction==fraction)].iloc[0];ctx=load(OUT/rr.context_file);obs=pd.read_parquet(OUT/rr.input_file);pos=ctx['xy'][obs.node_id.unique().astype(int)]@R.T+origin-offset;ax.scatter(pos[:,0],pos[:,1],s=3,c='k',alpha=.6)
  ax.set(title=title,xlabel=f'E − {offset[0]:.0f} m (EPSG2154)',ylabel=f'N − {offset[1]:.0f} m',xlim=(bb[0]-offset[0]-2,bb[2]-offset[0]+2),ylim=(bb[1]-offset[1]-2,bb[3]-offset[1]+2));ax.ticklabel_format(style='plain',useOffset=False);ax.tick_params(labelsize=6)
 save(fig,'C','Street-scale benefits and remaining gaps in the real geographical domain','Predeclared H08 roughness, empirical quality, V2,60 retained vectors. Road corridors are built from actual IGN centerlines, clipped to the model fluid domain;1m polygonization is geometry support, not hydraulic resolution. Gray polygons show source buildings; thin lines are source roads; black dots are velocity-support positions, not camera sites. Maps have matched extent, error scale and gain scale. These are controlled numerical benefits, not measured event velocities or safety classes.','street_segment_reconstruction_metrics.csv;spatial_information_gap_summary.csv;map_scope.json')
 pd.DataFrame(contracts).to_csv(OUT/'figures/figure_contracts.csv',index=False);write('figures/captions.md','\n\n'.join('## Engineering Figure '+r['figure']+'\n\n'+r['caption']+'\n\nSource: '+r['source_tables'] for r in contracts))
 from PIL import Image
 contact=Image.new('RGB',(1200,2040),'white')
 for i,letter in enumerate('ABC'):
  im=Image.open(OUT/f'figures/Engineering_Figure_{letter}.png').convert('RGB');im.thumbnail((1200,670));contact.paste(im,((1200-im.width)//2,680*i))
 contact.save(OUT/'figures/contact_sheet.png')

def manuscript():
 comp=pd.read_csv(OUT/'tables/engineering_configuration_comparison.csv');main=comp[(comp.total_budget==60)&(comp.resource=='effective')&(comp.quality=='empirical')&(comp.method=='V2')].set_index('mobile_fraction');held=pd.read_csv(OUT/'tables/grouped_configuration_evaluation.csv');h=held[(held.total_budget==60)&(held.resource=='effective')&(held.quality=='empirical')&(held.method=='V2')&(held.split=='leave_one_process')];quality=pd.read_csv(OUT/'tables/quality_quantity_response.csv');eq=pd.read_csv(OUT/'tables/equivalent_observation_quantity.csv');anc=pd.read_csv(OUT/'tables/independent_anchor_reconstruction.csv');anc=anc[anc.method=='V2'];av={}
 for condition,g in anc.groupby('condition'):
  if condition=='independent_velocity_anchor':g=g[g.anchor_sd==.01]
  av[condition]=g.groupby('history').gain.mean().mean()
 matched=pd.read_csv(OUT/'tables/common_unobserved_street_benefits.csv');street=matched[(matched.case=='H08_roughness')&(matched.total_budget==60)&(matched.resource=='effective')&(matched.quality=='empirical')&(matched.method=='V2')&(matched.target_group=='common_unobserved_all_mixtures')].set_index('mobile_fraction');resource30=comp[(comp.total_budget==30)&(comp.resource=='effective')&(comp.quality=='empirical')&(comp.method=='V2')].sort_values('mean_gain',ascending=False).iloc[0]
 title='Beyond coverage: Information loss and resource allocation trade-offs in mobile visual sensing for urban flood flow reconstruction'
 allocation=f'''### 4.4 Monitoring resource allocation under uncertainty

We reran 2,480 fixed–mobile allocations across eight hydraulic histories and 22 process/background combinations. Observation shares of0,25,50,75 and100% were implemented by selecting actual observations before updating the state, not by averaging endpoint reconstructions. At60 retained observations, empirical errors and V2, the process-equal mean EPE gains were {100*main.loc[0,'mean_gain']:.2f}% for fixed-only, {100*main.loc[1,'mean_gain']:.2f}% for mobile-only and {100*main.loc[.5,'mean_gain']:.2f}% for an equal mixture. The respective worst declared cases were {100*main.loc[0,'worst_case_gain']:.2f}%, {100*main.loc[1,'worst_case_gain']:.2f}% and {100*main.loc[.5,'worst_case_gain']:.2f}%. The mixture reduced reliance on either strategy's favourable process conditions, without being optimal for every individual case.

The preferred proportion depends on the engineering objective. The equal mixture maximized mean gain and the worst-case gain in this empirical60-vector comparison. A25% mobile allocation instead minimized maximum retrospective selection regret, to {100*main.loc[.25,'max_regret']:.2f} percentage points, compared with {100*main.loc[.5,'max_regret']:.2f} points for the equal mixture. At30 vectors, the highest mean-gain option used {100*resource30.mobile_fraction:.0f}% mobile observations. Ideal-error comparisons also selected different shares for different objectives. These results support a set of conditional candidates rather than a prescribed universal50:50 rule.

Whole-process transfer was assessed retrospectively: a mixture was selected using only the other histories, then evaluated on all backgrounds of the excluded history. Mean-gain selection produced an average held-out gain of {100*h[h.criterion=='mean_gain'].test_mean_gain.mean():.2f}%, with mean selection regret {100*h[h.criterion=='mean_gain'].test_mean_regret.mean():.2f} percentage points. Maximum-regret selection gave a different transfer trade-off. A separate analysis trained only on H06–H11 and evaluated J01/J02 together outside training. All histories were already exposed before this study, so these are grouped transfer controls, not prospective blind field tests. FigureA reports mean benefit, worst case and regret separately; no arbitrary weighted utility combines them.

Attempted-vector budgets retain rejection and therefore differ from retained-vector budgets. Neither is a measured construction, camera-count or vehicle-operation cost. Resource decisions should compare the appropriate acquisition objective before choosing a mixture. Budgets120 are compared only within the common six H histories; J histories do not supply a120-vector retained pool. This avoids attributing a changed process set to a larger budget.
'''
 qualitytext=f'''### 4.5 Observation quality versus quantity

The quality–quantity study uses64 actual image-chain interventions: two histories, four nested observation counts and eight source replacement conditions, with common query identifiers and the frozen sparse source updater. O5 denotes operational rendered-image estimates; O1 supplies actual displacement with true pose and surface; O0 supplies ideal material motion. Ideal-displacement and pose/surface interactions are retained separately, so these conditions are not forced into a monotone quality ladder. Calibration, poses and geometry are never chosen using final reconstruction errors.

Improved measurements did not automatically produce a large state benefit. At30 observations, CEUS_H06 O5 produced an EPE gain of about−0.0094%, versus0.0010% with O1; CEUS_H07 changed from approximately−0.0131% to0.0096%. Ideal O0 gains remained small under the same conservative updater. Doubling quantity was not uniformly beneficial across source conditions. These differences quantify the realized benefit of interventions within the frozen observation-transfer mechanism, not the full potential of a better future estimator. In particular, the H04-derived bias and covariance model is held fixed in the primary quality comparison; ideal measurements need not match that error model. An empirical-error condition exceeding an ideal condition therefore does not mean that adding noise is useful.

Equivalent counts are discrete experimental statements: the minimum tested O5 count that attains a specified target gain, using only15,30,60 and120. Of {len(eq)} target/count comparisons, {int((eq.status=='NOT_REACHED_WITHIN_TESTED_RANGE').sum())} did not reach the target within the tested O5 range. No untested count was extrapolated and nonmonotone responses were retained. For engineering use, these are error- and updater-specific resource trade-offs, not an exchange rate between camera price and measurement count.

Independent reference information was tested on actual H08/H09 and J01/J02 flow fields, with matched anchor positions and intervals. The controlled visual error contains a common camera-bias mode and independent0.01 m/s noise; the shared scale comes from the historical H04 model. Thirty mobile observations alone gave a process-equal mean gain of {100*av['mobile_only']:.2f}%. Adding eight exact same-source repetitions gave {100*av['same_source_exact_repeat']:.2f}%, because their repeated errors were explicitly correlated. Adding eight ordinary fixed observations sharing the camera-bias mode gave {100*av['ordinary_fixed_shared']:.2f}%; independent-error velocity anchors at the same extra supports with0.01 m/s noise gave {100*av['independent_velocity_anchor']:.2f}%. Additional0.001 and0.05 m/s anchor conditions quantify precision sensitivity. Ordinary fixed imagery is therefore not automatically equivalent to an independent instrument. This is a controlled capacity comparison using declared per-source covariance, not new field calibration or the same error family as the empirical allocation study.

Real visual experiments provide qualified cross-support. Three Liège layouts were reconstructed with15,30 and60 nested source observations on a fixed spatial holdout; counts did not guarantee a common response across layouts and methods. In BFHGO3, nominal4,10 and20 s source sampling was assessed on the same complete local targets with40 s blocked holdouts and2 s support guards. Phi0 showed a comparatively small sampling response, while Phi50/Phi100 lost more benefit as sampling was thinned. Thus count and revisit investment must match the process and target, including source representativeness and temporal availability. FigureB retains these differences rather than imposing a universal saturation curve.
'''
 spatial=f'''### 4.6 Street-scale reconstruction benefits

We partitioned the actual geographical fluid domain using source IGN road centreline corridors, limited by fluid-domain visibility and building constraints. Existing road features are divided into segments of at most20 m. Corridor polygons use1 m geometry polygonization; this does not change the hydraulic mesh and is not a surveyed carriageway width. The controlled J geometry uses explicitly defined free-street corridors. All street statistics preserve the frozen sampled background-wet state-node assignments and area–time supports; unrepresented or background-dry streets are not certified by these errors. This yields34,920 configuration/street rows, including units without sampled target nodes. EPSG2154 products and WGS84 GeoJSON retain the geographic mapping for Rive-de-Gier.

The representative map condition is declared independently of gain: H08 roughness, empirical errors, V2 and60 retained vectors, comparing fixed, mobile and50% mixed observations. Relative to fixed-only, the mixture reduced the equal-unit street EPE P90 from {main.loc[0,'street_error_p90']:.4f} to {main.loc[.5,'street_error_p90']:.4f} m/s in the process-aggregated comparison. Street gains remain heterogeneous; geometry, direct sampling and remaining error are mapped separately in FigureC.

To avoid comparing different unobserved target sets, we evaluated the same corridors that were unobserved under every tested mixture. In the declared H08 condition, S10/S11 contain10 sampled target nodes. Their background EPE was {street.loc[0,'background_EPE']:.6f} m/s; fixed-only, mobile-only and mixed reconstructions gave {street.loc[0,'EPE']:.6f}, {street.loc[1,'EPE']:.6f} and {street.loc[.5,'EPE']:.6f} m/s, respectively. The mixed gain on that identical never-directly-observed target support was {100*street.loc[.5,'gain']:.2f}%. A second fixed-blind target mask uses all streets without fixed observations and remains identical when testing mobile and hybrid updates. These comparisons show state-information transfer beyond the direct velocity-support footprint without confusing increased observation incidence with an easier target subset.

All maps distinguish direct support, hydraulically connected but unobserved streets and remaining error. Hydraulic-distance and observation-age groups are explanatory summaries. Because the reconstructor is offline, improvements at targets with no past observation can reflect later observations; they are not demonstrations of causal real-time propagation. Near-zero street background errors are reported with absolute EPE and component errors. Aggregate gains are computed from pooled absolute losses, rather than averaging unstable local relative ratios. High-error quartiles are reference-based post-evaluation labels and never enter monitoring selection. No traffic safety, evacuation or water-depth performance is inferred from these velocity products.
'''
 methods='''### 3.7 Engineering allocation, quality and street evaluation

The engineering protocol was frozen before allocation results were inspected. Five fixed/mobile proportions were crossed with retained and attempted budgets, ideal and H04 empirical-block errors, and the frozen V1/V2 state updates. Nested seeded sampling preserves actual intervals, clip identity and within-source errors. Hybrid designs are rerun from their combined measurements; endpoint predictions are never blended. A cached mean-update implementation is numerically tested against the original frozen update, and no new observation-value predictor is introduced.

Hydraulic histories are the aggregation units, after averaging background conditions within each history. Worst cases and negative-case fractions describe the declared design set, not field-event probabilities. Mean gain, worst-case gain, mean regret and maximum regret remain separate objectives. Grouped selection excludes the entire held-out history; a further H-to-J contrast excludes both controlled-geometry histories together. Original single-site fixed and moving schedules are retained as transparent baselines, not globally optimized networks. Results are conditional on these reasonable source layouts; the study does not certify an optimal fixed network.

Quality interventions share original source query IDs and use the same sparse source updater. Actual-image, ideal-motion, pose and surface changes are reported as source-defined controls with interactions. The independent-anchor experiment reuses the frozen background covariance and Gaussian update family, with declared controlled per-source noise covariance. Same-source duplicate errors remain fully correlated; ordinary fixed and independent anchors use identical added supports. Noise assumptions are explicit and not fitted to test errors. Visual references in the real laboratory sensitivity remain B-grade, while numerical fields and anchors remain C-grade capacity evidence.

Historical coverage is renamed unique observed target-node fraction. Area-weighted coverage represents sampled target supports, not a known optical footprint or the complete native wet domain; actual optical-footprint coverage is unknown. Temporal coverage uses unions of actual intervals. Street units derive from geographic roads and fluid-domain visibility. All street assignments, areas, lengths, support weights, arrays and reconstruction metrics are saved. Reference error strata, alignment and update-size diagnostics remain post-evaluation only. Source costs are not monetized. The evaluation domain is the frozen sampled background-wet support; newly flooded background-dry streets and units without effective targets remain unverified.
'''
 discussion=f'''## 5. Discussion

### 5.1 Investment priorities depend on the information bottleneck

Monitoring resources should first address the bottleneck that prevents a measurement from correcting the current background. Increasing same-source count cannot remove a common state–measurement ambiguity. The field reconstruction control shows a distinct increment from independent-error anchors beyond the same-support ordinary-camera increment; repeated identical measurements add essentially no information when their covariance is represented correctly. In contrast, improving motion or geometry alone produced very small realized benefits in the conservative actual-image pipeline. This points to joint calibration of measurement bias, support mapping and state-update strength, rather than a guarantee that camera precision alone will improve reconstruction. The study does not establish actual purchase costs or a universally preferable instrument.

### 5.2 Hybrid configurations provide conditional resilience

In the60-vector empirical comparison, a50% mobile share improved mean and worst-case gains over either pure strategy. A25% mobile share reduced the worst selection regret further, while a smaller total budget favoured a different mean-gain allocation. The engineering implication is to preserve alternatives aligned with the decision objective, rather than combine them using unverified utility weights. Whole-process transfer supports retrospective robustness, but cannot certify deployment in an unobserved flood with unknown error structure. The primary fixed configuration is the frozen single-site source layout; more extensive fixed-site network optimization could change the trade-offs, so claims remain conditional on tested layouts.

### 5.3 Street information gaps connect coverage and reconstruction value

The maps show which street supports receive observations and which benefit indirectly through the reconstruction model. Comparing the same never-observed corridors avoids attributing target-set changes to improved information transfer. Street-error tails and fixed-blind supports provide engineering objectives that global EPE can miss. They also expose the limits of node coverage: the historical35.59%/64.41% figures are candidate-node fractions, not surveyed inundated area. Spatial and interval-weighted target-support coverage is separately reported. Neither coverage nor a small final error alone establishes a correct physical observation process.

### 5.4 Relation to monitoring-network research

Population-oriented mobile/static sensing (Hou et al.,2025), flood observation timing (Dasgupta et al.,2021), multi-objective coastal water-level sensor placement (Tien et al.,2023) and risk-based network expansion (Brelsford et al.,2026) already establish that monitoring design depends on its objectives. Gaussian-process information selection and robust submodular selection also have mature theoretical foundations (Krause et al.,2008a,b). The present increment is the measured link among mobile visual errors, shared-error independence, fixed/mobile combinations and dynamic velocity reconstruction at named street supports. Pareto analysis, regret and marginal-benefit equations are evaluation tools, not claimed mathematical innovations. The linked krause08a paper is the near-optimal GP placement study; robust submodular selection is krause08b.

### 5.5 Scope and limitations

Physical experiments supply source visual references rather than dense instantaneous instrument truth. Numerical city forcing, generated camera motion and independent anchors are controlled tests. CE coordinates, BFH forcing tails and surface/depth representativeness retain their historical qualifications. Main reconstructions are offline and do not jointly update conservative hydraulic variables. No new actual vehicle observations, human annotations or external MARV image pair is introduced. V2's historical real-domain value-prediction failure remains in the supplement and is not used to block a bounded mechanism interpretation. The engineering protocol was retrospective and the source histories were exposed. Unknown field calibration, camera costs and deployment constraints prevent a universal investment rule or safety claim. Author declarations, permanent data deposit and current publisher formatting still require final author review.
'''
 conclusion='''## 6. Conclusions

Observation count and coverage should be treated as resource descriptors, not direct proxies for hydraulic information. Under the tested empirical60-vector designs, mixed sensing improved average and worst-case reconstruction, while the maximum-regret objective selected a different allocation. Quality–quantity responses were nonmonotone and error-model dependent. Independent-error constraints supplied information beyond same-source repetition, with precision-dependent benefits in controlled actual fields. Named street supports gained information even without direct measurements, while remaining gaps persisted. A defensible monitoring sequence is to establish trustworthy timing, geometry and error/support calibration; assess whether shared ambiguity requires independent information; then compare fixed/mobile allocations on held-out process groups and street-level targets. The study provides bounded quantitative candidates and reproducible maps, rather than a universal sensing share, a monetary procurement rule or operational field certification.
'''
 old=(FINAL/'manuscript/CEUS_FINAL_manuscript_en.md').read_text(encoding='utf8')
 def section(pattern,end):
  return old.split(pattern,1)[1].split(end,1)[0]
 intro=section('## 1. Introduction','## 2. Experimental data');data=section('## 2. Experimental data and numerical scenarios','## 3. Methodology');method=section('## 3. Methodology','## 4. Results');result=section('## 4. Results','## 5. Discussion');parts=re.split(r'(?=### 4\.)',result);r41=next(x for x in parts if x.startswith('### 4.1'));r42=next(x for x in parts if x.startswith('### 4.2'));r43=next(x for x in parts if x.startswith('### 4.3'));r44=next(x for x in parts if x.startswith('### 4.4'));r45=next(x for x in parts if x.startswith('### 4.5'))
 # Detailed failed-predictor scores remain auditable in supplement, not the organizing result.
 r42=re.sub(r'The original predictive failure persists\..*?Figure5 and supplementary common-engine controls preserve this failure\.','Cross-domain observation-value prediction remains unreliable; full scores and negative results are retained in SupplementS1. Monitoring configurations here are compared by actual retrospective losses, without using that predictor to claim operational reliability.',r42,flags=re.S)
 foundation=r41+r42+r43.replace('### 4.3 Shared ambiguity and noisy independent information','#### Shared ambiguity and independent information')+r44.replace('### 4.4','### 4.3')+r45.replace('### 4.5 Freshness, spatial barriers and reference sensitivity','#### Observation freshness, barriers and numerical sensitivity')
 abstract=f'''Mobile visual observations can expand flood monitoring without necessarily improving dynamic flow reconstruction. We combine source-supported urban hydraulic experiments, geographical and controlled numerical scenarios, actual generated-image measurements and frozen fusion updates to explain this distinction and evaluate monitoring investments. Matched-budget and age controls show that update direction, amplitude and spatiotemporal support must complement current background error. Shared same-source errors leave identifiable gaps that more repeated vectors cannot resolve. We then rerun2,480 fixed/mobile allocations, quality–quantity interventions and independent-anchor field controls. With60 retained empirical-error observations, an equal mixture yields a process-equal mean EPE gain of {100*main.loc[.5,'mean_gain']:.2f}%, compared with {100*main.loc[0,'mean_gain']:.2f}% for fixed-only and {100*main.loc[1,'mean_gain']:.2f}% for mobile-only; a25% mobile share minimizes maximum retrospective regret. Gains from image-quality improvements depend on the frozen transfer mechanism, and equivalent counts can be unattainable within the tested range. Independent-error anchors provide an increment beyond correlated repetition. Geographic street analysis identifies benefits on the same never-observed corridors and persistent information gaps. These results support objective-dependent investment and fixed/mobile allocation, with limits from visual reference semantics, controlled forcing, retrospective evaluation and absent real mobile-platform certification.'''
 en='# '+title+'\n\n## Abstract\n\n'+abstract+'\n\nKeywords: urban flood; mobile visual sensing; resource allocation; observation independence; street information; reconstruction\n\n## 1. Introduction\n'+intro+'\nThis study further translates the mechanism into three engineering questions: how to allocate fixed and mobile observations at a common budget, when quality improvements can substitute for quantity, and which streets receive indirect information. We evaluate these questions using actual new state updates and spatial supports rather than adopting coverage as the objective.\n\n## 2. Experimental data and numerical scenarios\n'+data+'\n## 3. Methodology\n'+method+methods+'\n## 4. Results\n'+foundation+allocation+qualitytext+spatial+discussion+conclusion+'\n## Data, code and author declarations\n\n'+(FINAL/'manuscript/data_availability_statement.md').read_text(encoding='utf8')+'\n\nThe new engineering module is stored separately, with standalone metric readback and actual EPSG2154 map products. Primary source licences and the historical failed controls remain unchanged. Author names, funding, CRediT, competing interests, final AI disclosure and permanent archive identifier must be author-confirmed before submission.\n\n## References\n\n'+old.split('## References',1)[1]
 refs=[];bib=(FINAL/'manuscript/references.bib').read_text(encoding='utf8')
 for i in [2,3]:
  z=json.loads((OUT/f'metadata/literature_{i}.json').read_text(encoding='utf8'))['message'];authors=' and '.join(a['family']+', '+a.get('given','') for a in z['author']);year=z['published']['date-parts'][0][0];refs.append(f'{authors} ({year}). {z["title"][0]}. {z["container-title"][0]}. https://doi.org/{z["DOI"]}');bib+=f'\n@article{{engineering{i},author={{{authors}}},title={{{z["title"][0]}}},year={{{year}}},doi={{{z["DOI"]}}}}}\n'
 refs+=['Krause, A., Singh, A., & Guestrin, C. (2008a). Near-Optimal Sensor Placements in Gaussian Processes: Theory, Efficient Algorithms and Empirical Studies. JMLR9,235–284. https://www.jmlr.org/papers/v9/krause08a.html','Krause, A., McMahan, H. B., Guestrin, C., & Gupta, A. (2008b). Robust Submodular Observation Selection. JMLR9,2761–2801. https://www.jmlr.org/papers/v9/krause08b.html'];en+='\n\n'+'\n\n'.join(refs);write('manuscript/CEUS_engineering_manuscript_en.md',en);write('manuscript/references.bib',bib+'\n@article{krause08a,title={Near-Optimal Sensor Placements in Gaussian Processes: Theory, Efficient Algorithms and Empirical Studies},author={Krause, Andreas and Singh, Ajit and Guestrin, Carlos},journal={JMLR},year={2008},volume={9},pages={235--284},url={https://www.jmlr.org/papers/v9/krause08a.html}}\n@article{krause08b,title={Robust Submodular Observation Selection},author={Krause, Andreas and McMahan, H. Brendan and Guestrin, Carlos and Gupta, Anupam},journal={JMLR},year={2008},volume={9},pages={2761--2801},url={https://www.jmlr.org/papers/v9/krause08b.html}}')
 write('manuscript/engineering_results_en.md',methods+allocation+qualitytext+spatial+discussion+conclusion)
 write('manuscript/Supplement_S1_historical_prediction_failure.md','The original failed predictive hypothesis is preserved without relabelling.\n\n'+(FINAL/'reports/E1_information_loss_mechanism_zh.md').read_text(encoding='utf8')+'\n\nOriginal frozen numerical V2/V1 rank correlations:0.854286/0.885283; real six-layout V2:0.283169, negative specificity0, accepted design nonpositive point-estimate fraction72.22%. These are dependent designs with source visual-reference uncertainty, not field harm probabilities.\n\nEngineering selection uses whole-process retrospective losses on other processes, not the failed predictor or reference-dependent alignment inputs.')
 chinese_reports(main,h,anc,av,eq,street,resource30)

def chinese_reports(main,held,anc,av,eq,street,resource30):
 def shorttable(d):return '| '+' | '.join(d.columns)+' |\n| '+' | '.join(['---']*len(d.columns))+' |\n'+'\n'.join('| '+' | '.join(f'{x:.6g}' if isinstance(x,(float,np.floating)) else str(x) for x in row)+' |' for row in d.itertuples(index=False,name=None))
 allocation_table=main.reset_index()[['mobile_fraction','mean_gain','worst_case_gain','mean_regret','max_regret','street_error_p90']]
 text=f'''# 超越观测覆盖：城市洪涝流场重建中移动视觉感知的信息损失与资源配置权衡

## 摘要

移动视觉可以增加城市洪涝观测，但覆盖扩大并不直接代表水动力状态改善。本文在既有真实实验视觉参考、真实城市几何下的受控流动、实际生成影像与独立受控街道基础上，将信息损失机制转化为资源配置试验。实际运行2480种固定—移动组合、64项质量—数量干预、96项独立锚点场恢复及27项真实实验资源对照。60个有效观测、经验误差与V2条件下，过程等权平均收益为纯固定{100*main.loc[0,'mean_gain']:.2f}%、纯移动{100*main.loc[1,'mean_gain']:.2f}%、均衡混合{100*main.loc[.5,'mean_gain']:.2f}%。平均收益与最大选择损失目标选择不同混合比例。质量改善在保守更新器下可能只有很小实际收益；同源重复不能替代独立误差约束。地理街段评价进一步定位了间接受益的共同未观测街段和仍然存在的信息缺口。结论是面向过程、误差、支持与工程目标的限定配置依据，不是统一设备采购规则、实时安全系统或真实移动平台认证。

## 1 引言

监测网络需要在持续局部观测、移动空间补充、测量可靠性和有限资源之间取舍。已有覆盖优化、多目标水位传感器布设和稳健选点研究为此提供基础，但不能直接把覆盖率当作动态流速重建价值。本文区分测量精度、独立有效信息和对当前背景误差的实际修正，回答三个关联问题：如何组合固定与移动；改善质量能否替代增加数量；哪些街段获得信息增量。创新不在于Pareto、边际收益和选择损失公式本身，而在于把视觉误差、共享偏差、动态水动力背景和命名街段放在同一可复算框架中比较。

## 2 数据与实验

Liège为八布局已发表稳态视觉平均场，CO曾用于开发，CE坐标矛盾保留。BFHGO3为三个HLSS工况及两个局部2秒PIV速度支持，0.04秒原始行不能作为独立瞬时样本；入流尾段仍有条件假设。原研究已证明这些速度参考具有局部重建信息价值，但B类视觉参考不等于密集独立仪器真值。

H06–H11为已暴露真实城市地理模型中的六种受控非稳态过程，背景包括幅值、延时和糙率误差。J01/J02为另一独立受控街道几何，不能称第二真实城市。新增模块不生成新的水动力过程、不训练新网络、不增加人工标注。固定和移动候选来自原冻结布局及日程，而非按测试误差选点。主重建为离线任务；少量年龄统计只描述过去观测可用性，不改变其离线性质。

## 3 方法

### 3.1 固定—移动组合

在30、60以及候选支持足够时120向量预算下，移动比例取0、25%、50%、75%、100%。每个配置从实际观测集合重新融合，不能对两个端点预测线性加权。分别比较同有效数量和同尝试次数，保留拒测影响。H04经验块与源clip身份保持，未人为制造大量独立误差。各组件采用固定随机种子嵌套前缀，因此数量变化不是根据参考挑选位置。相同向量数不是相同硬件、人工或车辆成本。

更新器沿用冻结V1/V2的状态更新代数，数值实现与原函数逐值测试一致。质量条件比较保持主误差模型，因而理想数据可能与原偏差/协方差假设不匹配，不能把经验误差偶然胜过理想条件解释为噪声有利。平均收益先在同一过程内平均背景，再对过程等权；最差值和负收益比例是声明设计集描述，不是事件发生概率。平均、最差、平均选择损失及最大选择损失独立评价，不合成为人为总分。

按完整水动力过程留出，在其他过程上选择配置后评价目标过程；另用H组选择、J组整体评价。因为历史结果已经暴露，这属于回顾性迁移，不是前瞻盲测。120预算只与同样具备120池的六个H过程比较，避免样本集变化造成虚假数量效应。

### 3.2 质量—数量与锚点

在H06/H07实际生成影像中，15、30、60、120个共同query支持对应O0理想运动、O1真实位姿/水面、O2估计位姿真实水面、O3背景水面、O5实际操作估计及三个交互条件。替换含义按原资料，不强制单调质量排序。等效数量只指达到指定目标的最小已测试数量；未达到则记录未达到，不外推。

在H08/H09和J01/J02幅值/糙率场中，以30移动观测为基础，比较加8条完全相同源误差重复、8条普通固定观测和8条独立误差速度锚点。普通固定和独立锚点支持完全相同，前者保留共同相机偏差，后者采用0.001、0.01、0.05 m/s声明噪声。重复数据共享noise_id并保留完全相关似然，不把同一测量误认为独立信息。该对照沿用冻结背景协方差与高斯更新框架，按声明源误差扩展R；是数值容量，不是新增现场仪器或新价值预测器。

### 3.3 地理街段及覆盖

使用实际IGN道路中心线、建筑和模型可通流区域，按可见关系构建不跨障碍的街道走廊，中心线片段最长20米。1米多边形化用于几何评价单元，不是重新计算水动力网格，也不是实测车道宽度。保留街段ID、原道路ID、名称、长度、走廊面积、节点、支持权重及来源文件。

历史35.59%和64.41%是去重观测目标节点/候选目标节点，不能称全湿域面积覆盖。新增面积和时空覆盖仍明确为代表性目标支持；实际光学窗口面积未知。时间支持采用区间并集。逐街段误差保持冻结采样背景湿域的面积—时间权重；背景干燥、新淹没及无有效目标街段不因本评价获得认证，缺失保留；近静水背景首先看绝对误差，汇总时先合并绝对误差再计算收益。共同未观测和纯固定盲区采用一致掩膜比较，各自没有改变目标集合。高误差分位组只用于事后评价，不输入部署选择。

## 4 结果

### 4.1 真实速度信息与信息损失

原BFH完整预定支持在条件下改善9.257%–57.622%，Liège有明确但异质的视觉均值留出证据。移动视觉的实际误差、物理代表性、支持传递及保守更新会损失这些信息。更新方向与幅度需共同匹配当前背景误差；旧观测在H08改善、H09减益，不能简化为旧数据方向更正确。共享状态—测量偏差存在二维共同零空间，单标量约束不足以全部解除，锚点噪声仍限制恢复。原V2预测失败完整保留在补充材料，不再主导机制论文组织。

### 4.2 资源配置的条件收益

本轮2480个组合结果中，60有效向量、V2经验误差条件的过程等权结果如下。比例单位为移动份额，收益/损失为无量纲，P90单位m/s。

{shorttable(allocation_table)}

均衡混合的平均收益和最差值在本条件中较好，但25%移动份额的最大选择损失更小，为{100*main.loc[.25,'max_regret']:.2f}个百分点；50%为{100*main.loc[.5,'max_regret']:.2f}个百分点。30向量的平均收益最优份额为{100*resource30.mobile_fraction:.0f}%移动。理想误差下不同目标也选出不同配置，因此不能宣称50:50普适。完整过程留出的平均收益选择结果为{100*held[held.criterion=='mean_gain'].test_mean_gain.mean():.2f}%，平均损失{100*held[held.criterion=='mean_gain'].test_mean_regret.mean():.2f}个百分点。等尝试次数另表保留实际拒测和有效数量，不能与等有效数量混为一谈。

### 4.3 质量投入并非必然替代数量

在固定保守更新器下，30个观测时H06实际O5约−0.0094%，O1约0.0010%；H07分别约−0.0131%和0.0096%。即使理想运动也只有很小收益，表明需要检查偏差标定、观测算子和状态修正闭环，而不是仅增加向量或只承诺提高像素精度。不同替换、数量和交互响应并非单调。

{len(eq)}项等效数量比较中，有{int((eq.status=='NOT_REACHED_WITHIN_TESTED_RANGE').sum())}项在O5最大120观测内不能达到目标。这是明确范围内的实测响应结论，不意味着无限增加观测永远无效，也不是设备价格兑换比例。

控制误差场中，V2的30移动观测平均收益{100*av['mobile_only']:.2f}%，加同源完全重复仍为{100*av['same_source_exact_repeat']:.2f}%；加普通固定观测为{100*av['ordinary_fixed_shared']:.2f}%，相同新增支持上的0.01 m/s独立锚点为{100*av['independent_velocity_anchor']:.2f}%。额外信息既可能来自新位置，也可能来自不同误差来源，二者通过支持匹配区分。该高收益不能与另一经验误差族直接当作投资回报排序，更不是现场承诺。

Liège三个布局的嵌套空间观测和BFH三个工况的因果采样对照支持过程依赖性：部分工况对重访稀疏敏感，另一些变化较小。真实实验提供B级交叉支持，不是新的真实移动相机实验。

### 4.4 街段级实际信息增量

共保存34920条配置—街段记录。代表性H08糙率场在60向量、经验误差、V2下，所有配置都未直接观测的S10/S11均属R BARTHELEMY BRUNON，包含10个实际目标节点，背景EPE为{street.loc[0,'background_EPE']:.6f} m/s。纯固定、纯移动、均衡混合分别恢复到{street.loc[0,'EPE']:.6f}、{street.loc[1,'EPE']:.6f}、{street.loc[.5,'EPE']:.6f} m/s；混合方案在相同共同盲区改善{100*street.loc[.5,'gain']:.2f}%。因此这里的信息增量不是因为更换了“未观测区域”定义。

纯固定未覆盖的S09/S10/S11另作为固定盲区，保持相同目标比较。六组EPSG2154图层及WGS84 GeoJSON展示原始支持、背景误差、固定/移动/混合改善和剩余缺口。源道路和模型流动具有地理对应，不能把模拟收益称为实测洪灾街段速度。高误差/高速度描述也不能延伸为车辆安全、疏散或水深预测。

## 5 讨论：监测系统应优先改善什么

第一，建立可解释时间、尺度、坐标和观测算子，联合校准测量偏差及其传递。实际图像对照说明，单独提高图像或几何质量并不保证原融合器显著改善，因此应先识别测量和更新机制的共同瓶颈，再扩张采集量。

第二，若存在同源共同偏差，应考虑能够约束该模式的独立参考。增加普通固定相机不自动获得独立物理锚点，同一视频重复也不自动增加独立信息。锚点的精度、空间时间支持及独立性要分别说明。本轮只是声明误差下的容量证据。

第三，按工程目标保留混合配置候选，而非指定唯一份额。平均收益、最差情景及最大选择损失会给出不同答案；较小预算下纯移动也可能平均更好。原固定单点与路径是合理冻结对照而非优化过的全部固定网络，进一步固定站点优化可能改变权衡，但不据此自动展开新周期。

第四，将投入指向具体信息缺口。共同未观测街段、固定盲区和高绝对误差街段比简单覆盖率更能表达目标。参考依赖误差、方向和幅度只供事后解释，不为部署提供不可获得的真值输入。离线重建在没有过去观测的目标上仍可能使用未来资料，不能称实时信息传播。

已有多目标水位传感器、风险导向网络扩展、互信息和稳健选点研究分别解决成熟问题；本文新增的是移动视觉误差、误差独立性、混合资源与动态速度街段信息之间的实证连接。krause08a为GP互信息选点，Robust Submodular Observation Selection为krause08b，引用明确区分。

## 6 结论与适用范围

有限资源应优先用于解除信息瓶颈，再按目标比较质量、数量和混合配置。当前证据支持条件性工程候选，不支持普适最优份额、实际货币成本收益、可靠实时观测价值预测或已认证车载测速。物理实验视觉参考、真实地理数值模型、受控相机和独立误差锚点的证据边界保留。原v2.3-FINAL结果不覆盖，F3外部移动参考仍受阻，未新增DOI。本轮完成后进入作者定稿、正式存档与投稿准备，不自动延伸新版本。

## 数据、代码和声明

独立复算入口为本模块src/readback.py；工程入口run_ceus_engineering.py。原数据引用、许可、作者声明及AI辅助披露延续旧稿并需作者确认。英文稿、图A–C、参考文献、GIS及完整参数均在本模块单独保存。
'''
 write('manuscript/CEUS_engineering_manuscript_zh.md',text)
 report='''# 工程应用实际执行报告

本轮在原冻结提交基础上新增轻量工程分析，不覆盖v2.3-FINAL。实际重新运行2480个组合、64项源图像质量—数量、96项独立锚点场恢复、27项真实实验资源敏感性；不重新求解水动力、不训练网络、不新造人工标签。建立34920条街段结果，所有预测、观测输入、参考、权重及街段支持可直接读取。

原J01/J02覆盖为候选目标节点去重比例，不是全湿域或光学面积覆盖。本轮同时报告代表性目标面积和区间并集时空支持，未知实际光学足迹保留缺失。

工程认识、表格及限制见以下完整中文研究稿。该报告区别新增实际计算、历史88项损失复算和历史文件哈希保护。原FAIL/BLOCKED不被工程结果改写。冻结更新器一致性、配置索引唯一、嵌套观测、时间并集、源元数据和独立读回均有实际测试。最终检查数量以validation/independent_readback.json为准。

### 工程建议

1. 先检查测量—观测算子—误差模型闭环；本例纯质量改善下冻结更新器收益很小，不能直接承诺高收益。
2. 共享偏差存在时，独立误差支持比同源重复具有不同信息价值；普通固定不是自动独立锚点。
3. 60有效向量经验V2下50%移动份额平均与最差较好，25%移动份额最大选择损失较小；这是条件候选，非普适配比。
4. 使用共同盲区和固定盲区评价具体街段；近静水采用绝对误差及汇总绝对损失，禁止平均不稳定相对比值。

### 未扩大主张

未量化真实设备、车辆或人工价格；未新增现场移动验证；未宣称实时安全、水深、质量守恒或第二真实城市。全部历史情景已暴露，分组评价为回顾性迁移。独立约束为受控数值噪声试验。原固定站位未经全网优化，工程建议只针对实际测试配置。

''' + text
 write('reports/engineering_execution_report_zh.md',report);write('reports/engineering_implications_synthesis_zh.md',text)
 write('reports/mixed_monitoring_resource_allocation.md','# 固定—移动资源配置\n\n'+shorttable(allocation_table)+'\n\n主要结果：60向量经验V2下50%移动份额的平均与最差收益较好；25%移动份额最大选择损失较小。30向量、理想误差、尝试预算和不同更新器需读取相应条件，不能统一推荐50:50。832项分组迁移决策保持整个过程留出，包含H→J几何对照，均属回顾性。预算是资源代理，不等于价格。')
 write('reports/observation_quality_investment.md', '# 质量与数量投入\n\n64项实际图像替换、56项离散等效数量、96项实际场锚点及27项真实参考资源对照已运行。'+f'\n\n等效数量{len(eq)}项中{int((eq.status=="NOT_REACHED_WITHIN_TESTED_RANGE").sum())}项未在最大测试范围达到目标。'+ '\n\n保守更新器下质量改善收益有限；不得把理想运动/真实位姿当作可立即实现的工程方案。工作误差模型固定，经验误差偶然胜过理想也不说明噪声有益。相同新增支持比较普通固定与独立锚点，重复同源误差保持相关；不能跨误差族比较绝对投资回报。')
 write('reports/street_scale_engineering_benefits.md',f'# 街段信息恢复\n\n实际IGN道路走廊及受控街道共34920条配置—街段记录。H08糙率共同未观测R BARTHELEMY BRUNON的S10/S11背景EPE {street.loc[0,"background_EPE"]:.6f} m/s，固定{street.loc[0,"EPE"]:.6f}、移动{street.loc[1,"EPE"]:.6f}、混合{street.loc[.5,"EPE"]:.6f}。\n\n相同目标掩膜避免未观测集合改变导致偏差。六组GPKG为EPSG2154、GeoJSON为WGS84；J为控制局部米坐标。面积为道路可见走廊描述，统计采用实际节点面积—时间支持，未知光学足迹不伪造。离线模型的年龄诊断不是因果实时传递。')
 write('README_reproduction.md',r'''# Focused engineering implications

The original ceus_final evidence is read-only. New experiment arrays, inputs and metrics are under this module. No large source is redownloaded or replicated. Full execution requires the existing frozen workspace; independent readback requires only included engineering arrays and GIS products.

```powershell
Set-Location "E:\城市流量场重建"
.\.venv-city-v11\Scripts\python.exe run_ceus_engineering.py --stage all --resume
.\.venv-city-v11\Scripts\python.exe run_ceus_engineering.py --verify-only
.\.venv-city-v11\Scripts\python.exe ceus_final/engineering_implications/src/readback.py ceus_final/engineering_implications
```

Stages: audit, allocation, quality-quantity, street-scale, synthesis, manuscript. All scientific results are retrospective controlled evidence, not an online prediction guarantee. Unknown optical area, device/travel costs, field independent-anchor calibration and external mobile imagery remain unknown. The original CEUS scientific acceptance is not upgraded.
''')
 rows=[dict(task=t,status='PASS_LIMITED',scope=s) for t,s in [('audit','88 historical losses, candidate-node coverage semantics and source hashes'),('allocation','2480 actual mixed updates, 832 grouped decisions, no universal optimum'),('quality-quantity','64 source-image,96 anchor and27 physical-visual-reference designs'),('street-scale','34920 rows, same-target blind supports, six geographic map pairs'),('synthesis','80 all-eight-process engineering candidates, separate objectives'),('manuscript','Revised full English/Chinese papers and3 figures; author/archive tasks remain')]];table('task_checklist',rows)

def verify():
 result=subprocess.run([sys.executable,str(OUT/'src/readback.py'),str(OUT)],capture_output=True,text=True);write('logs/independent_readback.log',(result.stdout or '')+(result.stderr or ''))
 if result.returncode:raise RuntimeError('Independent engineering readback failed; inspect validation/independent_checks.csv')
 fullstreet=pd.read_csv(OUT/'tables/street_segment_reconstruction_metrics.csv',dtype={'graph_component_ids':'string'},low_memory=False);fullstreet.to_parquet(OUT/'tables/street_segment_reconstruction_metrics.parquet',index=False,compression='zstd');fullstreet[(fullstreet.total_budget==60)&(fullstreet.quality=='empirical')&(fullstreet.resource=='effective')&(fullstreet.method=='V2')].to_csv(OUT/'tables/street_metrics_representative_comparison.csv',index=False)
 t=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(OUT/'tests'),'-v'],capture_output=True,text=True,cwd=ROOT);write('validation/tests.txt',t.stdout+t.stderr)
 if t.returncode:raise RuntimeError('Engineering contract tests failed')
 old=json.loads((OUT/'metadata/historical_sha256.json').read_text(encoding='utf8'));changed=[p for p,h in old.items() if not (ROOT/p).exists() or sha(ROOT/p)!=h];dump(OUT/'validation/historical_preservation.json',dict(files_checked=len(old),changed=changed))
 if changed:raise RuntimeError('Original v2.3 historical file changed')
 upstream=json.loads((FINAL/'metadata/historical_sha256.json').read_text(encoding='utf8'));upchanged=[p for p,h in upstream.items() if not (ROOT/p).exists() or sha(ROOT/p)!=h];dump(OUT/'validation/upstream_historical_preservation.json',dict(files_checked=len(upstream),changed=upchanged))
 if upchanged:raise RuntimeError('Upstream v2/v2.1/v2.2 frozen input changed')
 d=pd.read_csv(OUT/'tables/mixed_sensing_all_results.csv');q=pd.read_csv(OUT/'tables/quality_quantity_response.csv');a=pd.read_csv(OUT/'tables/independent_anchor_reconstruction.csv');r=pd.read_csv(OUT/'tables/real_experiment_resource_sensitivity.csv');paths={f for df in [d,q,a,r] for f in df.prediction_file};paths|={f for df in [d,q,a,r] if 'input_file' in df for f in df.input_file.dropna()};paths|={str(p.relative_to(OUT)) for p in (OUT/'experiments/contexts').glob('*.npz')};dump(OUT/'metadata/derived_array_manifest.json',{f:dict(sha256=sha(OUT/f),bytes=(OUT/f).stat().st_size) for f in sorted(paths)})
 report=json.loads((OUT/'validation/independent_readback.json').read_text(encoding='utf8'));test_count=int(re.search(r'Ran (\d+) tests',t.stdout+t.stderr).group(1));dump(OUT/'validation/verification.json',dict(readback=report,tests=f'{test_count} passed',historical_files=len(old),upstream_historical_files=len(upstream),historical_changes=len(changed)+len(upchanged),no_new_hydraulic_solver=True,no_field_accuracy_upgrade=True,unknown_optical_footprint_preserved=bool(d.actual_optical_footprint_area_fraction.isna().all())))
 print('ENGINEERING_VERIFY',json.dumps(report),flush=True);return report

def package():
 """A local self-contained readback subset, containing no original large source archives."""
 import zipfile,tempfile
 directory=OUT/'release';directory.mkdir(exist_ok=True);files=set()
 manifest=json.loads((OUT/'metadata/derived_array_manifest.json').read_text(encoding='utf8'))
 files.update(OUT/p for p in manifest)
 for folder in ['src','tests','configs','metadata','tables','maps','figures','reports','manuscript','validation']:
  for p in (OUT/folder).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts and p.name not in ['git_sync.json','package_verification.json','independent_readback.json','independent_checks.csv','recomputed_configuration_losses.csv'] and not p.name.endswith('_completed.json'):files.add(p)
 files.add(OUT/'README_reproduction.md');files.add(OUT/'LICENSE_AND_ATTRIBUTION.md');files.add(ROOT/'run_ceus_engineering.py')
 inventory={str(p.relative_to(ROOT)).replace('\\','/'):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in files};dump(directory/'release_manifest.json',inventory);target=directory/'HydroFlow-CEUS-engineering-evidence.zip'
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
  for rel in sorted(inventory):z.write(ROOT/rel,rel)
  z.write(directory/'release_manifest.json','ceus_final/engineering_implications/release/release_manifest.json')
 dest=Path(tempfile.mkdtemp(prefix='hydroflow_engineering_'))
 with zipfile.ZipFile(target) as z:
  for member in z.infolist():
   if not (dest/member.filename).resolve().is_relative_to(dest.resolve()):raise RuntimeError('Unsafe evidence ZIP path')
  z.extractall(dest)
 for rel,entry in inventory.items():
  if sha(dest/rel)!=entry['sha256']:raise RuntimeError('Extracted evidence mismatch '+rel)
 isolated=dest/'ceus_final/engineering_implications';r=subprocess.run([sys.executable,'-I',str(isolated/'src/readback.py'),str(isolated)],capture_output=True,text=True,cwd=dest);write('logs/isolated_package_readback.log',(r.stdout or '')+(r.stderr or ''))
 if r.returncode:raise RuntimeError('Isolated engineering evidence readback failed')
 result=json.loads((isolated/'validation/independent_readback.json').read_text(encoding='utf8'));dump(OUT/'validation/package_verification.json',dict(status='PASS',files=len(inventory),bytes=target.stat().st_size,sha256=sha(target),independent_readback=result,isolation_directory=str(dest),no_formal_DOI=True));print('ENGINEERING_PACKAGE',target.stat().st_size,sha(target),flush=True)
