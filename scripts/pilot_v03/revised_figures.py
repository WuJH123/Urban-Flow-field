"""Two focused revised evidence figures; original eight remain unchanged."""
from .revised_common import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import xarray as xr
plt.rcParams.update({'font.size':8,'svg.fonttype':'none','pdf.fonttype':42,'axes.spines.right':False,'axes.spines.top':False})
def save(fig,name):
    fig.tight_layout()
    for ext in ['svg','pdf','png']:fig.savefig(REV/'figures'/(name+'.'+ext),dpi=600,bbox_inches='tight')
    plt.close(fig)
def run():
    init_revised();d=pd.read_csv(REV/'validation/temporal_support_sensitivity.csv');g=d.groupby(['sequence','window_s','support_threshold']).agg(n=('accepted_nodes','sum'),all=('analysis_nodes','sum')).reset_index();g['coverage']=100*g.n/g['all'];fig,ax=plt.subplots(2,2,figsize=(7.2,5.6))
    for a,test,label in [(ax[0,0],'test1','a  Seeded source: statistic availability'),(ax[0,1],'test4','b  Unseeded source: pattern / Q only')]:
        for name,gg in g[g.sequence.str.contains(test)&g.support_threshold.isin([0,.8])].groupby('sequence'):
            for threshold,style in [(0,'-'),(.8,'--')]:
                z=gg[gg.support_threshold==threshold];a.plot(z.window_s,z.coverage,style,marker='o',ms=3,label=name.split('_')[-1]+(' all observed' if threshold==0 else ' >=80%'))
        a.set(xscale='log',xlabel='Nominal window (s)',ylabel='Finite local statistic (%)',ylim=(0,105),title=label);a.legend(fontsize=5,ncol=2)
    ds=xr.open_zarr(REV/'velocity_fields/washtreet_test1_upstream/deformation_piv/window_60s.zarr');sf=ds.time_support_fraction.values.ravel();neff=np.nanmin(ds.effective_sample_size.values,axis=-1).ravel();se=np.linalg.norm(ds.mean_random_se_m_s.values,axis=-1).ravel();good=np.isfinite(neff);ax[1,0].scatter(sf[good]*100,neff[good],s=4,alpha=.5);ax[1,0].set(xlabel='Actual valid time support (%)',ylabel='Estimated effective N (min component)',title='c  ACF-based precision is conditional');good=np.isfinite(se);ax[1,1].scatter(ds.sampling_gap_max_s.values.ravel()[good],se[good],s=4,alpha=.5);ax[1,1].set(xlabel='Maximum sampling gap (s)',ylabel='Conditional random SE norm (m/s)',title='d  SE is not total measurement error')
    fig.supxlabel('Actual Test1 upstream0-59.96s; missingness bias,geometry and material-motion errors are not removed by larger N.',fontsize=6);save(fig,'RevisedFigure01_temporal_support')
    budget=pd.read_csv(REV/'reports/geometry_uncertainty_budget.csv');h=pd.read_csv(REV/'calibration/water_height_sensitivity.csv');v=pd.read_csv(REV/'reports/velocity_uncertainty_budget.csv');fig,ax=plt.subplots(1,3,figsize=(7.2,3.1))
    for source,gg in budget.groupby('source'):
        sd=gg.scenario.str.extract(r'sd([0-9.]+)')[0].astype(float);ax[0].plot(sd,gg.velocity_sensitivity_p95_m_s,'o-',label=source)
    ax[0].set(xlabel='Assumed input pixel noise SD (px)',ylabel='Velocity difference scenario P95 (m/s)',title='a  Bootstrap / input sensitivity');ax[0].legend(fontsize=5);ax[1].plot(h.offset_m*1000,h.mean_velocity_difference_m_s,'o-');ax[1].set(xlabel='Assumed water-height offset (mm)',ylabel='Mean velocity difference (m/s)',title='b  Liege model height sensitivity');subset=v[~v.source.str.contains('Tiber')];ax[2].barh(subset.source,subset.one_px_velocity_sensitivity_m_s,color='#507c9c');ax[2].set(xlabel='1 px nominal velocity sensitivity (m/s)',title='c  Pixel errors have different scales');fig.supxlabel('Sensitivity scenarios, not calibrated95%confidence intervals. Constant map translation has measured0 velocity effect.',fontsize=6);save(fig,'RevisedFigure02_uncertainty_scope')
    table(REV/'figures/temporal_source_data.csv',g);table(REV/'figures/geometry_source_data.csv',budget)
    print('REVISED_EVIDENCE_FIGURES',2,flush=True)
if __name__=='__main__':run()
