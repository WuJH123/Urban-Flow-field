"""Evidence-led figures, manuscript and isolated research bundle."""
from .core import *
import zipfile,tempfile,os

def write(name,text):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text.strip()+'\n',encoding='utf8')
def read(name):return pd.read_csv(OUT/'tables'/f'{name}.csv',low_memory=False)
def md(d):
    return '| '+' | '.join(d.columns)+' |\n| '+' | '.join(['---']*len(d.columns))+' |\n'+'\n'.join('| '+' | '.join(f'{x:.6g}' if isinstance(x,(float,np.floating)) else str(x) for x in r)+' |' for r in d.itertuples(index=False,name=None))

def supplementary():
    # Recompute shared-engine candidate decisions, with all-use, reject and retrospective oracle controls.
    rows=[]
    for name,scope in [('predictive_observation_value','exposed_H06_H09'),('final_independent_validation','exposed_H10_H11'),('lab_predictive_observation_value','laboratory_holdout_noCO_noCE')]:
        d=pd.read_csv(OLD/'tables'/f'{name}.csv')
        if scope.startswith('laboratory'):d=d[~d.history.isin(['CO','CE'])]
        keys=[k for k in ['history','kind','dx','revisit_s','budget','quality','alpha_case'] if k in d]
        for key,g in d.groupby(keys,dropna=False):
            v1=g[g.method=='V1'].set_index('strategy');oracle=max(0.,v1.realized_value_m2_s2.max())
            for method,q in g.groupby('method'):
                selected=q.loc[q.predicted_value_m2_s2.idxmax()];use=selected.predicted_value_m2_s2>0;value=float(v1.loc[selected.strategy,'realized_value_m2_s2']) if use else 0.;rows.append(dict(scope=scope,**dict(zip(keys,key)),scorer=method,update_engine='V1',selected_strategy=selected.strategy if use else 'BACKGROUND',actual_value=value,oracle_value=oracle,regret=oracle-value,always_accept_mean_value=v1.realized_value_m2_s2.mean(),always_reject_value=0.,oracle_is_reference_dependent=True))
    tab('common_engine_policy_controls',rows)
    # Primary external measurements are parsed; depth averages are never silently treated as surface velocities.
    measurements=[];base=OUT/'sources/marv'
    for filename in ['6917b862d4be023233bb135c_TananaADCPoriginal.txt','6917b862d4be023233bb135c_YukonADCPoriginal.txt','62389ff6d34e915b67cc45bc_TananaAdcp.csv','62389ff6d34e915b67cc45bc_NenanaAdcp.csv','664f88a2d34e702fe8747fad_TananaAdcpDepthAndVelocity.csv']:
        p=base/filename
        if not p.exists():continue
        d=pd.read_csv(p,sep='\t' if p.suffix=='.txt' else ',',encoding_errors='replace');u=d['Velocity_East_Component_m_per_s'];v=d['Velocity_North_Component_m_per_s'];speed=np.hypot(u,v);measurements.append(dict(file=filename,n=len(d),speed_min=speed.min(),speed_median=speed.median(),speed_max=speed.max(),quantity='depth-averaged velocity m/s; source XML definition',date_values=';'.join(d.Date.astype(str).unique()) if 'Date' in d else '2021-08-18 from source XML',image_day='2025-07-02' if filename.startswith('6917') else '2021-08-19',pairing_status='not instantaneous: imagery/instrument days differ or exact within-day matching unknown',sha256=sha(p)))
    tab('external_measurement_qualification',measurements)
    p=base/'6238e7e9d34e915b67cc47da_EROSmetadata.csv'
    if p.exists():
        d=pd.read_csv(p);q=d.sort_values('Image Name').head(2).copy();q['access_url']='https://earthexplorer.usgs.gov/';q['selection_scope']='catalogue example only, not yet instrument-overlap certified';q.to_csv(OUT/'metadata/marv_exact_image_access_examples.csv',index=False)
    # Freeze the distinction between prescribed final hypotheses and diagnostic extensions.
    dump(OUT/'metadata/diagnostic_amendments.json',dict(original_protocol_sha256=sha(OUT/'metadata/final_research_protocol.yaml'),extensions=['32 controlled noise draws per anchor setting at repetition4; original single-draw results retained in same arrays','Native amplitude grid sensitivity uses fixed coarse-source observations and coarse covariance; explicitly not an independent sensor record'],new_geography_access=json.loads((OUT/'sources/independent_geography_request.json').read_text(encoding='utf8')),interpretation='diagnostic extensions, not unseen confirmatory hypotheses; no parameter tuning based on gain'))

