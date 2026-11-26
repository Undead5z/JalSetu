"""Persistent source fingerprints for JRC comparison cache (metadata reuse is not integrity proof)."""
import hashlib,json,math
from threading import Lock
_index_lock=Lock()
from pathlib import Path
SCHEMA=2
def checksum(path:Path)->str:
 h=hashlib.sha256()
 with path.open('rb') as f:
  for x in iter(lambda:f.read(1024*1024),b''):h.update(x)
 return h.hexdigest()
def fingerprint(path:Path,cache:Path,strict=False)->str:
 with _index_lock:
  index=cache/'source_checksums.json'
  try:data=json.loads(index.read_text())
  except (FileNotFoundError,json.JSONDecodeError):data={}
  s=path.stat(); meta={'size':s.st_size,'mtime_ns':s.st_mtime_ns};old=data.get(path.name)
  if strict or not old or old['meta']!=meta:
   data[path.name]={'meta':meta,'sha256':checksum(path)};tmp=index.with_suffix('.tmp');tmp.write_text(json.dumps(data));tmp.replace(index)
  return data[path.name]['sha256']
def valid(payload,identity):
 try:
  return payload['cache_schema']==SCHEMA and payload['identity']==identity and payload['result']['status'] in ('available','unavailable_no_common_valid_pixels') and all(math.isfinite(x) for x in payload['result']['areas_km2'].values())
 except (KeyError,TypeError):return False
