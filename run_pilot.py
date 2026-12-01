from scripts.pilot.pipeline import *
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',default=str(ROOT/'configs/pilot_v01.yaml'));p.add_argument('--stage',default='all');p.add_argument('--resume',action='store_true');p.add_argument('--verify-only',action='store_true');args=p.parse_args();cfg=load_config(args.config)
    from scripts.pilot.execution import run
    run(cfg,args)
