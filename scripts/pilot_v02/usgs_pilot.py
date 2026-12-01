from .common import *
from .sources import Budget
from .production import motion_pair
import av,cv2

def run(cfg,offline=False):
 folder=OUT/'sources/usgs';r=json.loads((OUT/'sources/usgs_videos.json').read_text(encoding='utf8'));f=next(f for f in r['files'] if f['name']=='ACS.MP4');budget=Budget(cfg['resources']['download_budget_gb'],offline);checksum=f.get('checksum',{});checksum=checksum['type'].lower()+':'+checksum['value'] if checksum else None
 dump(OUT/'references/usgs_full_file_fallback_plan.json',dict(reason='Standalone227.6MB video rejects HTTP Range; explicit bounded GET fits remaining20GB pilot budget',video_bytes=f['size'],remaining_bulk_budget_bytes=budget.limit-budget.state['bytes'],whole_archive_download=False))
 try:p=budget.full_file(f['downloadUri'],folder/'ACS.MP4',f['size'],checksum)
 except Exception as e:
  dump(OUT/'validation/usgs_minimal_pilot.json',dict(status='BLOCKED_VIDEO_ACQUISITION',error=str(e),instrument_pairing='S5'));return
 gcp=pd.read_csv(folder/'66aa4279d34e20d4a0357647/ground_control.csv');gcp=gcp[gcp.ID.str.startswith('ACS')];points=gcp[['X (pixels)','Y (pixels)']].values;scale=19.2/np.linalg.norm(points[1]-points[0]);timeline=[];raw=[];q=[];previous=None;left=1600;top=1450;w=768;h=512
 with av.open(str(p)) as video:
  for i,f in enumerate(video.decode(video=0)):
   t=float(f.pts*f.time_base)
   if t>5:break
   image=f.to_ndarray(format='gray')[top:top+h,left:left+w];timeline.append(dict(frame=i,pts=f.pts,time_base=str(f.time_base),time_s=t))
   if previous is not None:
    pt,a=previous;x,y,motion,diag=motion_pair(a,image);flow,snr,fb=motion['openpiv'];raw.append(flow/(t-pt));q.append(snr)
   previous=(t,image)
 np.savez_compressed(OUT/'references/usgs_ACS_pixel_pilot.npz',pixel_velocity=np.asarray(raw),provisional_similarity_velocity=np.asarray(raw)*scale,pixel_xy=np.stack([x+left,y+top],-1),match_snr=np.asarray(q),t_start=np.array([a['time_s'] for a in timeline[:-1]]),t_end=np.array([a['time_s'] for a in timeline[1:]]),provisional_scale_m_per_px=scale)
 table(OUT/'references/usgs_ACS_decode_timeline.csv',timeline);spectra=pd.read_csv(folder/'66aa4ac3d34e20d4a03576ba/radar_spectra.csv');part=spectra[spectra['Site ID']=='ACS'];table(OUT/'references/usgs_ACS_radar_records.csv',part)
 dump(OUT/'validation/usgs_minimal_pilot.json',dict(status='COMPUTED_PIXEL_AND_PROVISIONAL_SCALE_ONLY',frames=len(timeline),duration_s=timeline[-1]['time_s']-timeline[0]['time_s'],source_sha256=sha(p),scale_m_per_pixel=float(scale),scale_basis='two source GCPs, similarity assumption only; independent perspective/scale holdout absent',UAV_stabilized=False,radar_records=len(part),video_creation_time='2023-06-13T09:52:24Z',radar_measurement_times=sorted(part['Measurement Time'].astype(str).unique().tolist()),instrument_pairing='S5',independent_physical_error_m_s=None,block_reason='Clock offset, perspective and radar image footprint unresolved; source maximum-velocity radar statistic cannot be equated to arbitrary image ROI. No ADCP-depth-average velocity treated as surface truth.'))

if __name__=='__main__':run(yaml.safe_load((ROOT/'configs/pilot_v02.yaml').read_text(encoding='utf8')))
