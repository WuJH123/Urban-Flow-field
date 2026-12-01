"""Self-contained candidate ZIP and isolated independent scientific recomputation."""
from .common import *
import zipfile,shutil,tempfile,subprocess,sys
def preserve():
    original=json.loads((OUT/'audit/historical_files_frozen.json').read_text());changed=[]
    for r in original:
        p=ROOT/r['path']
        if not p.exists() or p.stat().st_size!=r['bytes'] or sha(p)!=r['sha256']:changed.append(r['path'])
    result=dict(status='PASS' if not changed else 'FAIL',files_checked=len(original),v01_files=sum(r['path'].startswith('pilot_v01/') for r in original),v02_files=sum(r['path'].startswith('pilot_v02/') for r in original),changed_or_missing=changed,v02_zip_sha256=sha(OLD/'HydroFlow-Bench-v0.2-candidate.zip'));dump(OUT/'audit/historical_preservation_final.json',result)
    if changed:raise RuntimeError('Historical bytes changed: '+str(changed))
    return result
def member_sources():
    # All newly derived products; exclude caches, raw videos, transient receipt and package itself.
    for name in ['audit','calibration','metadata','references','native_vectors','velocity_fields','quality','uncertainty','reconstruction','benchmark','validation','figures','reports','literature']:
        for p in sorted((OUT/name).rglob('*')):
            if not p.is_file() or p.name in ['release_reverification.json','stage_cache.json','cli_execution.json','git_sync_receipt.json','release_manifest.json'] or p.suffix in ['.part','.log'] or '__pycache__' in p.parts:continue
            if name=='literature' and p.suffix.lower() in ['.html','.txt','.pdf','.md']:continue
            if p.name.startswith('Fudaa_manual_'):continue
            yield p,p.relative_to(OUT).as_posix()
    for p in sorted((OUT/'sources/perks').glob('*.json')):yield p,p.relative_to(OUT).as_posix()
    for name in ['file_inventory.csv','candidate_members.csv']:
        p=OUT/'sources/perks'/name
        if p.exists():yield p,p.relative_to(OUT).as_posix()
    for name in ['RiverTiber','RiverBradano','RiverNoce']:
        for p in (OUT/'sources/perks/extracted'/name).rglob('*'):
            if p.is_file() and p.suffix in ['.xlsx','.txt']:yield p,p.relative_to(OUT).as_posix()
    p=OUT/'sources/perks_source_registry.csv';yield p,p.relative_to(OUT).as_posix()
    # Source manifests used for author scales and original local video byte inventory.
    for src,dest in [(OLD/'sources/washtreet/frame_inventory.parquet','sources/washtreet_original_frame_inventory.parquet'),(OLD/'sources/liege_record.json','sources/liege_record.json'),(ROOT/'data/metadata/6956608.json','sources/bodart_record.json')]:
        if src.exists():yield src,dest
    for p in sorted((ROOT/'scripts/pilot_v03').glob('*.py')):yield p,'processing_code/scripts/pilot_v03/'+p.name
    # Reused production code is supplied for replay, never imported by verifier.
    for folder in ['pilot_v02','pilot']:
        for p in sorted((ROOT/'scripts'/folder).glob('*.py')):yield p,'processing_code/scripts/'+folder+'/'+p.name
    for p in [ROOT/'run_pilot_v03.py',ROOT/'configs/pilot_v03.yaml',ROOT/'tests/test_pilot_v03.py',*sorted(ROOT.glob('requirements*.txt')),*sorted((ROOT/'scripts').glob('*.py'))]:
        if p.exists():yield p,'processing_code/'+p.relative_to(ROOT).as_posix()
    yield ROOT/'scripts/pilot_v03/verify_science.py','verify_release.py'
    for name in ['README_zh.md','LICENSES.md','CITATION.cff']:
        yield OUT/'release'/name,name
