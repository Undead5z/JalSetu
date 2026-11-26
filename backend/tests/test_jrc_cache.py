import os,json
from pathlib import Path
from app.services.jrc_cache import fingerprint,valid,SCHEMA
def payload(identity):return {'cache_schema':SCHEMA,'identity':identity,'result':{'status':'available','areas_km2':{'district':1.0}}}
def test_fingerprint_reuse_and_strict_change(tmp_path):
 p=tmp_path/'x';p.write_bytes(b'abcd');a=fingerprint(p,tmp_path);assert fingerprint(p,tmp_path)==a
 stat=p.stat();p.write_bytes(b'wxyz');os.utime(p,ns=(stat.st_atime_ns,stat.st_mtime_ns));assert fingerprint(p,tmp_path)==a;assert fingerprint(p,tmp_path,strict=True)!=a
def test_cache_payload_validation():
 i={'x':1};assert valid(payload(i),i);assert not valid({'cache_schema':SCHEMA},i);bad=payload(i);bad['result']['areas_km2']['district']=float('nan');assert not valid(bad,i);assert not valid(payload(i),{'x':2})
def test_checksum_index_preserves_entries(tmp_path):
 a=tmp_path/'a';b=tmp_path/'b';a.write_bytes(b'a');b.write_bytes(b'b');fingerprint(a,tmp_path);fingerprint(b,tmp_path);data=json.loads((tmp_path/'source_checksums.json').read_text());assert {'a','b'}<=set(data)