def figures():
    supplementary();import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MPolygon
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42})
    contracts=[]
    def finish(fig,n,title,evidence,caption):
        fig.suptitle(title,fontsize=11);fig.tight_layout(rect=[0,0,1,.94])
        for ext in ['png','svg','pdf']:fig.savefig(OUT/f'figures/Figure{n}.{ext}',dpi=400,bbox_inches='tight')
        plt.close(fig);contracts.append(dict(figure=n,conclusion=title,evidence=evidence,caption=caption,backend='Python/matplotlib',dimensions='180mm class two-column, editable vector text; PNG400dpi',review_risk='No pixel pseudoreplication; C numerical, B visual and A instrument evidence separated'))
    fig,ax=plt.subplots(figsize=(9,3));ax.axis('off')
    labels=['Coverage / count / age','Measurement + support','Identifiable correction','Update direction + size','Realized state benefit']
    for i,s in enumerate(labels):
        x=.02+i*.2;ax.text(x,.65,s.replace(' / ','\n').replace(' + ','\n+\n'),transform=ax.transAxes,va='center',ha='left',bbox=dict(boxstyle='round,pad=.5',fc='#E1EAF1',ec='#63849A'),fontsize=8)
        if i<4:ax.annotate('',xy=(x+.19,.65),xytext=(x+.145,.65),xycoords='axes fraction',arrowprops=dict(arrowstyle='->'))
    ax.text(.03,.12,'Background-error structure and hydraulic connectivity condition the entire chain.\nReference-based alignment is an explanatory diagnostic, never a predictor input.',transform=ax.transAxes)
    finish(fig,1,'Beyond coverage: information must match the required correction','final_research_protocol.yaml','Conceptual framework. Arrows describe the tested evidence chain, not an assumed positive causal effect.')
    fig,axs=plt.subplots(1,3,figsize=(9,3));geo=json.loads((OLD/'experiments/city/transient/domain_geometry.json').read_text(encoding='utf8'))
    for ax,g,title in [(axs[0],geo,'Rive-de-Gier geographical model\nC controlled forcing'),(axs[1],json.loads((OUT/'experiments/controlled_city/transient/domain_geometry.json').read_text(encoding='utf8')),'Independent controlled streets\nC planar geometry')]:
        ax.add_patch(MPolygon(g['boundary'],facecolor='#DBEAF0',edgecolor='k'))
        for hole in g['holes']:ax.add_patch(MPolygon(hole,facecolor='#777777'))
        ax.autoscale();ax.set_aspect('equal');ax.set(xlabel='Local x (m)',ylabel='Local y (m)',title=title)
    axs[2].axis('off');axs[2].text(0,1,'Evidence hierarchy\n\nLiège: B steady visual means\nBFHGO3: B 2-s PIV supports\nInstrument h/Q: A, separate quantities\nCity model: C numerical reference\nImages: controlled rendered evidence\nMARV: actual ADCP acquired;\npaired imagery BLOCKED',va='top',fontsize=9)
    finish(fig,2,'Evidence sources have different physical and temporal supports','source_registry;protocol;external_measurement_qualification.csv','The second geometry is controlled, not a second real city. Numerical trajectories are not measured urban flood events.')
    fig,axs=plt.subplots(1,2,figsize=(9,3.6));d=read('mechanism_decomposition_all_cases');l=d[(d.source=='liege_full_support')&(d.method=='topology_fusion')&~d.layout.isin(['CO','CE'])]
    for i,(layout,g) in enumerate(l.groupby('layout')):axs[0].scatter(np.full(len(g),i),100*g.EPE_gain,s=9,alpha=.5)
    axs[0].set(xticks=range(l.layout.nunique()),xticklabels=sorted(l.layout.unique()),ylabel='EPE gain (%)',title='Liège: all tasks and conversion conditions');axs[0].axhline(0,c='k',lw=.6)
    b=d[(d.source=='bfh_full_support')&(d.method=='topology_fusion')&(d.stage=='full')&(d.alpha_case=='unit')&(d.anchor_s==0)]
    for i,(case,g) in enumerate(b.groupby('case')):axs[1].scatter(np.full(len(g),i),100*g.EPE_gain,s=20)
    axs[1].set(xticks=range(3),xticklabels=sorted(b.case.unique()),ylabel='EPE gain (%)',title='BFHGO3: full 2-s target support\nzero/hold tails, causal/offline, both sites');axs[1].axhline(0,c='k',lw=.6)
    finish(fig,3,'Physical experiments support velocity-information value with qualifications','mechanism_decomposition_all_cases.csv','Each dot is a dependent design, not an independent flood. Liège source means and BFH local visual speeds are B references. CE excluded from primary panel.')
    fig,axs=plt.subplots(1,3,figsize=(9,3.3));q=read('visual_information_loss_summary');q=q[(q.support=='common')&(q.treatment=='frozen_v20')]
    for case,g in q.groupby('case'):
        g=g[g.tier.isin(['O0','O1','O2','O3','O4','O5'])].sort_values('tier');axs[0].plot(g.tier,g.observation_EPE,'o-',label=case);axs[1].plot(g.tier,100*g.gain,'o-',label=case)
    axs[0].set(ylabel='Observation EPE (m/s)',title='Ordered visual-error replacements');axs[0].legend(fontsize=6);axs[1].set(ylabel='Reconstruction EPE gain (%)',title='Frozen conservative updater');axs[1].axhline(0,c='k',lw=.5)
    v=d[(d.source=='predictive_observation_value')&(d.method=='V2')];sc=axs[2].scatter(v.q,v.alignment,c=v.EPE_gain,cmap='coolwarm',s=5);axs[2].set(xlabel='Update / needed norm q',ylabel='Alignment cosine',title='Post-evaluation diagnostic');fig.colorbar(sc,ax=axs[2],label='EPE gain')
    finish(fig,4,'Image errors and update suppression both remove usable information','visual_information_loss_summary.csv;mechanism_decomposition_all_cases.csv','O0–O5 changes interact and are not an additive error budget. Alignment/amplitude are reference-dependent diagnostics. Squared-loss identity is established algebra, not a new theory.')
    fig,axs=plt.subplots(1,3,figsize=(9,3.3));a=read('identifiability_anchor_experiments');b=a[(a.repetitions==4)&(a.anchor_sigma_m_s==.01)];axs[0].bar(range(len(b)),b.nullity_after,color='#7395AD');axs[0].set(xticks=range(len(b)),xticklabels=[s.replace('independent_','').replace('_','\n') for s in b.anchor],ylabel='Remaining nullity',title='Two-component state/bias system');axs[0].tick_params(axis='x',labelsize=5)
    for kind in ['independent_velocity_vector','independent_bias_vector']:
        q=a[(a.repetitions==4)&(a.anchor==kind)].sort_values('anchor_sigma_m_s');axs[1].loglog(q.anchor_sigma_m_s,q.state_RMSE_noise_mean,'o-',label=kind.replace('independent_',''));axs[1].fill_between(q.anchor_sigma_m_s,q.state_RMSE_noise_p10,q.state_RMSE_noise_p90,alpha=.15)
    axs[1].set(xlabel='Anchor noise SD (m/s)',ylabel='State RMSE (m/s)',title='32 controlled draws; P10–P90');axs[1].legend(fontsize=5)
    q=read('predictive_transfer_failure');q=q[(q.method.isin(['V1','V2']))&q.scope.isin(['frozen_independent','real_lab_holdout_noCE'])]
    for method,g in q.groupby('method'):
        g=g.set_index('scope').reindex(['frozen_independent','real_lab_holdout_noCE']);axs[2].plot(range(len(g)),g.rank_correlation,'o-',label=method)
    axs[2].set(xticks=[0,1],xticklabels=['Numerical','Real layout'],ylabel='Spearman rank correlation',title='Predictor transfer remains unresolved');axs[2].legend()
    finish(fig,5,'Independent constraints remove specific ambiguities, not all noise','identifiability_anchor_experiments.csv;predictive_transfer_failure.csv','Independent anchors are synthetic capacity controls. A scalar or parallel-direction constraint leaves one ambiguity. A zero-mean regularizer is not physical evidence. Shading is a controlled noise distribution, not calibrated field confidence.')
    fig,axs=plt.subplots(1,3,figsize=(9,3.3));p=read('mobile_static_tradeoffs_full');p=p[(p.method=='V2')&(p.budget=='effective')&(p.quality=='ideal')];m=p.groupby(['history','kind']).moving_minus_fixed_gain.mean().unstack();im=axs[0].imshow(100*m,vmin=-7,vmax=7,cmap='coolwarm',aspect='auto');axs[0].set(xticks=range(len(m.columns)),xticklabels=m.columns,yticks=range(len(m)),yticklabels=m.index,title='Mobile − fixed (percentage points)');axs[0].tick_params(axis='x',rotation=25);fig.colorbar(im,ax=axs[0])
    a=read('observation_age_alignment');a=a[(a.strategy=='moving')&(a.target_time_s==120)&(a.method=='V2')]
    for h,g in a.groupby('history'):axs[1].plot(g.age_s,100*g.EPE_gain,'o-',label=h)
    axs[1].set(xlabel='Observation age (s)',ylabel='EPE gain (%)',title='Same locations/count/quality');axs[1].legend()
    j=read('independent_geospatial_validation');j=j[(j.method=='V2')&(j.quality=='ideal')];p=j.pivot(index=['history','kind'],columns='strategy',values='EPE_gain');p['difference']=100*(p.moving-p.fixed);axs[2].bar(range(len(p)),p.difference,color=['#628FA9' if x>0 else '#C28B7F' for x in p.difference]);axs[2].set(xticks=range(len(p)),xticklabels=[h+'\n'+k for h,k in p.index],ylabel='Mobile − fixed (pp)',title='Independent controlled geometry');axs[2].tick_params(axis='x',labelsize=6);axs[2].axhline(0,c='k',lw=.5)
    finish(fig,6,'Mobile–static trade-offs depend on process and background error','mobile_static_tradeoffs_full.csv;observation_age_alignment.csv;independent_geospatial_validation.csv','Left: average of three revisits within each history/background condition. Centre: causal age-only counterfactual, not a vehicle route. Right: new controlled geometry. Designs are paired within process; no universal superiority or event-level significance claimed.')
    fig,axs=plt.subplots(1,3,figsize=(9,3.4));g=read('grid_robustness_final');g=g[g.method=='V2'];p=g.pivot(index=['history','dx'],columns='strategy',values='EPE_gain');p['difference']=100*(p.moving-p.fixed)
    for h,q in p.groupby(level=0):axs[0].plot(q.index.get_level_values('dx'),q.difference,'o-',label=h)
    axs[0].set(xlabel='Native grid scale (m)',ylabel='Mobile − fixed (pp)',title='Amplitude error: paired meshes');axs[0].axhline(0,c='k',lw=.5);axs[0].legend()
    q=read('independent_image_chain');axs[1].bar(range(len(q)),q.EPE,color=['#C28B7F','#628FA9']);axs[1].set(xticks=[0,1],xticklabels=['Uncompensated','Known camera\ncompensated'],ylabel='Image velocity EPE (m/s)',title=f'Actual NCC; common n={int(q.n.iloc[0])}')
    axs[2].axis('off');axs[2].text(0,1,'External mobile evidence\n\n2025: ADCP + image index acquired\nZIP links returned HTML, not images\n2021: ADCP + EROS catalogue acquired\nImage service requires separate access\n\nF3: BLOCKED\nNo external velocity accuracy reported\nKnown-camera control ≠ field PnP',va='top',fontsize=8)
    finish(fig,7,'Numerical robustness is conditional; field mobile validation remains open','grid_robustness_final.csv;independent_image_chain.csv;external_access_requests.csv','Independent reference and background native meshes are used; coarse observations and covariance are fixed. Image chain uses a known translating orthographic camera, not estimated operational poses. No invented MARV curve is included.')
    pd.DataFrame(contracts).to_csv(OUT/'figures/figure_contracts_and_captions.csv',index=False)
    write('figures/captions.md','\n\n'.join(f'## Figure {x["figure"]}\n\n{x["caption"]}\n\nSource: {x["evidence"]}' for x in contracts))

