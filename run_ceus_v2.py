"""Reproducible CEUS research entry point; scientific BLOCKED is not software failure."""
import os
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ.setdefault(key,'1')
import argparse,importlib,time,traceback,json
from ceus_v2.src.common import *

def main():
    p=argparse.ArgumentParser();p.add_argument('--stage',default='all',choices=['preflight','acquire','audit','vision','hydrodynamics','fusion','mobile','figures','manuscript','all']);p.add_argument('--verify-only',action='store_true');p.add_argument('--resume',action='store_true');p.add_argument('--offline',action='store_true');p.add_argument('--history-audit',action='store_true');args=p.parse_args();init()
    if args.verify_only:
        from ceus_v2.src.verify_science import run
        return 0 if run(history=args.history_audit)['engineering_integrity'] else 1
    from ceus_v2.src.checkpoint import verify_browser_sources
    verify_browser_sources()
    stages=['preflight','acquire','audit','vision','hydrodynamics','fusion','mobile','figures','manuscript'] if args.stage=='all' else [args.stage];status=[]
    for stage in stages:
        start=time.time();print('STAGE_START',stage,flush=True)
        try:
            from ceus_v2.src.checkpoint import reusable,record
            if args.resume and stage!='acquire' and reusable(stage):
                status.append(dict(stage=stage,status='CACHED_HASH_VERIFIED',seconds=time.time()-start));dump(OUT/'reports/stage_execution.json',status);print('STAGE_CACHED',stage,flush=True);continue
            if stage=='preflight':importlib.import_module('ceus_v2.src.preflight').run()
            if stage=='acquire':
                importlib.import_module('ceus_v2.src.acquire').run(offline=args.offline);importlib.import_module('ceus_v2.src.download').run(offline=args.offline);extra=importlib.import_module('ceus_v2.src.extra_sources');extra.usgs(args.offline);extra.citations(args.offline)
            if stage=='audit':importlib.import_module('ceus_v2.src.external').run();importlib.import_module('ceus_v2.src.physical_sources').run()
            if stage=='vision':importlib.import_module('ceus_v2.src.vision').run();importlib.import_module('ceus_v2.src.tweed_pixel').run()
            if stage=='hydrodynamics':
                h=importlib.import_module('ceus_v2.src.hydrodynamics');h.run();h.render();importlib.import_module('ceus_v2.src.liege_model').run();importlib.import_module('ceus_v2.src.bfh_model').run();importlib.import_module('ceus_v2.src.sensitivity').run()
            if stage=='fusion':importlib.import_module('ceus_v2.src.fusion').run();importlib.import_module('ceus_v2.src.physics_fusion').run();importlib.import_module('ceus_v2.src.holdout').run()
            if stage=='mobile':importlib.import_module('ceus_v2.src.mobile').run();importlib.import_module('ceus_v2.src.modes').run();importlib.import_module('ceus_v2.src.diagnostics').run();importlib.import_module('ceus_v2.src.products').run()
            if stage=='figures':importlib.import_module('ceus_v2.src.figures').run()
            if stage=='manuscript':importlib.import_module('ceus_v2.src.report').run()
            record(stage);status.append(dict(stage=stage,status='EXECUTED',seconds=time.time()-start))
        except Exception as e:
            traceback.print_exc();status.append(dict(stage=stage,status='EXECUTION_FAILED',error=str(e),seconds=time.time()-start))
        dump(OUT/'reports/stage_execution.json',status)
    if args.stage=='all' and all(s['status'] in ['EXECUTED','CACHED_HASH_VERIFIED'] for s in status):
        from ceus_v2.src.verify_science import run
        run(history=args.history_audit)
    return int(any(s['status']=='EXECUTION_FAILED' for s in status))
if __name__=='__main__':raise SystemExit(main())
