"""Independent reader for the self-contained feasibility release."""
from pathlib import Path
import xarray as xr
import pandas as pd
import argparse
parser=argparse.ArgumentParser();parser.add_argument("--release",type=Path,default=Path(__file__).resolve().parents[1]/"pilot_v01/release")
args=parser.parse_args()
root=args.release
field=xr.open_zarr(root/'data/01_particles/openpiv/pairs.zarr')
print(dict(field.sizes))
print(field.attrs)
print('Matrix-wide valid fraction (includes excluded ROI border):',float(field.valid.mean()))
print('Heldout ROI valid fraction:',float(field.valid.where(field.water_mask).where(field.time>=2,drop=True).mean()))
vectors=pd.read_parquet(root/'data/01_particles_openpiv.parquet')
print(vectors.head(3).to_string(index=False))
assert vectors.loc[~vectors.valid,['u_m_s','v_m_s']].isna().all().all()