def manuscript():
    supplementary();d=read('mechanism_decomposition_all_cases');a=read('identifiability_anchor_experiments');j=read('independent_geospatial_validation');age=read('observation_age_alignment');b=d[(d.source=='bfh_full_support')&(d.method=='topology_fusion')&(d.stage=='full')&(d.alpha_case=='unit')&(d.anchor_s==0)];p=read('predictive_transfer_failure');lab=p[(p.scope=='real_lab_holdout_noCE')&(p.method=='V2')].iloc[0];num=p[(p.scope=='frozen_independent')&(p.method=='V2')].iloc[0];v1=p[(p.scope=='frozen_independent')&(p.method=='V1')].iloc[0];image=read('independent_image_chain');jp=j[(j.method=='V2')&(j.quality=='ideal')].pivot(index=['history','kind'],columns='strategy',values='EPE_gain');jp['mobile_minus_fixed_pp']=100*(jp.moving-jp.fixed)
    gates=[dict(gate='F1',status='PASS_LIMITED',evidence='tables/mechanism_decomposition_all_cases.csv;tables/observation_age_alignment.csv',limitation='Reference-dependent decomposition is explanatory, not proof by identity; real B visual references; O0-O5 interactions not independent error contributions'),dict(gate='F2',status='PASS_LIMITED',evidence='tables/identifiability_anchor_experiments.csv;tables/anchor_uncertainty_sensitivity.csv',limitation='Controlled additive-velocity bias model and synthetic anchors; not independent camera-calibration or field-instrument certification'),dict(gate='F3',status='BLOCKED',evidence='tables/external_access_requests.csv;tables/external_measurement_qualification.csv',limitation='Actual ADCP and catalogue acquired; 2025 ZIP requests returned HTML; 2021 separate EarthExplorer imagery absent; dates and surface/depth mapping need source-supported pairing'),dict(gate='F4',status='PASS_LIMITED',evidence='tables/mobile_static_tradeoffs_full.csv;tables/independent_geospatial_validation.csv;tables/grid_robustness_final.csv',limitation='Second geometry controlled, not real city; observational schedules map-assisted; few histories, no universal connectivity superiority; independent geography request HTTP406')]
    decision=dict(decision='LIMITED_MECHANISM_MANUSCRIPT',gates=gates,scientific_status='Conditional mechanism evidence, with explicit negative controls',submission_authorized=False,reason='External mobile validation blocked and second geometry controlled; author judgement and final official-format/author/data-deposit review remain necessary',historical_V2_predictive_gate='FAIL retained; no new predictor or thresholds',formal_publication=False)
    dump(OUT/'reports/final_scientific_acceptance.json',decision)
    claims=[dict(contribution='C1',status='SUPPORTED_LIMITED',claim='Measurement quality, representativeness, support transfer and update suppression limit usable visual information',evidence='mechanism_decomposition_all_cases.csv;visual_information_loss_summary.csv',scope='real B visual experiments plus C controlled image chain'),dict(contribution='C2',status='SUPPORTED_LIMITED',claim='Same-source repetitions preserve common state/bias ambiguity; suitable independent constraints remove specific null modes but noise limits recovery',evidence='identifiability_anchor_experiments.csv',scope='controlled additive velocity-bias capacity study'),dict(contribution='C3',status='SUPPORTED_LIMITED',claim='Fixed/mobile and observation-age benefits depend on the process, background residual and available spatial support',evidence='observation_age_alignment.csv;mobile_static_tradeoffs_full.csv;independent_geospatial_validation.csv;grid_robustness_final.csv',scope='exposed numerical urban model plus new controlled street geometry; no universal law')]
    pd.DataFrame(claims).to_csv(OUT/'metadata/scientific_claim_registry.csv',index=False);pd.DataFrame(claims).to_csv(OUT/'reports/claim_whitelist.csv',index=False)
    blacklist=[dict(claim=x,reason=y) for x,y in [('Universal mobile superiority','J02 and historical amplitude/delay controls provide counterexamples'),('Latest observations always have greatest value','Age-only H08 and H09 respond in opposite directions'),('Better historical/current directional agreement alone explains old-observation gains','H08 alignment decreases slightly while amplitude grows'),('New error-decomposition theory','Squared-loss identity is established algebra'),('Reliable V2 acceptance/rejection or superiority over V1','Original real-layout specificity0 and transfer failure retained'),('External aircraft or urban vehicle PnP certified','MARV imagery absent; new image control uses known orthographic camera translation'),('Independent second real city validated','Public geometry request406; controlled fallback only'),('Full conservative hydraulic assimilation','Velocity correction does not jointly update depth/momentum/flux'),('Independent anchors guarantee lower state error','Full rank is structural; noisy anchors can increase recovery error'),('Dense real instantaneous velocity truth','B source visuals and C controls are not independent dense instrument truth')]]
    pd.DataFrame(blacklist).to_csv(OUT/'reports/claim_blacklist.csv',index=False)
    novelty=[dict(contribution=x['contribution'],closest_prior_work=prior,established_knowledge=known,incremental_contribution=x['claim'],actual_evidence=x['evidence'],limitations=x['scope'],claim_status=x['status']) for x,prior,known in zip(claims,['Bodart2022;Li2022;Mejia-Morales2023;Waller2018','Dee2005;MARV2023/2026','Hou2025;Dasgupta2021;Bakka2019'],['Visual errors and hydraulic assimilation quality already studied','Bias-aware state augmentation and rank deficiency already established','Mobile/static coverage trade-offs, observation timing and barriers already studied'])]
    pd.DataFrame(novelty).to_csv(OUT/'manuscript/novelty_evidence_matrix.csv',index=False)
    title='Beyond coverage: Information loss and mobile–static sensing trade-offs in urban flood flow reconstruction'
    en=f'''# {title}

Research Article draft for Computers, Environment and Urban Systems

Author names, affiliations, corresponding author, funding, competing interests and final repository accession: to be supplied and confirmed by the authors. This is a bounded mechanism manuscript, not a certified operational sensing method.

## Abstract

Mobile cameras can expand flood observations, but coverage does not establish the value of their information for dynamic state reconstruction. We examine the transfer from visual velocity measurements to hydraulic corrections using published urban laboratory experiments, a geographical urban flood model, controlled camera sequences and a new independent street-network geometry. Area- and time-weighted losses are decomposed into update alignment and amplitude, while matched-budget and age-only interventions separate sensing-resource effects from background-error dependence. Complete prescribed BFHGO3 velocity supports yield conditional EPE improvements of {100*b.EPE_gain.min():.2f}–{100*b.EPE_gain.max():.2f}%, whereas image errors and conservative updates can suppress available information. Repeated same-source measurements preserve two common state–bias ambiguities in a two-component control model. Independent vector constraints remove these ambiguities structurally, but noisy anchors can worsen recovery. On the new controlled streets, mobile sensing leads for a broad pulse and fixed sensing leads for a double pulse under both tested background-error families. Contrasting strategy rankings also persist across three native grid scales in two historical processes. Older observations can help or hinder despite matched positions and counts; both correction amplitude and direction matter. Reliable cross-domain value prediction and external mobile-platform validation remain unresolved. The results support process- and error-dependent sensing design, with explicitly limited geographical and operational generalization.

Keywords: urban flood; mobile sensing; image velocimetry; observation value; hydraulic connectivity; identifiability

## 1. Introduction

Urban flooding changes rapidly along streets, intersections and open spaces. Buildings divide flows and create pathways through which a local observation may inform a distant location, or remain useful only near the camera. Mobile cameras can visit multiple locations and potentially observe conditions between conventional instruments. Their mobility also introduces changes in pose, surface projection and observation time. Consequently, a larger collection of visual vectors is not necessarily a larger collection of useful hydraulic information. The relevant question is which part of the error in the current background can be corrected by the observations that are actually available.

Research on mobile and static urban sensing already recognizes that resource allocation and population or geographical coverage affect performance (Hou et al., 2025). Flood assimilation studies establish that observation location, timing, frequency and quality affect model updates (Dasgupta et al., 2021; Waller et al., 2018). Image velocimetry research supplies synthetic references and real hydraulic datasets for evaluating measurement quality (Bodart et al., 2022; Li et al., 2022). These studies do not justify treating coverage as a surrogate for the correction value of asynchronous, correlated visual velocity measurements. The present study connects these issues through a common set of actual observations, background estimates and stored reconstruction arrays.

Two distinctions are essential. First, measurement accuracy is a property of an observation relative to an appropriately supported reference; reconstruction value is the reduction of error in a specified state estimate. Accurate local observations may be weakly connected to the target error, and a conservative estimator may apply only a negligible correction. Second, additional measurements need not supply independent information. A shared camera or scale error can remain indistinguishable from a coherent state increment. Bias-aware assimilation has long recognized this difficulty (Dee, 2005); here we test its consequences for finite visual-observation designs rather than propose a new identifiability theory.

We address three questions. RQ1 asks which reconstruction benefits can be demonstrated with source-supported real velocity measurements and their actual spatial and temporal supports. RQ2 asks how errors, shared ambiguities and update suppression reduce the usefulness of mobile visual information. RQ3 asks how background error and urban spatial structure change the relative value of fixed and mobile sensing. The contribution is a controlled, evidence-graded comparison, including negative results. We do not develop a further observation-value predictor, require universal positive gains, or claim autonomous urban vehicle velocimetry.

## 2. Experimental data and numerical scenarios

### 2.1 Physical experiments and reference semantics

The Liège dataset provides eight urban layouts with published steady visual velocity means (Li et al., 2022). We retain all prescribed spatial tasks and four surface/depth conversion sensitivities. CO was used in earlier development, and all historical hydraulic results are exposed. Six layouts excluding CO and CE form the main transfer assessment; the CE layout remains a sensitivity case because its source coordinate extent cannot be uniquely reconciled with the array dimensions. Source Fudaa reports support a nominal 0.02 m interrogation width in the views actually inspected. A common published visual reference is not an independent dense instrument truth.

BFHGO3 provides non-steady city-block experiments with different storage configurations (Mejía-Morales et al., 2023). We use the three available HLSS configurations and the complete prescribed local velocity supports at PRS and PLS. Rows sampled every 0.04 s represent overlapping 2 s PIV statistics. Targets are therefore thinned at the prescribed 2 s interval rather than interpreted as independent 25 Hz instantaneous measurements. Raw source velocity values are retained; no missing reference velocity is filled. Source inflow ceases before some velocity records end. Zero-after-record and held-endpoint continuations are conditional forcing sensitivities, not measured tails. Time-anchor shifts of −1, 0 and +1 s and surface/depth conversions are retained.

Instrumental stage and discharge are assessed separately from local visual velocities. Improving a velocity reconstruction does not demonstrate improved water level, discharge or mass conservation. Fagour profiles, River Tweed, VGC2020, Bodart and the earlier real-city video audits remain source-context evidence in the historical registry. They are not relabelled as new final experiments or as paired measurements of the numerical city event.

### 2.2 Urban geographical and camera scenarios

The Rive-de-Gier numerical model uses an existing geographical domain, terrain and building representation. H04–H11 are historical exposed evidence. H06–H09 cross four prescribed non-steady processes with amplitude, delay and roughness background errors. Each process is assessed with fixed, moving and multipath schedules, three revisit settings and ideal or empirical image-error observations. Equal retained-vector and equal attempted-vector budgets answer different questions and are reported separately. Initial maps and nominal surface assumptions are supplied in the camera studies. These are controlled geographical camera experiments, not unassisted flood videos from a moving vehicle.

The final independent capacity test uses a frozen 80 × 60 m controlled street geometry with three building obstacles, a planar sloping bed and two distinct inflow-stage histories. A public geographical-data request returned HTTP406, so the permitted controlled fallback is explicitly used. J01 has a broad triangular pulse; J02 has two separated pulses. Native ANUGA references use Manning n=0.03. Backgrounds use an amplitude factor of 0.8 or n=0.05, with predeclared neighbouring ensemble members. The model runs for 180 s at 1 s output and nominal 3 m mesh scale. Its synthetic forcing is not a reconstructed historical urban flood. This design provides an additional spatial mechanism control, not cross-city geographical certification.

### 2.3 External mobile measurement audit

We audit both official MARV releases associated with Legleiter et al. (2023, 2026). Actual ADCP files, source metadata and image catalogues were acquired. The 2025 image archives have nominal sizes from 5.73 to 24.68 GB, but requests to the supplied archive endpoints returned a short HTML page rather than a ZIP archive. HTTP206 alone was insufficient evidence of successful image acquisition. The 2021 source directs users to EarthExplorer; its catalogue contains actual image names, dates, projections and footprints, but the required image pair was not acquired in this execution.

Source ADCP quantities are depth-averaged east and north velocities. The 2021 measurements and imagery were collected on successive days, and the 2025 tables also require an explicit timing and representativeness assessment. A published method or available DOI does not establish a local instantaneous surface-velocity pairing. We therefore report no external mobile velocity accuracy. This negative access/qualification result limits the manuscript's real-platform claims.

## 3. Methodology

### 3.1 Observation supports and evidence grades

Each observation has a location, spatial support, interval start and end, availability time, physical variable, quality information and source. Intervals are sampled with piecewise-linear integration when the estimator uses interval supports. Steady Liège fields use a logical support variable rather than fictitious seconds. Causal experiments only use intervals available by the target time; the main full-field reconstructions can use observations before and after targets and are explicitly offline. Direct estimates, numerical references, interpolation and source visual means retain distinct labels.

We distinguish independent physical instruments (A), visual references (B), controlled numerical states (C) and algorithmic or interpolated products (D). These labels describe evidence type rather than a universal accuracy ordering. Synthetic controls can isolate mechanisms but cannot certify field accuracy. The real-city manual trajectories accepted in earlier work remain limited local visual evidence; no new human labels are generated here.

### 3.2 Reconstruction methods and fixed comparison rules

Existing V0, V1 and V2 implementations are frozen. V0 uses a coverage-related score, V1 uses a simpler reliability formulation and V2 uses topology, interval support and shared-error sensitivity. The predictors consume background ensembles, static geometry, observed velocities, timestamps and observable quality. Test reference states, reference wetness and injected-error labels are excluded from predictor inputs. The model covariance, time scale, spatial scale and H04 development residual model are not retuned in the final experiments.

Prediction scores and update engines are separate components. Because V2 changes both, apparent performance differences cannot automatically be attributed to its score. We therefore retain a common-V1-engine selection ablation: candidate scores choose a strategy, but realized value is evaluated using the same V1 update for all scorers. Always-accept, reject-to-background and reference-dependent oracle controls provide context. The oracle is retrospective and is never an operational rule.

### 3.3 Information-loss decomposition

Let r be reference minus background and δ be reconstruction minus background. On one fixed physical support, W contains normalized area and time weights. The squared-vector-error reduction is ΔL=2rᵀWδ−δᵀWδ. With q=||δ||W/||r||W and a=rᵀWδ/(||r||W||δ||W), normalized squared-loss gain is 2qa−q². This is the standard expansion of squared error, not a new mathematical result. Scalar BFH velocities use the corresponding scalar expression. Degenerate zero-norm cases retain absolute losses and undefined ratios remain missing.

EPE is the weighted mean Euclidean endpoint error and is reported separately; it cannot be substituted into the squared-loss identity. Historical value-prediction scores use component MSE, which differs by a factor of two from squared vector norm for two components. The final decomposition explicitly names its convention. Alignment and needed corrections use evaluation references and are restricted to post-evaluation interpretation.

We apply this calculation to all qualified stored arrays, including ordered O0–O5 replacements and interaction controls. Replacement stages distinguish image motion, camera pose, surface geometry, physical representativeness and spatiotemporal support. These sequential changes interact; their differences are not presented as independent additive error contributions. Background structure is summarized with component biases, fixed-lag temporal correlation and near-neighbour residual directional agreement, which are proxies rather than fitted universal correlation lengths.

### 3.4 Shared-error identifiability and independent anchors

The controlled observation model is d=HΔU+Zβ+ε. Its imposed state template is the earlier Ref-layout published visual mean minus its numerical background; this is a controlled template, not an independently measured true state error. State and clip-shared bias are both velocity increments in m/s, avoiding arbitrary unit-induced condition numbers. We inspect [H,Z], its singular values and null space. Original one-component designs have ranks 60/61 and 63/64; the explicit two-component, four-clip final system has two common-offset null modes. Repetitions of 1, 4 and 16 add same-source measurements without changing the original ambiguity.

Constraints include one scalar state anchor, parallel directional anchors, an independent velocity vector, an independent additive-bias vector and two nonparallel directions. Their projection onto the original null space determines whether they remove the ambiguity. A zero-mean-bias regularizer is included as a mathematical solution-selection control, not physical independent evidence. Additive-bias anchors are not claimed to reproduce a full multiplicative camera-scale calibration.

Visual noise is 0.01 m/s in the controlled model. Anchor noise standard deviations are 0.001, 0.01, 0.05 and 0.1 m/s. At four repetitions we run 32 declared noise realizations per applicable setting and report mean and empirical P10–P90 recovery errors. These describe the imposed noise model, not calibrated field confidence intervals. Rank tolerances are varied relative to the largest singular value. Full rank establishes structural identifiability; it does not guarantee a smaller recovery error at finite noise.

### 3.5 Matched sensing interventions

Historical strategy pairs are matched by process, background, method, quality, revisit and budget. Equal attempts permit rejection to change retained count; equal retained count isolates another resource comparison. Geometry screening uses observable static obstacles and background wetness. Temporal-age controls hold positions, vector count and ideal quality fixed, changing only the source interval relative to target time. They are causal counterfactuals and not demonstrations of feasible time-shifted vehicle trajectories.

The independent controlled geometry uses the same predeclared observation-generation rules and at most 60 retained vectors per strategy. Both the actual retained counts and spatial coverage are saved. Numerical reference values generate controlled measurements, while H04 residual blocks provide the empirical-error condition. These blocks are a transferred error model, not a new real-camera acquisition. The reference state is used to generate the synthetic experiment and to evaluate it, not to select observation locations or tune the estimator.

### 3.6 Native-grid robustness and independent readback

We preserve historical H08/H09 roughness-grid results and add amplitude-error background solves at 3, 1.5 and 1 m nominal scales. Fine references and backgrounds are actual native computations, not interpolated coarse solutions. The new amplitude comparison holds target coordinates, area/time weights, observation schedules and coarse-source observation values fixed; covariance is also held at the coarse planning ensemble. Each grid supplies its own reference and background values at these fixed coordinates, with line-of-sight restrictions on interpolation. This is a defined reference-grid sensitivity experiment, not proof of convergence of every forcing and camera condition.

A standalone verifier imports no production analysis modules. It reopens actual prediction/reference arrays, reconstructs supports, recomputes EPE and squared gains, checks rank and anchor recovery, and evaluates the actual raster-image control. A separately extracted evidence package is verified in a fresh process. Hash checks establish file consistency, not scientific validity. Layouts, processes and geographical backgrounds are the independent units; the many design variants are not treated as independent floods, and no pixel-based significance claims are made.

## 4. Results

### 4.1 Source-supported physical velocity information

The complete prescribed BFH full-period, unit-conversion and zero-anchor comparisons yield {100*b.EPE_gain.min():.3f}–{100*b.EPE_gain.max():.3f}% EPE improvement for topology updates across the conditional tail treatments, causal/offline modes and local sites. Figure3 shows these designs individually. The range does not mean every phase, time anchor or conversion improves equally. Historical source h/Q checks remain distinct from these velocity results. Liège results retain all tasks and conversion sensitivities, with CO development and CE coordinate uncertainty explicitly identified.

These experiments demonstrate that source-supported velocity information can help reconstruct unobserved visual-velocity targets. They do not establish dense independent instrumental velocity accuracy. In particular, agreement with a published LSPIV mean is visual consistency under a steady experimental condition. BFH timing is stronger for local transients but still has finite 2 s support and conditional forcing tails. The physical experiment contribution is consequently useful and bounded rather than a universal physical validation certificate.

### 4.2 Information loss and prediction transfer

The final decomposition covers {len(d):,} actual design/support rows, including {int((d.source=='O0_O5_and_interaction_arrays').sum())} ordered visual replacement and interaction rows. These counts describe repeated support evaluations, not independent experiments. The directly computed squared-loss reduction agrees with the inner-product decomposition to numerical precision. This consistency is necessary for explanation but contributes no independent proof of the mechanism.

O0 controls show that even accurate observed velocities need not generate a large or well-directed full-state correction. In CEUS_H06, the frozen conservative O0/common update has q about 0.0115 and alignment about 0.104, yielding roughly 0.090% EPE improvement. A more aggressive development update increases q while retaining weak alignment and produces a negative gain. Thus near-zero benefit can reflect both measurement limitations and the way an estimator transports information; reducing regularization is not automatically a remedy. Sequential O0–O5 differences and crossed error replacements remain interaction-sensitive.

The original predictive failure persists. V2's rank correlation is {num.rank_correlation:.6f} on historical new numerical processes, compared with V1's {v1.rank_correlation:.6f}; the six real-layout V2 correlation is {lab.rank_correlation:.6f}. Real-layout negative-case specificity remains zero. Approximately {100*lab.false_accept_fraction:.2f}% of accepted design point estimates are nonpositive. This is not an operational probability of harmful field use: layouts, conversions and strategies are dependent, and visual reference uncertainty is not known. Covariance transfer, shared errors and physical representativeness remain plausible joint explanations; the experiment does not uniquely identify their separate causal contributions. Figure5 and supplementary common-engine controls preserve this failure.

### 4.3 Shared ambiguity and noisy independent information

Same-source repetitions leave two null modes in the final two-component model. One scalar anchor or two parallel directional anchors leave one remaining null mode. An independent velocity vector, independent additive-bias vector or two nonparallel directional anchors remove both. The result follows from actual constraint projections and singular values, rather than from a regularized inverse alone. A zero-mean constraint also produces a full-rank mathematical system but can select a physically biased solution.

Noise changes the practical conclusion. At four repetitions, the controlled mean state RMSE for an independent velocity-vector anchor rises from approximately 0.0034 m/s at anchor SD 0.001 m/s to 0.0777 m/s at SD 0.1 m/s. The unanchored minimum-norm control has mean RMSE about 0.0067 m/s for the imposed truth. Some noisier full-rank systems therefore recover the actual state worse than that particular ambiguous minimum-norm solution. This does not validate the unanchored estimate; it distinguishes accidental closeness for one imposed state from independently identifiable recovery. Figure5 reports the complete noise distribution rather than selecting only favourable anchors.

### 4.4 Process-dependent mobile–static trade-offs

Historical H06–H09 matched-budget effects change with background-error family. The same process can change its fixed/mobile ranking across amplitude, delay and roughness backgrounds. Both methods and all prescribed revisits, qualities and budget definitions are retained. The contrasts demonstrate that resource matching alone is insufficient to specify strategy value. They do not establish that any particular path, revisit time or background class is globally optimal.

The independent controlled street geometry preserves a clear process contrast. For ideal observations with V2, mobile-minus-fixed EPE gain is {jp.loc[('J01','amplitude'),'mobile_minus_fixed_pp']:.3f} percentage points for J01 amplitude error and {jp.loc[('J01','roughness'),'mobile_minus_fixed_pp']:.3f} points for J01 roughness error. The corresponding J02 effects are {jp.loc[('J02','amplitude'),'mobile_minus_fixed_pp']:.3f} and {jp.loc[('J02','roughness'),'mobile_minus_fixed_pp']:.3f} points. V1 and the empirical-error controls preserve the broad J01/J02 contrast. These two histories supply independent controlled evidence against universal mobile superiority; they do not provide enough independent geographical units to estimate a general city-level law.

### 4.5 Freshness, spatial barriers and reference sensitivity

In the age-only moving-observation control at target 120 s, H08 V2 EPE gain rises from about 31.81% with current support to 40.94% with 24 s-old support. H09 falls from 32.26% to 19.25%. V1 shows the same direction of change, so the pattern does not depend solely on V2's shared-error correction. Locations, count and ideal quality are fixed, excluding simple coverage or quantity explanations.

The stronger interpretation that old H08 observations have better direction is not supported: its historical/current residual cosine decreases from approximately 1.000 to 0.929, and update alignment decreases slightly. Its update norm ratio nevertheless increases from approximately 0.359 to 0.481, producing a more effective finite correction in this case. H09 loses much more historical/current residual agreement and update amplitude. The evidence supports a joint amplitude–direction account of temporal transfer, not freshness or directional agreement alone.

Hydraulic-path and barrier comparisons across real layouts are heterogeneous. Some blocked supports can benefit from topology, while Euclidean or simpler reliability updates can lead elsewhere. The physical-path distance ratios, sampled reachable area and local inscribed diameter are explicitly defined; they are not surveyed road widths or vehicle-route accessibility. Therefore connectivity conditions the transport of information but is not a demonstrated universal improvement guarantee.

In the new amplitude-grid sensitivity, H08 retains mobile superiority and H09 retains fixed superiority at all three native scales for V1 and V2. Absolute gains and advantage sizes change substantially, so stability of a sign does not imply converged hydraulic accuracy. The minimal actual image control yields {image.EPE.iloc[0]:.6f} m/s uncompensated EPE and {image.EPE.iloc[1]:.6f} m/s with known camera translation on {int(image.n.iloc[0])} common vectors. This demonstrates the importance of camera-motion separation in the controlled raster setting, not end-to-end field pose recovery. External MARV accuracy remains uncomputed for the access and pairing reasons in Section2.3.

## 5. Discussion

### 5.1 Observation value is relational

The operationally useful interpretation is that a measurement has value relative to a background, a target support and an update mechanism. Coverage and count describe where samples exist; freshness describes a temporal difference. None specifies whether the resulting update corrects the error that is present. Controlled age interventions and background-factor contrasts provide evidence beyond the squared-loss identity because they change observation conditions while keeping key resource factors fixed. The new process contrast and native-grid sensitivity provide bounded replication. These findings support relational observation value, while the small set of geometries and imposed errors prevents a universal predictive law.

Complementarity includes amplitude as well as direction. H08 is an explicit guard against an attractive but unsupported narrative: older observations do not help because their directions become more accurate. In that case, larger transferred corrections offset a small loss of directional agreement. Conversely, excessive amplitude can turn a partly aligned update into a loss. This distinction matters for urban sensing plans, where adding vectors, changing revisit schedules or weakening conservatism may alter update strength without improving its relationship to the current error.

### 5.2 Urban structure conditions information transfer

Built obstacles restrict hydraulic and statistical relationships. A camera's geometric field of view and the flow-connected support relevant to a target are different quantities. Barrier-aware covariances and path distances are therefore meaningful computational tools (Bakka et al., 2019). However, a plausible spatial model can still have a wrong covariance amplitude or temporal transfer assumption. Our heterogeneous real-layout results argue for reporting conditional local effects rather than assuming topology superiority. The central CEUS increment is the connection of urban spatial constraints with background-error-dependent sensing trade-offs under matched resources, not a new shortest-path or kriging theory.

The independent geometry contains controlled buildings and slope, not a newly calibrated real city. Its process reversal provides a replication of conditional strategy value but cannot isolate a general causal effect of city morphology. Additional geographical units would be needed for that broader claim. We stop at this limitation rather than generate increasingly favourable layouts. Static and mobile paths are simplified sensing schedules; street accessibility, safety, travel-time constraints and physical camera occlusions are not fully operationalized.

### 5.3 Independent information and measurement design

Rank-deficient shared-error systems explain why acquiring more frames with the same systematic error can improve random precision without resolving an unknown common offset. Useful independent information must constrain the unresolved mode. A single scalar anchor cannot identify both components of a two-dimensional bias. Likewise, declaring mean bias zero may stabilize a calculation but does not demonstrate a physically correct solution. These are established identifiability principles made concrete in the visual-hydraulic observation design.

The noisy-anchor controls show why instrumentation should be selected for both independence and precision. Structurally informative but noisy constraints may transmit their errors to a coherent state mode. Real instrument supports, alignment and surface/depth conversion must therefore be characterized before claiming a useful anchor. MARV supplies relevant independent field methodology, but our unsuccessful image acquisition and non-instantaneous measurement dates prevent a local replication. Numerical capacity is not promoted to field certification.

### 5.4 Limits and reproducibility

Several limitations jointly bound inference. Real laboratory velocity references are visual means or 2 s local statistics; they are not dense instantaneous instrument fields. Surface-to-depth mappings are sensitivity assumptions. CE coordinates remain unresolved. BFH forcing tails are conditional. Rendered particles and known static maps simplify field observation conditions. Velocity-only corrections do not enforce hydraulic mass and momentum consistency. V1/V2 score transfer fails in the real-layout assessment, and post-reference diagnostic alignment cannot be used to claim reliable operational selection.

All historical failures remain preserved. The final package separates historical array recomputation, newly executed PDE/anchor/raster experiments and hash-only consistency checks. Access failures have actual URLs, response statuses and content-type evidence; missing values remain missing. The isolated verifier checks the arrays directly instead of trusting producer PASS fields. Formal public data deposition, author responsibility and current journal-specific submission details still require author confirmation; no DOI or public release is invented. These limits are scientific findings and publication risks, not reasons to initiate another unbounded model-optimization cycle.

## 6. Conclusions

High-quality local velocity information can improve source-supported urban flow reconstruction, but expanded visual coverage is insufficient to ensure useful state updates. Across the tested designs, benefit depends on how measurement support and update direction and amplitude match the current background error. Older observations can help or hinder under identical spatial resources, and fixed/mobile rankings depend on process and background structure. Independent constraints remove particular shared-error ambiguities, while finite noise can still make state recovery unstable. Native-grid and controlled independent-geometry results support bounded mechanism claims. Reliable real-domain value prediction and external mobile-platform accuracy remain unestablished. The appropriate outcome is a limited mechanism manuscript, with a clear distinction between physical experiments, controlled numerical evidence and unverified operational applications.

## Data, code and declarations

The local research evidence package contains derived arrays, protocols, provenance and a standalone numeric verifier. Primary sources retain their original citations and redistribution terms. Code is prepared on the ceus-final branch of the project repository; final commit and package hash are recorded separately after verification. Public archive DOI: not assigned. Funding, competing interests, author contributions and author-approved AI disclosure must be completed before submission. The data-availability, code-availability and AI-assistance drafts are supplied as separate files.

## Figure captions

See figures/captions.md for Figures1–7, source-table links and evidence limitations.

## References
'''
    refs=[];bib=[]
    for i in range(10):
        z=json.loads((OUT/f'sources/doi_{i}.json').read_text(encoding='utf8'))['message'];authors=' and '.join(q.get('family','')+', '+q.get('given','') for q in z.get('author',[]));year=z['published']['date-parts'][0][0];title0=z['title'][0];journal=z.get('container-title',[''])[0];doi=z['DOI'];refs.append(f'{authors} ({year}). {title0}. *{journal}*. https://doi.org/{doi}');bib.append(f'@article{{finalref{i},\n author={{{authors}}},\n title={{{title0}}},\n year={{{year}}},\n journal={{{journal}}},\n doi={{{doi}}}\n}}')
    write('manuscript/CEUS_FINAL_manuscript_en.md',en+'\n\n'.join(refs));write('manuscript/references.bib','\n\n'.join(bib))
    chinese(title,d,a,j,age,b,jp,decision)
    write('manuscript/highlights.md','- Observation coverage alone does not establish flood reconstruction value.\n- Matched age controls reveal process-dependent temporal information transfer.\n- Independent constraints remove specific shared state–measurement ambiguities.\n- Mobile–static advantages reverse across controlled flood processes.\n- External mobile validation and real-domain value prediction remain limited.')
    write('manuscript/data_availability_statement.md','Derived research evidence is available locally in the accompanying candidate bundle, with SHA-256 manifest and standalone array verifier. Primary data are identified by their original DOI and source registry. A public permanent archive has not yet been deposited and no new DOI is assigned. Authors must finalize source redistribution permissions and a durable public repository before submission. Raw large images are not repackaged.')
    write('manuscript/code_availability_statement.md','Analysis and reproducibility code is prepared in https://github.com/WuJH123/Urban-Flow-field on branch ceus-final. The verified commit identifier is recorded in reports/git_sync.json when available. Local entry: run_ceus_final.py; standalone evidence readback: ceus_final/src/readback.py. Full native PDE regeneration also requires the documented ANUGA environment and source terrain for historical geographical sensitivities; isolated loss/rank/anchor/image readback uses the included arrays.')
    write('manuscript/AI_assistance_disclosure_draft.md','Draft for author verification: Generative AI assistance was used for software implementation, experimental orchestration, diagnostic analysis, figure scripting and manuscript drafting. Generated calculations were checked using stored arrays and independent readback scripts. Human authors must inspect the scientific interpretation, validate references and take responsibility for all final content. No artificial human labels or unperformed measurements are presented. This statement requires author approval and the current publisher disclosure format before submission.')
    write('manuscript/author_finalization_requirements.md','Before submission, supply authors/affiliations, corresponding author, CRediT contributions, funding and conflicts; review every scientific claim and source reference; approve AI disclosure; complete source licensing and public archive deposit; verify current official CEUS guide and portal fields. The official guide returned403 in this execution, so exact current word limits, highlights requirements and reference formatting are not asserted as verified. No journal acceptance guarantee is made.')
    write('reports/CEUS_FINAL_submission_readiness_zh.md','当前状态：LIMITED_MECHANISM_MANUSCRIPT。机制稿与图表已形成，不能宣称已满足所有CEUS投稿要求或已获录用。F1/F2/F4限定支持，F3外部移动测量BLOCKED。第二几何为受控街道，非第二实测城市；空间机制不普适。官方Guide for Authors本次403，当前精确格式要求尚待作者通过出版社页面核对。作者信息、责任、基金、利益冲突、AI披露确认和永久数据存档尚需完成；未虚构DOI。历史预测FAIL保留。')
    write('README_reproduction.md',r'''# HydroFlow-CEUS final mechanism evidence

From project root in PowerShell:

```powershell
.\.venv-city-v11\Scripts\python.exe run_ceus_final.py --stage all --resume
.\.venv-city-v11\Scripts\python.exe run_ceus_final.py --verify-only
.\.venv-city-v11\Scripts\python.exe run_ceus_final.py --stage all --offline --resume
```

For an extracted evidence bundle, install NumPy, pandas and SciPy, then run:

```powershell
python -I ceus_final/src/readback.py .
```

Readback does not run the production estimator or require hidden historical files. Full experiment regeneration in the original workspace requires source data, ANUGA and the frozen historical code. `--resume` reuses only completed stages with matching code/protocol signatures. Newly added diagnostic extensions are identified separately; all H04–H11 are exposed. External imagery is not included or falsely claimed available. No new DOI or formal publication is asserted.
''')

