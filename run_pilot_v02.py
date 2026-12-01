"""HydroFlow-Bench v0.2 bounded scientific pilot CLI."""
import os
for name in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ.setdefault(name,'1')
from scripts.pilot_v02.orchestrator import main
if __name__=='__main__':main()
