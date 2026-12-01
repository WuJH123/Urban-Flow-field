"""Two scoped revised packages, original candidate preserved byte-for-byte."""
from .revised_common import *
from .release import member_sources
import zipfile,tempfile,subprocess,sys,shutil
def docs(subset=False):
    p=REV/'release'/('README_qualified_zh.md' if subset else 'README_revised_zh.md')
    p.write_text('''# HydroFlow-Bench v0.3 revised scientific acceptance

本包适用修订协议，结论和精确范围见revised/reports/preproduction_acceptance_revised.json。限定V0/V1/R/Q可复用，不是V2/V3密集物理真值；qualified表示通过其限定等级与用途要求。没有以删除2px/70%/80%门槛为由把未知误差改称已知。

主产品：revised/velocity_fields。均值仅代表实际接受观测区间；读取time_support_fraction、valid_duration_s、sampling_gap_max_s、effective_sample_size、mean_random_se_m_s和missingness_bias_risk。随机SE不是总测量误差或95%CI；总误差未知用NaN。历史80%产品和原PSAT结论保留作对照。

独立复算：安装processing_code/requirements-pilot-v03.txt，运行`python -I verify_revised.py .`。该脚本直接读取原生向量、统计数组、MC场景、重建预测与原始测点关系，不导入生产指标函数。新鲜解压目录无需本地旧数据。

WASHTREET有示踪W-A和Liège允许条件V1估计；原始W-B控制点身份及水面几何未认证。无示踪混合反光以图样/Q为主。Tiber仅保留帧索引位移挑战，平均6.95Hz不当真实逐帧时间；历史名义速度对照不构成认证。R为离线推断，Q为质量/失败材料，均不冒充实测真值。源数据引用及许可保留，完整原视频按固定DOI获取。

本轮未启动正式全量生产，未创建新DOI或宣称正式数据仓库公开发布。未来批次须满足每个产品的时间、尺度、变量、参考和质量条件。
''',encoding='utf8');return p
def selected(full=True):
    sources={name:p for p,name in member_sources()}
    # New package has its own README and independent revised verifier.
    sources.pop('README_zh.md',None);sources['README_zh.md']=docs(not full);sources['verify_revised.py']=ROOT/'scripts/pilot_v03/verify_revised.py'
    for p in sorted(REV.rglob('*')):
        if not p.is_file() or p.name in ['release_manifest.json','qualified_release_manifest.json','release_reverification.json','qualified_subset_reverification.json','stage_cache.json','pipeline_cache.json','git_sync_receipt.json'] or p.suffix=='.log' or '__pycache__' in p.parts:continue
        sources[p.relative_to(OUT).as_posix()]=p
    sources['processing_code/configs/acceptance_protocol_v03_revised.yaml']=ROOT/'configs/acceptance_protocol_v03_revised.yaml';sources['processing_code/tests/test_pilot_v03_revised.py']=ROOT/'tests/test_pilot_v03_revised.py'
    if not full:
        # Keep the temporal package self-contained, but no old nominal Tiber speed field.
        sources={name:p for name,p in sources.items() if not name.startswith(('audit/','reports/','figures/','validation/')) and not (name.startswith('velocity_fields/washtreet_test4_')) and name not in ['references/perks_Tiber_visual.npz','metadata/product_catalog.csv','quality/real_domain_quality_validation.csv'] and not name.startswith('revised/figures/')}
        # Include unseeded Q-native inputs only because the independently checked statistics
        # retain diagnostics; certification excludes interpreting them as water velocities.
        for p in (OUT/'velocity_fields').glob('washtreet_test4_*/*/pairs.zarr'):
            for f in p.rglob('*'):
                if f.is_file():sources[f.relative_to(OUT).as_posix()]=f
        # Q-class Tiber displacements are separate from excluded legacy nominal velocities.
        sources.pop('references/perks_Tiber_visual.npz',None)
    return sources
def pack(full=True):
    sources=selected(full);manifest=dict(protocol='v0.3-revised-1',scope='conditionalV0/V1,R,Q; noV2/V3',qualified_subset=not full,files=[dict(path=n,bytes=p.stat().st_size,sha256=sha(p)) for n,p in sorted(sources.items())]);target=OUT/('HydroFlow-Bench-v0.3-revised-candidate.zip' if full else 'HydroFlow-Bench-v0.3-qualified-subset.zip');mp=REV/'release'/('release_manifest.json' if full else 'qualified_release_manifest.json');dump(mp,manifest)
    with zipfile.ZipFile(target.with_suffix('.zip.part'),'w',zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
        for n,p in sorted(sources.items()):z.write(p,n)
        z.write(mp,'release_manifest.json')
    target.with_suffix('.zip.part').replace(target);target.with_suffix('.zip.sha256').write_text(sha(target)+'  '+target.name+'\n',encoding='ascii');return target
def independent(target):
    with tempfile.TemporaryDirectory(prefix='revised_psat_',dir=OUT/'cache') as temporary:
        root=Path(temporary).resolve()
        with zipfile.ZipFile(target) as z:
            if any(not (root/n).resolve().is_relative_to(root) for n in z.namelist()):raise ValueError('Unsafe ZIP path')
            z.extractall(root)
        result=subprocess.run([sys.executable,'-I',str(root/'verify_revised.py'),str(root)],cwd=root,capture_output=True,text=True,encoding='utf8');log=REV/'logs'/(target.stem+'_verify');log.with_suffix('.stdout.json').write_text(result.stdout,encoding='utf8');log.with_suffix('.stderr.log').write_text(result.stderr,encoding='utf8')
        if result.returncode:raise RuntimeError('Revised isolated verification failed: '+result.stdout[-3000:]+' '+result.stderr[-3000:])
        j=json.loads(result.stdout);j.update(zip_sha256=sha(target),zip_bytes=target.stat().st_size,isolated_python=True,production_imports=False);receipt='qualified_subset_reverification.json' if 'qualified-subset' in target.name else 'release_reverification.json';dump(REV/'validation'/receipt,j);print('REVISED_ISOLATED_VERIFY',target.name,j['engineering_status'],j['checks'],j['decision'],flush=True);return j
def run():
    from .revised_reports import generate
    candidate=pack(True);result=independent(candidate);generate(result);candidate=pack(True);result=independent(candidate);subset=pack(False);qualified=independent(subset);return result,qualified
