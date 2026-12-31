"""Bounded ordered prefetch. render(task) returns (TemporaryDirectory, images)."""
from concurrent.futures import ThreadPoolExecutor
from collections import deque

class BoardWindow:
    """Only render the first set before consumption starts. No model calls here."""
    def __init__(self,tasks,render,workers=2):
        if type(workers)!=int or not 1<=workers<=4:raise ValueError('Нужно от 1 до 4 рабочих потоков.')
        self.tasks=iter(tasks)
        self.render=render
        self.limit=workers
        self.pending=deque()
    def _fill(self,limit):
        while len(self.pending)<limit:
            try:t=next(self.tasks)
            except StopIteration:break
            self.pending.append((t,self.pool.submit(self.render,t)))
    def __enter__(self):
        self.pool=ThreadPoolExecutor(max_workers=self.limit)
        try:self._fill(1)
        except BaseException:
            self.pool.shutdown(wait=True,cancel_futures=True)
            raise
        return self
    def take(self,task):
        if not self.pending or self.pending[0][0] is not task:
            raise ValueError('Нарушен порядок заданий.')
        _,job=self.pending.popleft()
        ready=job.result()
        try:self._fill(self.limit)
        except BaseException:
            ready[0].cleanup()
            raise
        return ready
    def __exit__(self,*exc):
        self.pool.shutdown(wait=True,cancel_futures=True)
        while self.pending:
            _,job=self.pending.popleft()
            if not job.cancelled() and job.exception() is None:
                job.result()[0].cleanup()
