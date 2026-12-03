"""Instrument data audit; source units precede any solver comparison."""
from .common import *
import h5py

def run():
    rows=[];series=[]
    for p in (ROOT/'pilot_v02/sources/liege/Dataset 2/Dataset 2').glob('*.h5'):
        with h5py.File(p) as f:
            name=next(iter(f));g=f[name];vals={k:float(np.asarray(g[k]).ravel()[0]) for k in ['QA','QB','QC','Q1','Q2','Q3','hA','hB','hC','h1','h2','h3','Ev']};qin=sum(vals[k] for k in ['QA','QB','QC'])/3600;qout=sum(vals[k] for k in ['Q1','Q2','Q3'])/3600
            rows.append(dict(layout=name,**vals,inlet_total_m3_s=qin,outlet_total_m3_s=qout,relative_mass_mismatch=(qout-qin)/qin,source_Q_unit='m3/hour: primary paper Table1',source_depth_unit='m',reference_surface_grid_shape=str(g['V'].shape),surface_not_depth_average=True,sha256=sha(p)))
            for k in ['QA_i','QB_i','QC_i','hA_i','hB_i','hC_i','h1_i','h2_i','h3_i']:
                a=np.asarray(g[k]);series.append(dict(layout=name,quantity=k,n=a.shape[1],time_start_s=a[0,0],time_end_s=a[0,-1],value_mean=float(np.nanmean(a[1])),time_monotonic=bool(np.all(np.diff(a[0])>0))))
    table(OUT/'tables/liege_instrument_summary.csv',rows);table(OUT/'tables/liege_time_series_support.csv',series)
    rr=[];compact=[]
    for p in (ROOT/'local_validation_v1/sources/experiment').glob('*Stage*tab'):
        d=pd.read_csv(p,sep=';',skiprows=2,header=None);t=pd.to_numeric(d.iloc[:,0],errors='coerce').to_numpy();a=d.apply(pd.to_numeric,errors='coerce').to_numpy();good=np.isfinite(t);t=t[good];a=a[good];m=np.isfinite(a[:,1:6]).all(1)
        if m.sum()>1:
            tt=t[m];flow=a[m,1:6]/1000;dt=np.diff(tt);adjacent=dt<=1.5*np.median(np.diff(t));balance=flow[:,0]-flow[:,1:].sum(1);dv=np.sum(dt[adjacent]*(balance[:-1][adjacent]+balance[1:][adjacent])/2);rr.append(dict(file=p.name,n=len(d),flow_n=int(m.sum()),t_start_s=tt[0],t_end_s=tt[-1],peak_Qin_m3_s=flow[:,0].max(),peak_sumQout_m3_s=flow[:,1:].sum(1).max(),integral_Qin_minus_Qout_complete_adjacent_support_m3=dv,complete_flow_support_s=dt[adjacent].sum(),largest_complete_flow_gap_s=dt.max(),not_full_event_storage_change=True,reference='ensemble average, 50 repetitions per primary paper',sha256=sha(p)))
            # Retain 1s subsampling for independently inspectable source quantities.
            for idx in np.arange(0,len(tt),50):compact.append(dict(file=p.name,t_s=tt[idx],Qin_m3_s=flow[idx,0],Qout_total_m3_s=flow[idx,1:].sum(),velocity_type='not_velocity'))
    table(OUT/'tables/bfh_hydrograph_audit.csv',rr);table(OUT/'data_processed/bfh_boundary_samples.parquet',compact)
    dump(OUT/'validation/physical_variable_audit.json',dict(liege_Q_conversion='m3/hour divided by3600; never assume L/s',liege_surface_reference='visual time-mean; not independent depth-averaged speed',bfh_Q='L/s divided by1000',bfh_depth='mm divided by1000',bfh_surface='PIV ensemble time windows, not depth-average',geometry_status='reconstruct dimensions and gauge positions from primary figures before quantitative solver pairing',no_universal_alpha=True))
    print('PHYSICAL_SOURCE',len(rows),'layouts',len(rr),'hydrographs',flush=True)
if __name__=='__main__':run()
