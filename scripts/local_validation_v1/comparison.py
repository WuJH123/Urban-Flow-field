"""Conservative, dimension-specific competitor audit with explicit unknowns."""
from .common import *

def run():
    dimensions='raw_video real_city_flood transient_hydraulics camera_calibration moving_camera material_reference per_pair_displacement metric_velocity time_support visibility camera_motion_reference path_sampling async_target license reproducible_interface'.split()
    sources={
      'Bodart':('10.1029/2022WR032251','pilot_v03 Bodart reference arrays and original source registry',dict(raw_video=True,camera_calibration=True,material_reference=True,metric_velocity=True,per_pair_displacement=True,time_support=True)),
      'Naves':('10.5194/hess-25-885-2021','source corrected imagery and published methods; existing primary registry',dict(raw_video=True,camera_calibration=True,metric_velocity=True,time_support=True)),
      'Liege':('10.1038/s41597-022-01282-w','actual BU/P1 source video, Fudaa report and GRP; source license record',dict(raw_video=True,camera_calibration=True,metric_velocity=True,time_support=True,license=True)),
      'Perks':('10.5194/essd-12-1545-2020','existing source primary registry; raw reference qualification from prior work',{}),
      'MURI':('10.57745/BFHGO3','complete actual21-file API list and original CSV headers',dict(raw_video=False,transient_hydraulics=True,metric_velocity=True,time_support=True,license=True)),
      'MARV2023':('10.1029/2022WR033822','USGS author publication abstract and actual ScienceBase metadata/XML; image pixels not downloaded',dict(moving_camera=True,metric_velocity=True,path_sampling=True)),
      'MARV2025':('10.1029/2025WR043181','primary paper methods: camera intrinsic and GNSS/IMU geometry, image-based PTV',dict(moving_camera=True,metric_velocity=True,camera_calibration=True,path_sampling=True)),
      'RiveDeGier':('10.57745/EITAMZ','actual six video/project pairs, source per-pair velocity files, source README/API',dict(raw_video=True,real_city_flood=True,camera_calibration=True,metric_velocity=True,per_pair_displacement=True,time_support=True,license=True)),
      'FRED':('10.48550/arXiv.2605.22018','author preprint v2 abstract, paragraphs1–3; not raw archive inspection',dict(moving_camera=True,camera_motion_reference=True)),
      'HydroFlow_local':('LOCAL_NOT_ARCHIVED','actual final arrays and independent verifier',dict(raw_video=True,real_city_flood=True,transient_hydraulics=True,camera_calibration=True,moving_camera=True,material_reference=True,per_pair_displacement=True,metric_velocity=True,time_support=True,visibility=True,camera_motion_reference=True,path_sampling=True,async_target=True,license=True,reproducible_interface=True))}
    rows=[]
    for source,(doi,evidence,known) in sources.items():
        for dim in dimensions:
            status='NOT_VERIFIED' if dim not in known else 'CONFIRMED_PRESENT' if known[dim] else 'CONFIRMED_ABSENT'
            limitation='Presence is scoped to documented source; unknown is not absence'
            if source=='FRED':limitation='Driving water-hazard semantics and vehicle localization described; hydrodynamic water-motion truth NOT_VERIFIED. Not downloaded or included here.'
            if source.startswith('MARV'):limitation='Natural rivers, not real city-flood mobile truth; our own image-based reproduction remains BLOCKED'
            if source=='HydroFlow_local':limitation='Mixed sources: real flood conditionals; known camera/material references synthetic; async targets numerical, never all capabilities in one real acquisition'
            if source=='MURI' and dim=='raw_video':limitation='Confirmed absent only in the actual21-file V1.0 repository listing, not a claim that experiment never filmed'
            rows.append(dict(source=source,doi=doi,dimension=dim,status=status,primary_evidence=evidence,limitation=limitation))
    table(OUT/'literature/competitor_dataset_matrix.csv',rows)
    dump(OUT/'literature/targeted_new_primary_review.json',dict(date='2026-12-02',FRED=dict(url='https://arxiv.org/abs/2605.22018v2',verified='Actual author abstract describes images/LiDAR/IMU-GNSS, five locations and water-hazard labels; no water velocity reference inferred',status='NOT_DOWNLOADED_NOT_INCLUDED'),MARV2023=dict(url='https://www.usgs.gov/publications/moving-aircraft-river-velocimetry-marv-framework-and-proof-concept-tanana-river',verified='Author agency abstract describes moving aircraft orthorectification/frame overlap/PIV/grid aggregation; clear tributary failure also reported'),MARV2025=dict(url='https://doi.org/10.1029/2025WR043181',verified='Primary methods describe GNSS/IMU/intrinsics/terrain-control geometry; no first mobile river velocimetry claim for HydroFlow'),no_exhaustive_novelty_search_claim=True))

if __name__=='__main__':run()