def chinese(title,d,a,j,age,b,jp,decision):
    text=f'''# 超越观测覆盖：城市洪涝流场重建中的视觉信息损失及移动—固定感知权衡

英文题目：{title}

CEUS研究论文中文完整工作稿。作者、单位、通信作者、基金、利益冲突和永久数据仓库信息需由作者最终填写确认。

## 摘要

移动视觉能够扩大城市洪涝观测范围，但覆盖范围不能直接代表动态水动力重建价值。本研究整合已发表城市水力实验、真实城市几何下的受控洪涝过程、实际生成影像测速，以及新增独立受控街道几何。通过面积与时间加权误差分解、匹配预算和观测年龄干预，分析视觉测量、状态可辨识性和背景误差共同造成的信息损失。BFHGO3全部预定速度支持在明确条件下产生{100*b.EPE_gain.min():.2f}%–{100*b.EPE_gain.max():.2f}%的EPE改善。同源观测增加不能解除二维状态与共享偏差的共同零空间；恰当独立约束可消除特定歧义，但锚点噪声可能使恢复误差增大。新增街道几何中，宽脉冲条件下移动策略领先，双峰条件下固定策略领先。相同位置、数量和理想质量下，旧观测既可能增益也可能减益，其作用取决于更新幅度与方向共同匹配当前背景误差的程度。结论限定于实验视觉参考与受控数值机制，不能扩展为可靠事前价值预测或真实车载测速认证。

关键词：城市洪涝；移动感知；图像测速；观测价值；水力连通；可辨识性。

## 1 引言

城市街道、交叉口和建筑间的洪涝流动具有明显空间差异与时间变化。固定仪器只能覆盖有限位置，移动相机可以在不同时间访问多个位置，却引入位姿变化、水面投影以及异步支持。因此，更多速度向量、更大覆盖面积或更新观测时间并不直接保证更好的水动力状态估计。有效观测必须能够纠正当前背景中真正存在的误差。

已有移动—固定城市感知研究讨论资源分配和地理覆盖；洪涝同化研究证明观测位置、时间、频率及质量影响更新；视觉测速研究提供合成和实验数据评价测量精度。这些认识是本研究的基础，不能重新包装为本文原创理论。本研究的增量是在同一套可追溯速度观测、背景、预测和参考数组中，连接测量精度、独立信息及水动力修正价值。

我们区分两个问题：观测误差是测量与可比较参考的差异；观测价值是指定状态估计损失的减少。准确观测可能位于与目标误差关联弱的位置，也可能因融合更新极其保守而几乎不起作用。同源观测还可能共享系统偏差，测量数量增加并不等于独立信息增加。本文回答：真实速度信息提供何种空间和时间重建价值；移动视觉信息为何损失；背景误差、城市空间和观测时效如何改变移动与固定策略的优势。本文不继续开发新预测器。

## 2 实验数据与数值情景

### 2.1 真实水力实验

Liège包含八种城市布局，来源速度为已发表的稳态视觉平均场。保留全部空间留出任务及四种表面—深均速度转换敏感性。CO曾用于开发，CE数组范围与源坐标说明存在不能唯一修复的矛盾，因此主要跨布局分析采用其余六个布局，并同时保留CE敏感性。实际核验过的Fudaa报告支持约0.02 m相关窗口；不能推广成全部视点已获独立几何认证。源视觉场属于B类参考，不是仪器密集瞬时真值。

BFHGO3采用三个HLSS工况及PRS、PLS位置全部预定速度支持。原始0.04 s行是重叠2 s PIV统计，每50行抽取一次预定目标，避免把重叠统计当成25 Hz独立瞬时样本。保留实际参考值，不填补缺失速度。部分入流观测早于速度结束，采用记录后归零及保持末值两类条件延续，并保留−1、0、+1 s时间锚敏感性。归零不是仪器测得的零入流。仪器水深、流量另行评价，不能把速度更新改善宣传为水量守恒或水位改善。

### 2.2 城市模型与独立受控街道

Rive-de-Gier已有实际城市地形和建筑几何；其H04–H11全部属于已暴露历史证据。H06–H09交叉幅值、延时和糙率三类背景误差，包含固定、移动和多路径、三种重访、理想与H04经验块误差，以及等有效向量或等尝试次数两类预算。生成相机使用初始地图和名义水面，不能视为无需先验的真实车载流水测速。

新增冻结80×60 m街道几何包含三组建筑障碍、平面坡度及J01宽脉冲、J02双峰两类水动力过程。公开地理接口本次返回406，按协议采用受控几何替代，明确不是第二真实城市。ANUGA原生求解参考糙率0.03，背景幅值0.8或糙率0.05，邻近参数成员构成冻结集合。输出间隔1 s，总时长180 s，名义网格3 m。合成边界不是实际事件反演。

### 2.3 MARV外部测量资格

两套官方MARV资料均开展实际访问。取得ADCP表、源XML、影像索引及8061条EROS目录记录。2025档案标称5.73–24.68 GB，但下载请求返回4255字节HTML页面，不能因HTTP206就算下载成功。2021资料通过EarthExplorer单独分发影像，当前没有可核验的重叠影像对。源ADCP是深均速度，2021仪器与影像相隔一天，2025仍需明确支持配对和时间代表性。故不计算虚假的外部移动测速误差，F3保持BLOCKED。

## 3 方法

### 3.1 时间、物理量与证据语义

记录位置、空间支持、起止时间、可用时间、物理量、质量及来源。具有区间支持的估计使用分段线性积分；Liège稳态场采用逻辑支持，不制造物理秒数。因果任务只使用目标时刻前可用观测，完整时空重建允许双向支持并标为离线。A仪器、B视觉参考、C数值参考、D算法和插值分别记录，不能互相冒充。

### 3.2 冻结方法与同更新器评价

V0覆盖评分、V1简化可靠性、V2拓扑及共享误差模型沿用冻结实现，不根据最终误差调参。预测器只接受背景集合、静态几何、已取得速度、时间和可见质量，不接受测试参考、参考湿域或误差注入标签。考虑V2同时改变评分与更新器，另保留同一V1更新器下的评分选择试验，并包括全接纳、全拒绝和仅事后可用oracle。不能把更新器差异都归因于新评分。

### 3.3 信息损失分解

定义r=参考−背景，δ=重建−背景，W为归一化面积—时间权重，则ΔL=2rᵀWδ−δᵀWδ。令q为更新与所需修正的范数比，a为二者夹角余弦，归一化平方误差收益为2qa−q²。这是平方损失的已有恒等式，不是原创数学理论。EPE是平均端点距离，与平方损失和二维分量MSE分别报告。零范数保留绝对误差，无定义比值保持缺失。

方向一致性和当前所需修正使用评价参考，只作事后解释。真正机制证据来自控制观测年龄、预算及背景类型后的实际差异，而非恒等式成立。O0–O5顺序替换和交互试验区分图像运动、位姿、水面尺度、物理代表性及支持错配，不能相加成独立误差预算。背景偏差、固定滞后相关和近邻残差方向是明确代理量，不能冒充普适拟合相关长度。

### 3.4 状态—偏差可辨识性

受控状态模板来自早期Ref布局视觉均值减数值背景，不是独立测得的真实状态误差。模型d=HΔU+Zβ+ε中所有未知量均为m/s，检查奇异值、矩阵秩和零空间。单分量原设计秩60/61及63/64；四片段二维系统保留两个共同偏移零模。重复1、4、16次同源观测检验数量增长。分别加入单标量、平行方向、独立速度向量、独立加性偏差向量和两个非平行方向约束，计算其对原零空间的投影。

零均值偏差正则化只作为数学选解对照，不是物理独立观测。锚点是数值控制量，不是现场仪器或完整相机乘性尺度标定。视觉噪声0.01 m/s，锚点噪声0.001、0.01、0.05、0.1 m/s。四次重复条件下每个设置运行32次声明噪声实现，保存实际解、观测和参考，报告均值与经验P10–P90，不能称真实域校准置信区间。满秩只说明结构可辨识，不保证有限噪声下更准确。

### 3.5 固定—移动与年龄干预

按过程、背景、方法、质量、重访和预算配对。等尝试允许拒测导致有效数不同；等保留数量检验另一资源假设。筛选只使用静态几何、背景湿域和可见相关质量。年龄试验固定位置、数量、理想质量，仅改变源区间；它是因果反事实，不是可直接执行的车辆路径。

新增几何每策略最多60个有效向量，保存实际空间覆盖和位置。源数值参考产生受控速度，H04误差块产生经验误差对照；不把误差注入称为新实测图像。另以实际生成粒子栅格执行一次NCC，比较未补偿和已知正射相机平移补偿。该误差包括网格点参考与相关窗口代表性差异，不能解释为独立认证的纯位移误差或PnP精度。

### 3.6 网格和复算

保留原糙率三网格，并增加幅值误差原生背景求解。三个尺度都使用自己的数值参考与背景，固定目标、权重、时间日程、粗尺度来源观测值及集合协方差；不是把粗结果插值冒充细网格。独立程序不导入生产分析模块，直接读取数组复算损失、锚点恢复、秩及图像指标，再在新目录和新进程复算证据包。大量网格点和参数组合不是独立洪水事件，不制造像素显著性。

## 4 结果

### 4.1 真实速度信息的条件价值

BFH单位转换、零锚偏移下，完整时段拓扑更新获得{100*b.EPE_gain.min():.3f}%–{100*b.EPE_gain.max():.3f}%改善，范围包括双测点、因果/离线和两类尾段假设，不意味着每一相位都改善。Liège保留所有空间任务及转换结果，主分析排除CO和CE。结果支持有明确来源的速度信息能够改善未观测视觉速度目标，但不能宣传为密集独立物理精度。

### 4.2 信息损失与预测失败

本轮对{len(d)}项实际设计/支持计算损失与分解，包括100项O0–O5及交互数组。数量不是独立实验样本数。CEUS_H06的O0/common保守更新q约0.0115、方向一致性约0.104，EPE仅改善0.090%；加大更新而方向仍弱可能产生负增益。因此弱收益既涉及视觉测量，也涉及支持传递与融合约束，不能简单靠取消质量规则或减弱正则化修复。

V2数值域秩相关约0.854286，低于V1约0.885283；六个真实留出布局V2约0.283169，负例特异度仍为零。约72.22%接纳设计点估计收益不为正，但设计依赖且参考误差未知，不能解释为现场有害概率。协方差迁移、共享误差及表面—深均代表性可能共同作用，不能强行唯一归因。原预测FAIL完整保留。

### 4.3 独立锚点与噪声

同源重复保留两个二维共同偏移零模；单标量和平行方向仅解除一个；速度向量、偏差向量和非平行方向解除两个。零均值约束也可能使数学系统满秩，但不证明偏差归因正确。四次重复时，速度向量锚点噪声从0.001升至0.1 m/s，32次控制均值状态RMSE约从0.0034升至0.0777 m/s；无锚最小范数解约0.0067 m/s。后者只是给定受控真值下偶然接近，不表示无锚已被物理识别。独立性和精度必须分别评价。

### 4.4 移动—固定优势转换

H06–H09在相同资源下随背景误差类型改变策略收益。全部方法、重访、质量和预算均保留，不能只挑移动领先组合。新增受控几何中，V2理想观测下J01幅值、糙率条件移动减固定收益分别为{jp.loc[('J01','amplitude'),'mobile_minus_fixed_pp']:.3f}、{jp.loc[('J01','roughness'),'mobile_minus_fixed_pp']:.3f}个百分点；J02分别为{jp.loc[('J02','amplitude'),'mobile_minus_fixed_pp']:.3f}、{jp.loc[('J02','roughness'),'mobile_minus_fixed_pp']:.3f}个百分点。V1与经验误差条件同样保留J01/J02方向转换。该证据反驳移动普遍领先，但不足以建立跨真实城市一般规律。

### 4.5 陈旧性、方向幅值及网格

固定位置、数量与理想质量下，120 s目标的移动观测年龄从0增至24 s，H08 V2改善31.81%→40.94%，H09为32.26%→19.25%；V1有相同趋势。H08历史/当前残差余弦约1.000→0.929、更新方向一致性略降，但q约0.359→0.481。故其旧观测收益来自更有效幅值与尚可方向的共同作用，不能说方向更正确。H09残差匹配和更新幅值都下降。

真实布局的拓扑局部结果存在反例，不能宣传拓扑必优。距离比、可达面积和局部内切直径为实际定义指标，不是已测道路宽度或车辆可达性。新增幅值三网格下，H08保持移动领先、H09保持固定领先，但绝对误差和差值随分辨率变化。实际NCC控制的157个共同向量未补偿/已知相机补偿EPE约0.431877/0.060905 m/s，说明受控条件下相机运动分离重要，不是外部移动平台认证。MARV实际误差仍未获得。

## 5 讨论

### 5.1 观测价值取决于背景、目标与更新机制

覆盖和数量描述数据存在的位置，年龄描述时间距离，都不直接描述能否纠正当前误差。年龄干预、交叉背景及独立过程反例提供超出恒等式的证据。该互补性包括方向与幅度，也包括观测和目标的实际支持；不是一种已被准确预测的普适量。较旧信息在特定背景误差下可能具有更合适的信号强度，更新过大也可能反向造成损失。不能把这概括成旧数据普遍更好或更多数据无用。

### 5.2 城市空间的条件作用

建筑使几何视域、水力连通域和统计相关域不一致。障碍约束协方差和路径距离具有物理意义，但正确几何不保证协方差幅度与时间传递正确。本研究的CEUS增量是把具体城市空间约束与背景误差依赖的移动—固定权衡放在匹配资源实验中研究，而不是提出新的最短路、克里金或偏差理论。新增几何提供独立受控空间复验，不足以估计地貌的一般因果效应。不能通过继续挑选有利布局制造普适性。

### 5.3 独立信息设计

同源系统误差不会因更多帧自动消失，独立测量必须约束原来无法识别的模式。单点单标量不等于整个二维场真值；正则化稳定不等于物理偏差被识别。独立但噪声大的锚点还可能把误差传到全局状态。MARV是相关真实方法证据，但本次缺乏实际影像对和充分时间配对，不能用文献替代本地复现，更不能推广为城市车载浅水精度。

### 5.4 局限和开放复算

限制包括B级视觉参考、未知局部表面—深均转换、CE坐标歧义、BFH尾段条件、生成粒子、初始地图辅助、有限几何、简化车辆策略以及非守恒速度更新。V2真实域预测失败依然存在，事后方向与所需修正不能输入实际选择器。所有负结果保留，本轮区分历史数组重算、新求解/锚点/栅格计算和哈希一致性核验。发布候选包可独立读数组复算，但尚未完成正式公共存档和作者责任确认，官方投稿指南403，不能宣称完整投稿合规已获核验。新增问题进入讨论，不再自动生成下一版软件任务。

## 6 结论

来源明确的真实速度信息具有条件重建价值，覆盖扩大不足以保证有效修正。观测支持、更新方向及幅度与当前背景误差的关系共同影响收益；相同空间资源下旧观测可增益或减益，移动与固定优势随过程和背景改变。恰当独立约束可消除特定共享误差歧义，但实际噪声仍限制稳定恢复。独立受控几何和原生网格提供有限复验。可靠真实域观测价值预测、外部移动平台精度及跨真实城市一般规律尚未成立。最终定位为LIMITED_MECHANISM_MANUSCRIPT，交付证据完整的限定机制论文，不强行宣布投稿成熟或普适创新。

## 数据、代码、声明及参考文献

数据与代码可用性、AI辅助披露和作者确认要求另见同目录文件。所有原始来源保留DOI与许可；未分配新的数据DOI。完整核验的参考文献见英文稿与references.bib，英文图注见figures/captions.md。作者仍需承担最终科学解释、引用及投稿责任。
'''
    write('manuscript/CEUS_FINAL_manuscript_zh.md',text)
    execution=f'''# HydroFlow-CEUS v2.3-FINAL 真实执行报告

## 决策

**LIMITED_MECHANISM_MANUSCRIPT**。F1/F2/F4为PASS_LIMITED，F3为BLOCKED。不宣称真实移动车载测速、V2预测可靠、跨城市规律或正式录用。原v2.2预测FAIL保留；本轮结束综合科研补证，不自动开启新版本。

## 已执行内容

P00在独立输出目录执行原独立数值程序：2394项主要损失、20486项检查无失败。历史保护清单3598个文件，覆盖ceus_v2/v21/v22非日志、非旧发布解压目录、非缓存及非网格临时文件；不是对所有历史字节作承诺。本轮逐数组计算{len(d)}项设计/支持损失与方向/幅值分解，所有重复设计不计作独立事件。

E1保留全部实际支持，O0–O5及交互有100项，年龄控制明确否定“更老方向一定更好”的简化解释。真实布局预测负例特异度0，72.22%为相关设计点估计而非现场风险概率。共同V1更新器评价另存common_engine_policy_controls.csv。

E2显式二维系统128参数、无锚秩126。重复1/4/16次不解除2维零空间，标量锚保留1维，独立向量可结构上消除。32次控制噪声实现显示锚点误差可使恢复恶化；满秩不能替代精度。锚点全部为合成容量试验，非真实仪器。

E3实际取得两套MARV的小型仪器资料、许可/元数据和EROS目录。2025下载返回HTML而非ZIP；2021影像仍需单独EarthExplorer获取。ADCP深均定义及跨日支持不能直接等同水面瞬时速度。结果表保持缺失数值，不伪造移动平台误差。

E4新增独立受控街道14个原生ANUGA模型、32个方法/过程/质量/策略设计；同预算J01移动领先、J02固定领先。新增H08/H09幅值背景细网格4次求解，配合已有原生参考，24项固定/移动方法对照；不是插值细化。最小实际NCC栅格控制已运行，已知正射相机补偿不能冒充PnP。公开地理请求406，第二真实地理复验受限。

## 主要实际数值

BFH完整支持单位转换、零时间锚改善范围：{100*b.EPE_gain.min():.3f}%–{100*b.EPE_gain.max():.3f}%。新增独立几何V2理想条件移动减固定收益百分点：

{md(jp.reset_index()[['history','kind','mobile_minus_fixed_pp']])}

H08/H09年龄、背景和网格完整结果不因负值删除。详细条件、引用和物理含义见四项实验报告及英文/中文论文。最终独立验证数量和隔离包结果以validation/final_readback.json及package_verification.json为准，不能用工程检查数代替科学结论。

## 执行与历史区别

历史数组复算：Liège/BFH/H04–H11/O0–O5/已有三网格与前端参考。新实际计算：二维独立锚点及32噪声实现、14个受控街道原生PDE、4个细网格背景、32个独立几何融合设计、24个新网格设计、实际NCC影像对、MARV请求与小文件解析。哈希检查只用于历史保护及包一致性。

## 论文和发布

完整英文/中文稿、Figure1–7 PNG/SVG/PDF及图注/数据来源已生成。官方CEUS指南403，投稿格式当前条款未完全核验。作者信息、基金、贡献、冲突、AI声明和正式永久公共存档仍需作者确认。无新DOI、无冒充已公开数据集。代码推送及真实提交另见git_sync.json。
'''
    write('reports/CEUS_FINAL_execution_report_zh.md',execution)
    reports={'E1_information_loss_mechanism_zh.md':'历史全部合格数组、O0–O5交互、年龄干预和预测失败见mechanism_decomposition_all_cases、observation_age_alignment、common_engine_policy_controls。恒等式不是独立机制证据。H08旧观测方向略降、幅度增强；H09整体减益。支持联合匹配，不能声称唯一因果归因。','E2_identifiability_and_anchor_report_zh.md':'实际矩阵和锚点噪声数组见identifiability_anchor_experiments。二维共同偏移零空间为2，单标量只能减少1。独立向量约束满秩；32次噪声实现显示精度不保证改善。零均值正则化不是独立物理信息；加性速度偏差模型不是完整相机尺度标定。','E3_external_mobile_validation_zh.md':'状态BLOCKED_EXTERNAL_EVIDENCE。实际取得ADCP及8061行EROS目录，来源记录含完整URL、HTTP、Content-Range、内容类型和哈希。2025档案返回4255字节HTML；2021影像需EarthExplorer单独获取。深均/水面、测量日与影像日不同必须保留。不存在实际影像测速对照，不报告虚假EPE。','E4_urban_sensing_tradeoffs_zh.md':'历史完整匹配预算与年龄控制保留；独立受控几何J01/J02策略方向反转，14个原生模型。新增三网格幅值背景对照H08移动、H09固定优势稳定但幅度变化。拓扑跨布局不普适。第二真实几何接口406，不能宣称跨城市实测。NCC影像控制仅已知正射相机，网格点参考/窗口代表性差异仍在。'}
    for name,body in reports.items():write('reports/'+name,'# '+name.replace('_',' ')+'\n\n'+body+'\n\n详见完整英文/中文论文的对应方法、结果和限制，以及同名机制表。')
    tasks=[('P00','PASS','历史复算与冻结'),('E1-1','PASS_LIMITED','全部合格数组含O0-O5与交互'),('E1-2','PASS_LIMITED','方向及幅度联合解释，含反例'),('E1-3','PASS_LIMITED','失败归因与共同更新器；不重写预测FAIL'),('E2-1','PASS','实际设计矩阵与二维零空间'),('E2-2','PASS_LIMITED','合成独立锚与32次有噪控制'),('E3','BLOCKED','已取仪器/目录，未取合格影像对'),('E4-1','PASS_LIMITED','全部预算/背景/过程配对'),('E4-2','PASS_LIMITED','独立受控几何，真实地理获取406'),('E4-3','PASS_LIMITED','真实原生细网格，幅度敏感'),('P05','PASS_LIMITED','三项贡献与既有理论边界'),('P06','PASS_LIMITED','完整论文和七图；作者责任/官方格式待确认'),('P07','PASS_LIMITED','研究证据包与数值复算；非正式公共DOI发布')]
    pd.DataFrame([dict(task=t,status=s,scope=x) for t,s,x in tasks]).to_csv(OUT/'reports/task_checklist.csv',index=False)

