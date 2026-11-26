import threading
import pytest
from app.services import jrc_concurrency as c
def test_keyed_serializes_and_cleans():
 c.configure(2);entered=[];gate=threading.Event();done=threading.Event()
 def one():
  with c.keyed('x'): entered.append(1);done.set();gate.wait()
 def two():
  with c.keyed('x'): entered.append(2)
 a=threading.Thread(target=one);b=threading.Thread(target=two);a.start();b.start();assert done.wait(.2);assert entered==[1];gate.set();a.join();b.join();assert entered==[1,2];assert not c._locks
def test_capacity_and_exception_release():
 c.configure(1)
 with pytest.raises(RuntimeError):
  with c.capacity():raise RuntimeError()
 with c.capacity():pass
def test_invalid_capacity():
 with pytest.raises(ValueError):c.configure(0)
