"""Candidate scheduler. Synthetic clients only. One pool per independent reader."""
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED

class Retryable(Exception):
    """Only use when a transient failure is known, never for an unknown submission."""

class Quota(Exception):
    pass

def process(n,reader,save,width,stop,*,max_retry_parts=20):
    if type(width) is not int or width not in (1,2,4) or type(n) is not int or n<=0:
        raise ValueError('size or worker count')
    done=set()
    retry=[]
    reason=None
    with ThreadPoolExecutor(max_workers=width) as pool:
        for attempt,group in enumerate((range(1,n+1),retry)):
            it=iter(group)
            busy={}
            while True:
                if stop.is_set():reason=reason or 'paused'
                while not reason and len(busy)<width:
                    key=next(it,None)
                    if key is None:break
                    busy[pool.submit(reader,key,attempt)]=key
                if not busy:break
                finished,_=wait(busy,return_when=FIRST_COMPLETED)
                for job in finished:
                    k=busy.pop(job)
                    try:
                        result=job.result()
                    except Retryable:
                        if attempt or len(retry)>=max_retry_parts:
                            reason=reason or 'retry_limit'
                        else:retry.append(k)
                    except Quota:
                        reason='quota'
                    except Exception:
                        reason=reason or 'unverified_error'
                    else:
                        if result is None or save(k,result) is not True:
                            reason=reason or 'verification'
                        else:done.add(k)
            if reason:break
    missing=sorted(set(range(1,n+1))-done)
    return dict(missing=missing,reason=reason,complete=not missing and not reason)