def verify():
    init();r=subprocess.run([sys.executable,'-I',str(OUT/'src/readback.py'),str(ROOT)],capture_output=True,text=True);(OUT/'logs/final_readback.log').write_text((r.stdout or '')+(r.stderr or ''),encoding='utf8')
    if r.returncode:raise RuntimeError('Independent array readback failed; see log')
    result=json.loads((OUT/'validation/final_readback.json').read_text(encoding='utf8'));tests=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(OUT/'tests'),'-v'],capture_output=True,text=True,cwd=ROOT);(OUT/'validation/unit_tests.txt').write_text(tests.stdout+tests.stderr,encoding='utf8')
    if tests.returncode:raise RuntimeError('Scientific contract tests failed')
    original=json.loads((OUT/'metadata/historical_sha256.json').read_text(encoding='utf8'));changed=[p for p,h in original.items() if not (ROOT/p).exists() or sha(ROOT/p)!=h];dump(OUT/'validation/historical_preservation.json',dict(files_checked=len(original),changed=changed,exclusions='old releases/logs/caches/checkpoints/temporary mesh and Python bytecode'))
    if changed:raise RuntimeError('Historical input/output modified')
    rows=[]
    for root in [OUT/'experiments/controlled_city/transient',OUT/'experiments/grid_city/transient']:
        for p in sorted(root.glob('*.npz')):
            z=load(p);mass=z['mass_balance'];file=save('native_audit/'+p.stem,mass_balance=mass,times=z['times'],area=z['area'],initial_volume_m3=z['initial_volume_m3'],solver=z['solver']);rows.append(dict(file=str(p.relative_to(OUT)),sha256=sha(p),max_mass_balance_error_m3=np.max(abs(mass[:,3])),relative_to_max_water_volume=np.max(abs(mass[:,3]))/max(np.max(mass[:,1]),1e-12),minimum_depth_m=mass[:,4].min(),max_speed_m_s=mass[:,5].max(),cells=len(z['area']),array_file=file))
    tab('native_PDE_final_audit',rows)
    for figure in range(1,8):
        for ext in ['png','svg','pdf']:
            if not (OUT/f'figures/Figure{figure}.{ext}').exists():raise RuntimeError('Missing figure')
    d=read('independent_geospatial_validation');counts=d.groupby(['history','kind','quality','method']).n_observations.nunique();assert (counts==1).all()
    # Verify identical coordinates, weights and observed values across amplitude grid scales.
    for h in ['H08','H09']:
        for st in ['fixed','moving']:
            base=load(OUT/f'experiments/grid/{h}_amplitude_dx3_{st}.npz')
            for dx in [1.5,1]:
                z=load(OUT/f'experiments/grid/{h}_amplitude_dx{dx:g}_{st}.npz')
                for key in ['weights','xy','times','obs_y','obs_nodes']:assert np.array_equal(base[key],z[key]),(h,st,dx,key)
    # Explicit image physics convention: one known camera displacement, no estimate from target velocities.
    z=load(OUT/'experiments/independent/image_chain.npz');finite=np.isfinite(z['uncompensated']).all(1);assert np.array_equal(finite,np.isfinite(z['known_camera_compensated']).all(1));assert np.allclose((z['known_camera_compensated']-z['uncompensated'])[finite],z['camera_delta_m']/z['dt_s'])
    acceptance=json.loads((OUT/'reports/final_scientific_acceptance.json').read_text(encoding='utf8'));assert next(g for g in acceptance['gates'] if g['gate']=='F3')['status']=='BLOCKED';assert acceptance['historical_V2_predictive_gate'].startswith('FAIL')
    dump(OUT/'validation/verification.json',dict(numeric_readback=result,contract_tests='6 passed',historical_files=len(original),changed_history=len(changed),native_models_audited=len(rows),grid_support_exact=True,image_known_pose_only=True,scientific_decision=acceptance['decision'],note='Engineering/numerical consistency does not certify physical accuracy'))
    print('FINAL_VERIFY',json.dumps(result),flush=True)

