import threading,unittest
from queue_trial import process,Retryable,Quota

class Trial(unittest.TestCase):
    def setUp(self):
        self.stop=threading.Event()
        self.saved={}
    def save(self,k,v):
        if k!=v or k in self.saved:return False
        self.saved[k]=v
        return True
    def test_lesson(self):
        for width in (1,2,4):
            self.saved={}
            def read(k,a):
                if k==27 and not a:raise Retryable()
                return k
            r=process(378,read,self.save,width,self.stop)
            self.assertTrue(r['complete'])
            self.assertEqual(sorted(self.saved),list(range(1,379)))
    def test_limit(self):
        def read(k,a):
            if k==27:raise Quota()
            return k
        r=process(378,read,self.save,1,self.stop)
        self.assertEqual((r['reason'],len(self.saved)),('quota',26))
    def test_second_error(self):
        def read(k,a):
            if k==27:raise Retryable()
            return k
        r=process(378,read,self.save,2,self.stop)
        self.assertEqual(r['missing'],[27])
        self.assertFalse(r['complete'])
    def test_invalid_output(self):
        r=process(378,lambda k,a:k+1,self.save,2,self.stop)
        self.assertEqual(r['reason'],'verification')
        self.assertFalse(r['complete'])
    def test_unknown(self):
        def read(k,a):raise TimeoutError()
        r=process(378,read,self.save,4,self.stop)
        self.assertEqual(r['reason'],'unverified_error')
    def test_halt(self):
        self.stop.set()
        r=process(378,lambda k,a:k,self.save,4,self.stop)
        self.assertEqual(r['reason'],'paused')
        self.assertFalse(self.saved)
