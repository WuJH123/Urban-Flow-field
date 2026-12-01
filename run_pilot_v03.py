"""Windows/Chinese-path HydroFlow-Bench PSAT v0.3 command line."""
import argparse
from scripts.pilot_v03.orchestrator import run
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',default='all',choices=['all']+[f'P{i:02}' for i in range(14)]);p.add_argument('--resume',action='store_true');p.add_argument('--offline',action='store_true');p.add_argument('--verify-only',action='store_true');p.add_argument('--download-budget-gb',type=float,default=5);p.add_argument('--workers',type=int,default=2);p.add_argument('--config',default='configs/pilot_v03.yaml');g=p.add_mutually_exclusive_group();g.add_argument('--original-only',action='store_true');g.add_argument('--revised-only',action='store_true');run(p.parse_args())
