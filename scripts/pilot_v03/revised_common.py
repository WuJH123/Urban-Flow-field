"""Separate user-revised protocol and products; original v0.3 remains readable."""
from .common import *
REV=OUT/'revised'
def init_revised():
    for name in ['metadata','calibration','velocity_fields','quality','uncertainty','references','reconstruction','validation','reports','release','figures','logs']:(REV/name).mkdir(parents=True,exist_ok=True)
    p=ROOT/'configs/acceptance_protocol_v03_revised.yaml';copy=REV/'metadata/revised_scientific_acceptance_protocol.yaml'
    if copy.exists() and copy.read_bytes()!=p.read_bytes():raise ValueError('Revised protocol changed; create explicit next revision, preserve previous results')
    if not copy.exists():copy.write_bytes(p.read_bytes())
def protocol():return yaml.safe_load((ROOT/'configs/acceptance_protocol_v03_revised.yaml').read_text(encoding='utf8'))
