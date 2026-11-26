"""Process-local coordination for expensive JRC comparisons."""
from contextlib import contextmanager
from threading import Lock, Semaphore
_locks:dict[str,tuple[Lock,int]]={};_guard=Lock();_limit=2;_semaphore=Semaphore(_limit)
def configure(limit:int):
 global _limit,_semaphore
 if limit<1:raise ValueError('comparison concurrency must be positive')
 with _guard:
  if limit!=_limit:_limit=limit;_semaphore=Semaphore(limit)
@contextmanager
def keyed(key:str):
 with _guard:
  lock,count=_locks.get(key,(Lock(),0));_locks[key]=(lock,count+1)
 lock.acquire()
 try:yield
 finally:
  lock.release()
  with _guard:
   _,count=_locks[key]
   if count==1:del _locks[key]
   else:_locks[key]=(lock,count-1)
@contextmanager
def capacity():
 _semaphore.acquire()
 try:yield
 finally:_semaphore.release()
