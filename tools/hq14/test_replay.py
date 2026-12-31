import json,unittest
from replay import run,HERE,KEY,wire,preserve,bind,pin

class Replay(unittest.TestCase):
    def setUp(self):
        self.info=dict(lesson=KEY,part=10,model='test1',effort='test',side='Codex',first=100,last=104,
                       images=pin('synthetic1'),prompt=pin('test prompt'),zoom=[101,102])
        self.board=dict(observations='Виден уровень.',rules='Две свечи не подтверждают.',gaps='Граница неизвестна.')
        self.key=bind(self.info,self.board)
        self.change=['rules',0,'Только для этого примера. ',101]
        self.reply=dict(base=self.key,frames=[101,102],changes=[self.change])
    def test_sample(self):
        result=run(HERE.parents[1])
        self.assertEqual(result,json.loads((HERE/'replay.json').read_bytes()))
        self.assertEqual(result['common_zoom'],601)
        self.assertEqual(sum(x['exact_text_rebuilt'] for x in result['sides'].values()),751)
        self.assertEqual(sum(x['wrong_board_rejected'] for x in result['sides'].values()),751)
    def test_other_key(self):
        for field,value in dict(lesson='N',part=9,model='test2',side='Claude Code',first=99,last=103,
                                images=pin('other'),prompt=pin('other'),zoom=[102],effort='low').items():
            with self.subTest(field=field), self.assertRaises(ValueError):
                preserve({**self.info,field:value},self.board,self.reply,self.key)
        with self.assertRaises(ValueError):
            preserve(self.info,dict(self.board,rules='Две свечи подтверждают.'),self.reply,self.key)
    def test_bad_edit(self):
        for edits in ([self.change]*2,[['rules',0,'',101]],[['rules',0,'нет',104]],
                      [['rules',False,'нет',101]],[['rules',-1,'нет',102]],[['rules',60,'нет',102]],
                      [['drop',0,'нет',101]],[['rules',0,'Связи SRT → кадр (гипотезы): 1→102',101]]):
            with self.assertRaises(ValueError):
                preserve(self.info,self.board,dict(self.reply,changes=edits),self.key)
    def test_no_auto_accept(self):
        for extra in ['Подтверждают. ','Только вверх. ','Только вниз. ','Кроме ситуации на 1ч. ',' ','Три. ']:
            if not extra.strip():continue
            r=preserve(self.info,self.board,dict(self.reply,changes=[['rules',0,extra,101]]),self.key)
            self.assertEqual(r['input'],wire(self.board))
            self.assertEqual(r['proposed']['gaps'],self.board['gaps'])
            self.assertFalse(r['approved'] or r['training'])
    def test_scenarios(self):
        from scenarios import estimate
        out=estimate(HERE.parents[1])
        self.assertEqual(out,json.loads((HERE/'scenarios.json').read_bytes()))
        self.assertTrue(out['forecast_only'])
        self.assertEqual(len(out['scenarios']),6)
        for x in out['scenarios']:
            self.assertGreater(x['projected_s'],x['prep_s'])
            self.assertGreater(x['available_s'],0)
            self.assertEqual(set(x['readers']),{'Codex','Claude Code'})
