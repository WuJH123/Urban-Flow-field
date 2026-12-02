"""Unmodified upstream analytical test, with an explicit interpreter launcher.

Windows CreateProcess may resolve upstream's literal 'python' to base Python,
even inside a venv. Only the child launcher is replaced; numerical code and
all upstream assertions stay byte-identical to the PyPI 4.2.0 source archive.
"""
import os,sys,subprocess,runpy
from pathlib import Path
os.environ['OMP_NUM_THREADS']='1'
import anuga
case=Path(__file__).resolve().parents[2]/'local_validation_v1/transient/official_dam_break'
os.chdir(case)
sys.path.insert(0,str(case))
def explicit_launcher(script,args=None,**kw):
    return subprocess.call([sys.executable,script,'-alg',str(args.alg if args else 'DE1')])
anuga.run_anuga_script=explicit_launcher
sys.argv=['validate_dam_break_dry.py','-alg','DE1']
runpy.run_path('validate_dam_break_dry.py',run_name='__main__')