def docs():
    (OUT/'release/README_zh.md').write_text('''# HydroFlow-Bench v0.3 PSAT candidate

本包是最终小范围科学验收记录，包含条件性V1产品及真实失败证据。结论GO_CONDITIONAL，不启动全量生产；没有V2城市瞬时测速认证，不将Perks区域或单点参考扩展为密集真值。

实际数组在velocity_fields、references、reconstruction；数据字典metadata/data_dictionary.yaml，认证catalog和reports/production_whitelist.csv必须一同读取。NaN及UNKNOWN不是0。水体/固壁边界未认证，不能用矩形网格冒充拓扑。原生向量不填补，重建是另存的推断。作者图像采用原许可，原视频通过固定版本DOI获取，包内提供来源和校验。

新环境安装processing_code/requirements-pilot-v03.txt后，在本目录执行：
`python -I verify_release.py .`

独立验收脚本直接读取数组并复算几何、误差、时间支持及重建；不导入数据生产程序。退出0表示独立复算的工程完整性通过，科学闸门FAIL/BLOCKED仍保留。返回报告为JSON。

当前没有原始大型视频或整套处理TIFF；原始数据DOI来源和下载程序固定可追溯。发布包足以读取并复算新增产品及关键误差，重新运行图像测速仍需按DOI取得原始影像。未生成新DOI，也未宣称正式数据仓库公开发布。
''',encoding='utf8')
    (OUT/'release/LICENSES.md').write_text('''# Licenses and attribution

New v0.3 Python code: MIT (Copyright 2026 HydroFlow-Bench contributors; permission granted to use/copy/modify/distribute with copyright and license notice; provided AS IS without warranty).

Derived HydroFlow-Bench data: CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ . Original Bodart, WASHTREET and Liège data retain CC BY4.0, with original authors and fixed DOIs required in citations. Perks 4TU source v2 is CC0. Source policies and references are metadata, not relicensed papers. Full publisher HTML/text not redistributed in this package; access via primary DOI/URL and exact evidence registry. No original-author endorsement implied.

Bodart2022:10.1029/2022WR032251;10.5281/zenodo.6956608.
Naves2020:10.1038/s41597-020-0384-z;Naves2021:10.5194/hess-25-885-2021;source10.5281/zenodo.3239401.
Li2022:10.1038/s41597-022-01282-w;source10.5281/zenodo.5254164.
Perks2020:10.5194/essd-12-1545-2020;source10.4121/uuid:014d56f7-06dd-49ad-a48c-2282ab10428e,v2.
''',encoding='utf8')
    (OUT/'release/CITATION.cff').write_text('cff-version: 1.2.0\ntitle: "HydroFlow-Bench v0.3 PSAT candidate"\nversion: 0.3\nmessage: "Cite original source datasets and the actual repository commit; no new data DOI assigned."\nurl: "https://github.com/WuJH123/Urban-Flow-field"\nlicense: CC-BY-4.0\n',encoding='utf8')
def pack():
    docs();sources=dict((name,p) for p,name in member_sources());records=[dict(path=name,bytes=p.stat().st_size,sha256=sha(p)) for name,p in sorted(sources.items())];manifest=dict(version='0.3',dataset='HydroFlow-Bench PSAT candidate',certified_scope='V1 conditional; full scientific acceptance not achieved',files=records,raw_large_media='fixed source DOI, not duplicated',manifest_self_hash_excluded=True);dump(OUT/'release/release_manifest.json',manifest);dump(OUT/'reports/release_manifest.json',manifest)
    target=OUT/'HydroFlow-Bench-v0.3-PSAT-candidate.zip';part=target.with_suffix('.zip.part')
    with zipfile.ZipFile(part,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
        for name,p in sorted(sources.items()):z.write(p,name)
        z.write(OUT/'release/release_manifest.json','release_manifest.json')
    part.replace(target);target.with_suffix('.zip.sha256').write_text(sha(target)+'  '+target.name+'\n',encoding='ascii');return target
def isolated_verify(target=None):
    target=target or OUT/'HydroFlow-Bench-v0.3-PSAT-candidate.zip'
    with tempfile.TemporaryDirectory(prefix='psat_verify_',dir=OUT/'cache') as tmp:
        root=Path(tmp).resolve()
        with zipfile.ZipFile(target) as z:
            if any(not (root/m).resolve().is_relative_to(root) for m in z.namelist()):raise ValueError('Unsafe member path')
            z.extractall(root)
        process=subprocess.run([sys.executable,'-I',str(root/'verify_release.py'),str(root)],capture_output=True,text=True,encoding='utf8',cwd=root)
        (OUT/'logs/isolated_verify_stdout.json').write_text(process.stdout,encoding='utf8');(OUT/'logs/isolated_verify_stderr.log').write_text(process.stderr,encoding='utf8')
        if process.returncode:raise RuntimeError('Isolated verifier failed: '+process.stderr[-2000:]+' '+process.stdout[-4000:])
        result=json.loads(process.stdout);result.update(zip_sha256=sha(target),zip_bytes=target.stat().st_size,isolated_python=True,production_imports=False);dump(OUT/'validation/release_reverification.json',result);print('ISOLATED_PSAT',result['engineering_status'],result['checks'],result['scientific_status'],flush=True)
        return result
def run():
    from .reports import generate
    preserve();pack();result=isolated_verify();generate(result);pack();result=isolated_verify();dump(OUT/'validation/qualified_subset_decision.json',dict(created=False,reason='No V2/V3 real-city short-window product passed certification; retain allV1diagnostics in candidate and avoid misleading qualified shell'))
    return result
