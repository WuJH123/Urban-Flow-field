from scripts.pilot_v02.orchestrator import cache_ready

def test_failed_stage_is_not_a_successful_cache_even_when_files_match():
 output=[{'path':'field','sha256':'a','bytes':1}];record={'key':'same','outputs':output,'execution':{'status':'FAIL'}}
 assert not cache_ready(record,'same',output,True)
 record['execution']['status']='EXECUTED'
 assert cache_ready(record,'same',output,True)
 assert not cache_ready(record,'same',[{'path':'field','sha256':'changed','bytes':1}],True)