def package():
    # Preserve workspace-relative names. Independent readback requires no hidden imports or sources.
    files={};selected=set()
    for dirname in ['src','tests','configs','metadata','tables','reports','manuscript','figures']:
        for p in (OUT/dirname).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts and p.name not in ['running_job.json','running_grid_job.json','git_sync.json'] and not p.name.endswith('_completed.json'):selected.add(p)
    for p in (OUT/'experiments').rglob('*.npz'):
        if any(s in p.parts for s in ['anchors','anchor_mc','independent','grid','native_audit']):selected.add(p)
    for p in (OUT/'validation').glob('*'):
        if p.is_file() and p.name not in ['package_verification.json','final_readback.json']:selected.add(p)
    selected.add(OUT/'README_reproduction.md');selected.add(ROOT/'run_ceus_final.py')
    # Include only arrays needed by the actual declared readback tables, not raw imagery or PDE archives.
    d=read('mechanism_decomposition_all_cases')
    for rr in d.to_dict('records'):
        p=ROOT/rr['array_file'];selected.add(p)
        if rr['source']=='O0_O5_and_interaction_arrays':selected.add(p.parent/(rr['history']+'_target.npz'))
    # Small public USGS descriptions are citation evidence; raw instrument values remain linked, not repackaged.
    for p in (OUT/'sources').glob('doi_*.json'):selected.add(p)
    for p in [OUT/'metadata/marv_reference_registry.csv',OUT/'sources/independent_geography_request.json']:
        if p.exists():selected.add(p)
    write('LICENSE_AND_ATTRIBUTION.md','''# Research evidence attribution and release status

This is a local research candidate, not a newly licensed primary dataset or formal DOI release. New analysis code retains the repository's existing licensing status; contributors must confirm authorship and final code licensing. Original source terms are retained and are not replaced by a blanket new licence.

Included source-supported derived visual references: Li et al. (2022), DOI10.1038/s41597-022-01282-w, original Zenodo5254164, CC BY4.0 verified through the Zenodo API; BFHGO3, DOI10.57745/BFHGO3 and paper10.1029/2022WR032984, Etalab2.0 verified through the official Dataverse export. The changes comprise processing, reconstruction, support thinning and derived diagnostic arrays; these are not original author measurements. Preserve original source attribution and licence notices. Controlled numerical references and reconstructions are research derivatives. H04 empirical residuals originate from controlled rendered camera studies, not new human or field measurements. No large original videos, restricted images, USGS source ADCP tables, tokens or credentials are bundled. MARV sources are cited via the included actual registry.

This local candidate is not authorization to relicense third-party data. Before public repository deposit the authors must finalize per-source redistribution/license confirmation, archive the bundle permanently, and approve the data/AI/code statements. A standalone loss/rank verifier is included. Full PDE regeneration requires additional source environments documented in the README; the isolated readback needs only NumPy, pandas and SciPy.
''');selected.add(OUT/'LICENSE_AND_ATTRIBUTION.md')
    for p in selected:
        if not p.exists():raise RuntimeError('Required evidence missing '+str(p))
        files[str(p.relative_to(ROOT)).replace('\\','/')]=dict(bytes=p.stat().st_size,sha256=sha(p))
    manifest=OUT/'release/release_manifest.json';dump(manifest,dict(bundle_type='local derived research evidence candidate; not formal public release',files=files));destination=OUT/'release/HydroFlow-CEUS-v2.3-FINAL-research-evidence.zip'
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for rel in sorted(files):z.write(ROOT/rel,rel)
        z.write(manifest,'ceus_final/release/release_manifest.json')
    extraction=Path(tempfile.mkdtemp(prefix='hydroflow_ceus_final_'));checked=0
    with zipfile.ZipFile(destination) as z:
        for info in z.infolist():
            target=(extraction/info.filename).resolve()
            if not target.is_relative_to(extraction.resolve()):raise RuntimeError('Unsafe ZIP path')
        z.extractall(extraction)
    for rel,record in files.items():
        if sha(extraction/rel)!=record['sha256']:raise RuntimeError('Bundle hash mismatch '+rel)
        checked+=1
    t=datetime.datetime.now(datetime.timezone.utc).isoformat();r=subprocess.run([sys.executable,'-I',str(extraction/'ceus_final/src/readback.py'),str(extraction)],capture_output=True,text=True,cwd=extraction);(OUT/'logs/isolated_readback.log').write_text((r.stdout or '')+(r.stderr or ''),encoding='utf8')
    if r.returncode:raise RuntimeError('Isolated bundle readback failed')
    report=json.loads((extraction/'ceus_final/validation/final_readback.json').read_text(encoding='utf8'));assert Path(report['root'])==extraction.resolve();assert report['failed']==0
    dump(OUT/'validation/package_verification.json',dict(zip=str(destination),bytes=destination.stat().st_size,sha256=sha(destination),manifest_files=checked,independent_process=report,isolation_directory=str(extraction),status='PASS',not_formal_public_release=True))
    print('PACKAGE',destination.stat().st_size,sha(destination),flush=True)
