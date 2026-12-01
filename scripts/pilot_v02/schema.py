"""Evidence schema and provenance ledger: no silent promotions of evidence."""
from .common import *
import xarray as xr

def run(cfg):
 import zarr
 rows=[]
 for p in sorted((OUT/'velocity_fields').glob('*/*/pairs.zarr')):
  ds=xr.open_zarr(p);a=ds.attrs;name=a['sequence'];method=a['method'];is_bodart=name.startswith('01');is_pixel='pixel_only' in name
  corrected=dict(evidence_class='D',reference_class='C' if name.startswith(('01','02')) else 'B_AUTHOR_MEAN_ONLY',pairing_class='S5' if is_pixel else 'S3' if name.startswith('washtreet') else 'S2',reference_time_status='CONDITIONAL_FORWARD_FIELD_I' if is_bodart else 'NOT_PHYSICALLY_PAIRED' if is_pixel else 'AUTHOR_SAME_STEADY_TEST_NOMINAL60S_EXACT_REFERENCE_WINDOW_NOT_INDEPENDENTLY_ANCHORED_CONSERVATIVE_S3' if name.startswith('washtreet') else 'AUTHOR_SAME_VIDEO_APPLIED8_TO63S_DIFFERENT_SUPPORT')
  for store in p.parent.glob('*.zarr'):
   group=zarr.open_group(str(store),mode='a');group.attrs.update(corrected)
   for variable in group.array_keys():
    if variable in ['reference','reference_valid_mask']:variable_class=corrected['reference_class']
    else:variable_class='D'
    group[variable].attrs.update(dict(evidence_class=variable_class,source_id=name,reference_pairing=corrected['pairing_class']))
    if variable in ['velocity','raw_velocity','reference']:group[variable].attrs['units']=a['velocity_units']
    if variable in ['world_x','world_y']:group[variable].attrs['units']=a['coordinate_units']
    if variable in ['t_start','t_end','valid_duration_s']:group[variable].attrs['units']='s'
    if variable in ['pixel_x','pixel_y','forward_backward_px','algorithm_disagreement_px']:group[variable].attrs['units']='source_pixel'
    if variable=='geometry_valid':group[variable].attrs['meaning']='mapping numerically defined within analysis domain; NOT independent calibration certification'
    if variable=='valid':group[variable].attrs['meaning']='visual engineering QC; NOT independently proven physical accuracy'
   zarr.consolidate_metadata(str(store))
  a.update(corrected)
  calibrated=np.full(ds.valid.shape,-1,dtype='i1');qp=OUT/'uncertainty'/f'{name}_{method}_quality.npz'
  if qp.exists():
   with np.load(qp) as quality:calibrated=quality['calibrated_mask'].astype('i1')
  group=zarr.open_group(str(p),mode='a');array=group.create_array('calibrated_acceptance',data=calibrated,chunks=group['valid'].chunks,overwrite=True);array.attrs.update(dict(_ARRAY_DIMENSIONS=list(ds.valid.dims),meaning='-1 unknown/unvalidated transfer,0 abstain,1 accept at development-calibrated synthetic risk rule',evidence_class='D',confidence_interval=False));zarr.consolidate_metadata(str(p))
  masks=xr.Dataset({'visual_qc_valid':ds.valid,'mapping_defined':ds.geometry_valid,'calibrated_acceptance':(ds.valid.dims,calibrated),'analysis_domain':ds.analysis_domain,'t_start':ds.t_start,'t_end':ds.t_end},attrs=dict(source_sequence=name,method=method,water_segmentation=ds.attrs.get('water_segmentation_status'),statistical_confidence=False))
  masks.to_zarr(OUT/'masks/observability_masks.zarr',group=name+'/'+method,mode='a',zarr_format=2)
  native=OUT/'native_vectors'/f'{name}_{method}.parquet'
  if native.exists():
   df=pd.read_parquet(native);df['evidence_class']='D';df['reference_class']=corrected['reference_class'];df['pairing_class']=corrected['pairing_class'];df['calibrated_acceptance']=calibrated.ravel();table(native,df)
  summary=p.parent/'summary.json'
  if summary.exists():
   s=json.loads(summary.read_text(encoding='utf8'));s['attrs'].update(corrected);dump(summary,s)
  # Observation evidence and reference evidence are distinct classifications.
  rows.append(dict(source_id='bodart_sim1' if name.startswith(('01','02')) else 'washtreet_test'+name.split('test')[-1].split('_')[0],source_version='Zenodo6956608' if name.startswith(('01','02')) else 'Zenodo3239401',source_doi='10.5281/zenodo.6956608' if name.startswith(('01','02')) else '10.5281/zenodo.3239401',sequence_id=name,method=method,product=p.relative_to(OUT).as_posix(),source_start_frame=0,source_end_frame=int(ds.sizes['time']),pairs=int(ds.sizes['time']),t_start=float(ds.t_start.min()),t_end=float(ds.t_end.max()),coordinate_system='source_pixel_column_row' if is_pixel else 'Bodart_world_xy' if is_bodart else 'author_rectified_X_column_Y_row_provisional',coordinate_unit=a['coordinate_units'],velocity_unit=a['velocity_units'],observation_type='new_visual_estimate',evidence_class='D',reference_class='C' if name.startswith(('01','02')) else 'B_AUTHOR_VISUAL_MEAN_ONLY',reference_pairing=a['pairing_class'],geometry_status=a.get('geometry_status','ORTHOGRAPHIC_SOURCE_CAMERA'),reference_time_status=a.get('reference_time_convention','AUTHOR_NOMINAL_25FPS'),quality_status='observable_rules_not_statistical_CI',uncertainty_status='NOT_CALIBRATED',hydrodynamic_group='bodart_sim1' if name.startswith(('01','02')) else name.split('_regression')[0].split('_upstream')[0].split('_downstream')[0],interpolated=False,water_mask_status='analysis_rectangle_not_verified_water',license='CC-BY-4.0 with source attribution',config_sha256=signature(cfg)))
  if name.startswith('liege'):
   rows[-1].update(source_id='liege_BU_P1',source_version='Zenodo5254164',source_doi='10.5281/zenodo.5254164',coordinate_system='paper_X_equals_Fudaa_Y_paper_Y_equals_Fudaa_X',source_start_frame=200,source_end_frame=200+int(ds.sizes['time']),reference_time_status='AUTHOR_8_TO_63_SECONDS_SAME_SUBVIEW_MEAN_DIFFERENT_METHOD_SUPPORT',hydrodynamic_group='liege_BU',water_mask_status='source_single_street_walls_Xfudaa_.6_.8_no_full_district_mask')
  rows[-1]['reference_time_status']=corrected['reference_time_status']
 table(OUT/'metadata/product_catalog.csv',rows)
 dictionary={
 'evidence_class':{'A':'independent physical instrument','B':'verified visual/trajectory reference; inherited author visual mean explicitly qualified','C':'numerical simulation reference','D':'new visual estimate or reconstructed inference'},
 'pairing_class':{'S1':'same location, synchronous, same physical quantity','S2':'synchronous but different spatial/temporal support','S3':'same steady condition, non-synchronous','S4':'independent repeat under same condition','S5':'no reliable physical pairing'},
 'L0':'immutable externally archived original media, source SHA/CRC and DOI inventory; not duplicated in candidate ZIP',
 'L1':'camera/scale/time metadata and explicit non-identifiability',
 'L2':'native vectors and quality masks; missing values remain NaN',
 'L3':'duration-weighted windows with finite support, count and exact start/end',
 'L4':'references, sparse masks/observations/predictions and error recomputation arrays',
 'L5':'reports, metrics, figures, manifest and independent verifier',
 'velocity':'estimated water-surface pattern motion; no depth-average coefficient or mass-conservation claim',
 'valid':'engineering visual QC accepted; does not prove independent physical accuracy',
 'analysis_domain':'declared rectangle; not a manually verified water/obstacle/occlusion segmentation',
 'support_fraction':'finite contributing interval duration divided by actual clipped window duration',
 'reference':'simulation velocity interpolated spatially to native centers where present; temporal convention explicitly conditional',
 'raw_velocity':'unfiltered visual estimates, including failed or invalid measurements',
 'uncertainty':'quality proxies, not calibrated confidence intervals',
 'coordinate_status':'processed WASHTREET coordinate mapping derived from author grid dimensions and one-based centering; raw homography independent certification separate'}
 dump(OUT/'metadata/data_dictionary.json',dictionary)
 dictionary['calibrated_acceptance']='-1: no validated transfer/risk calibration,0: development-calibrated rule abstains,1: rule accepts. This does not define a statistical confidence interval. Visual-QC velocity fields and window products retain their original visual masks; inspect this separate risk flag.';dump(OUT/'metadata/data_dictionary.json',dictionary)
 text='''# HydroFlow-Bench v0.2 candidate data use

This is a conditional research candidate, not a certified field measurement product. Read validation/scientific_gates.json before reuse. All velocities are surface visual estimates; no conversion to depth-averaged velocity is applied. Published visual means and simulation arrays are explicitly separated from independent instruments.

Missing vectors are NaN. `valid` is a visual quality flag, not a statement of physical truth. Short windows expose finite duration support; 1500 frames at 25 Hz provide 1499 intervals / 59.96 s, not 60 s of measured pair support. The last 0.04 s is not fabricated. Author full-record mean comparisons have different support and algorithm settings.

L0 original videos/TIFFs are externally archived and not duplicated in this candidate ZIP. Source inventories provide acquisition URLs/DOIs, ZIP member CRC, SHA256 and original record metadata. The package contains native estimates, window fields, references and exact reconstruction masks and predictions needed to recompute the reported errors. To reproduce image processing, obtain the listed L0 media under each source license.

Run `python verify_release.py EXTRACTED_PACKAGE_DIRECTORY` using the supplied environment lock to independently recompute metrics. No access to the original project tree is required for package verification. The verifier does not import the production numerical functions.

New v0.2 code is distributed under MIT (CODE_LICENSE.txt); this does not relicense pre-existing repository code. Candidate derived data are CC-BY-4.0. Source data retain their source attribution requirements; USGS U.S. Government works retain their public-domain/disclaimer status. See metadata/source_licenses.json and CITATION.txt.
'''
 (OUT/'release/README.md').write_text(text,encoding='utf8')
 licenses=[]
 citations=[]
 for p in [ROOT/'data/metadata/6956608.json',ROOT/'data/metadata/1256007.json',V01/'metadata/washtreet_record.json',OUT/'sources/liege_record.json']:
  if p.exists():
   r=json.loads(p.read_text(encoding='utf8'));dump(OUT/'metadata/source_records'/('record_'+str(r.get('id'))+'.json'),r);licenses.append(dict(record=r.get('id'),doi=r.get('doi'),license=r.get('metadata',{}).get('license'),rights=r.get('metadata',{}).get('rights'),source=p.relative_to(ROOT).as_posix()));citations.append(str(r.get('metadata',{}).get('creators'))+' '+str(r.get('metadata',{}).get('title'))+' DOI '+str(r.get('doi')))
 dump(OUT/'metadata/source_licenses.json',dict(licenses=licenses,usgs='U.S. Government works; preserve USGS metadata and disclaimer',derived_data_license='CC-BY-4.0 https://creativecommons.org/licenses/by/4.0/',attribution_required=True,code_license='MIT for new v0.2 files only'))
 (OUT/'release/CITATION.txt').write_text('\n\n'.join(citations)+'\n\nUSGS DOI10.5066/P9DOXMW3, version2 February2026.\nHydroFlow-Bench v0.2 candidate, WuJH123/Urban-Flow-field; no candidate dataset DOI has been registered.',encoding='utf8')
 (OUT/'release/DATA_LICENSE.txt').write_text('HydroFlow-Bench v0.2 derived data: Creative Commons Attribution 4.0 International (CC-BY-4.0). https://creativecommons.org/licenses/by/4.0/\nCite the candidate and all relevant original sources in CITATION.txt. Original-source records retain their original license; USGS government works and disclaimers remain separate. No warranty of fitness or independently certified physical accuracy is made.',encoding='utf8')
 methods=[dict(source='Bodart2022 Case1',author='IA60;SAx[0,25],SAy[-10,10];30fps;corr>.85;750points',new='same prescribed parameters and count; declared full reference domain; exact author coordinates unknown',evidence='primary full methods Table2 and section3.2 verified; direct local HTTP blocked, web tool full text available',url='https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2022WR032251'),dict(source='Bodart2022 Case2',author='IA32,SAx[0,14],SAy[-5,5];15fps;.0115m/px;corr>.4;speed[.2,2]m/s',new='native image-space main benchmark; source-height mean/range conditional SI sensitivity, not exact rectified source reproduction',evidence='primary Table2,sections2.5/3.3; meanZ=.428,range[.407,.447],std=.0095m',url='https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2022WR032251'),dict(source='Naves2021',author='25Hz1500frames;1mm/px;28/24GRP;two-pass PIVLab50%overlap;4sigma+normalized median',new='single-pass64,nooverlap;PIV+Farneback;FB/SNR/normalized median rules; support-aware windows',evidence='full methods and original source descriptions',url='https://hess.copernicus.org/articles/25/885/2021/'),dict(source='Liege2022 BU P1 A1',author='Fudaa IA20;asymmetric search;corr[.6,.98];waterZ=.1m;1375frames,8..63s',new='single-pass40,nooverlap;source3DGRP DLT;top-origin conflict resolved on visible yellow targets;paper axes swapped',evidence='actual source XLSX report,33GRPs,video overlays;PDF origin statement conflicts with actual BU/P1 data',url='https://www.nature.com/articles/s41597-022-01282-w'),dict(source='Leitao2018',author='author SSIV/radar tables provided; fulltext local retrieval blocked',new='no inferred scale/clock/footprint fabricated',evidence='Zenodo original files + ETH metadata; missing calibration/sync/footprint flagged',url='https://doi.org/10.1016/j.jhydrol.2018.09.001')];table(OUT/'literature/method_evidence_matrix.csv',methods)
 return rows
