import io,zipfile
from scripts.pilot.remotezip import RangeFile

def test_remote_zip_handles_end_directory_and_members_without_full_download():
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('one.txt','one');z.writestr('two.txt','two')
    source=buffer.getvalue();calls=[]
    def fetch(start,end):calls.append((start,end));return source[start:end+1]
    with zipfile.ZipFile(RangeFile(len(source),fetch)) as z:assert z.read('two.txt')==b'two'
    assert calls
