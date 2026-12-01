"""P00: immutable prospective protocol and full historical byte manifest."""
from .common import *
def run():
    init();c=cfg();protocol=OUT/'metadata/acceptance_protocol_v03.yaml'
    if protocol.exists():
        old=yaml.safe_load(protocol.read_text(encoding='utf8'))
        if old['configuration']!=c: raise ValueError('Frozen protocol changed: create a new explicit protocol version')
        print('PROTOCOL_ALREADY_FROZEN',flush=True);return
    state=dict(utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),head=git('rev-parse','HEAD'),git_status=git('status','--porcelain'),configuration=c,protocol_version=1,historical_test='v0.2-exposed regression, not unseen',manual_reference='requires actual independent human annotation; automated tracks cannot pass G5',decision='no full production in this run',models=['A source projective','B radial sensitivity only without independent intrinsics','C only if independent height evidence exists'],source_error_selection_forbidden=True)
    protocol.write_text(yaml.safe_dump(state,allow_unicode=True,sort_keys=False),encoding='utf8')
    dump(OUT/'metadata/development_test_split.json',dict(washtreet_development=[0,10],washtreet_regression=[10,59.96],bodart_development=[0,2],bodart_regression=[2,6.6666667],perks_development='Tiber/Bradano; fixed algorithm and source geometry, no reference-tuned scaling',perks_unseen='Noce',manual_annotation='all new independently reviewed tracks; not yet collected',same_simulation_all_visual_versions=True))
    table(OUT/'metadata/frozen_roi_registry.csv',[dict(source='WASHTREET',roi=k,left=v[0],top=v[1],width=v[2],height=v[3],scope='historical, not newly unseen') for k,v in c['washtreet']['rois'].items()])
    (OUT/'metadata/threshold_justification.md').write_text('# 前验阈值\n\n沿用v0.2：几何2 px，独立距离2%，时间支持80%，粒子偏差5%、EE<1px比例70%、覆盖目标70%、作者均值相对误差15%。这些是内部目标，不是期刊录用标准。核心ROI空间覆盖50%仅作工程目标。真实仪器精度未知时不设虚构误差阈值；只报告实际误差及参考限制。人工轨迹目标60条，自动轨迹不计数。开发只按图像质量与覆盖选择，不按测试或仪器误差选参数。\n',encoding='utf8')
    table(OUT/'metadata/physical_reference_registry.csv',[dict(source=s,evidence=e,definition=d,pairing_status=p) for s,e,d,p in [('Bodart','C','simulation surface xy velocity','conditional field_i'),('WASHTREET','B','published visual steady mean','source acquisition; exact mean interval unanchored'),('Liege','B','Fudaa 8..63s visual mean','same source view'),('Perks Tiber','A','radar surface region mean','pending actual file audit'),('Perks Bradano/Noce','A','current meter surface point','pending actual file audit'),('Leitao/USGS','A','unresolved spatial/temporal operator','BLOCKED; no new evidence')]])
    files=[]
    for name in ['pilot_v01','pilot_v02']:
        for p in sorted((ROOT/name).rglob('*')):
            if p.is_file(): files.append(dict(path=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,sha256=sha(p)))
        print('FROZEN_HISTORY',name,len(files),flush=True)
    dump(OUT/'audit/historical_files_frozen.json',files)
    dump(OUT/'audit/freeze_receipt.json',dict(protocol_sha256=sha(protocol),historical_files=len(files),code_input_commit=state['head'],candidate_zip_sha256=sha(OLD/'HydroFlow-Bench-v0.2-candidate.zip')))
if __name__=='__main__': run()
