import unittest,copy
from compare_notes import compare,pin,PEOPLE,MARKER,phrases

class Notes(unittest.TestCase):
    def setUp(self):
        base=dict(first=1,last=20,observations='Наблюдение',rules='Нужно три. Ждать.',gaps='Неясно',anchors=[1],links=[[1,1]],detail=[20])
        zoom=dict(base,rules='Нужно три.',links=[[2,20]],anchors=[20])
        zoom.pop('detail')
        self.rows=[dict(label=stage+'-0',reply=x,side='A',output=pin(x),input='a'*64,images=ids)
                   for stage,x,ids in [('part',base,[1,20]),('zoom',zoom,[20])]]
        x=dict(zoom,zoom=[20],shown=[[1,0],[20,200]],anchors=[1,20])
        x['observations']+='\n'+MARKER+'1→1, 2→20'
        self.data=[{PEOPLE[0]:x}]
    def check(self,rows):
        return compare(rows,'A',self.data,{1:(0,100),2:(100,250)})
    def test_missing(self):
        self.assertEqual(self.check(self.rows[:1])['missing'],[0])
        with self.assertRaises(ValueError):self.check(self.rows+self.rows)
    def test_rebuild(self):
        out=self.check(self.rows)
        self.assertTrue(out['all_cache_rows_match'])
        self.assertFalse(out['model_verified'] or out['semantics_verified'])
        self.assertEqual(out['counts']['rules']['not_repeated'],1)
        self.assertEqual(phrases('Три. Три.').total(),2)
    def test_stale(self):
        for k,v in [('side','B'),('images',[1]),('output','b'*64)]:
            rows=copy.deepcopy(self.rows)
            rows[1][k]=v
            self.assertEqual(self.check(rows)['invalid'],[0])
        rows=copy.deepcopy(self.rows)
        rows[1]['reply']['rules']='Одной хватит.'
        rows[1]['output']=pin(rows[1]['reply'])
        self.assertEqual(self.check(rows)['invalid'],[0])
