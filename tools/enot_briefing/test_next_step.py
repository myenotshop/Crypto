import unittest
from dataclasses import replace
from next_step import Context, suggest, attribution

class NextStep(unittest.TestCase):
    def test_examples(self):
        a = Context(limit_lifted=True, interrupted=True)
        b = Context(spread_case=True)
        cases = [(a, "resume"), (replace(a,status="stopped"),"resume"),
                 (replace(a,status="working"),None), (replace(a,status="done"),None),
                 (replace(a,interrupted=False),None), (replace(a,limit_lifted=False),None),
                 (b,"basis"), (replace(b,cross_asset_check="queued"),None),
                 (replace(b,cross_asset_check="done"),None), (Context(),None),
                 (replace(a,spread_case=True),"resume")]
        for case, expected in cases:
            with self.subTest(case=case):
                h = suggest(case)
                self.assertEqual(h.code if h else None, expected)
                if h:
                    self.assertIsNone(suggest(replace(case,seen=frozenset({h.code}))))
                    self.assertIsNone(suggest(replace(case,current=False)))
                    self.assertIsNone(suggest(replace(case,planned_pause=True)))
        with self.assertRaises(ValueError):
            suggest(replace(a,status="bad"))
        with self.assertRaises(ValueError):
            suggest(replace(a,current="yes"))

    def test_decomposition(self):
        cases = [(102,100,"spot"),(110,108,"perp"),(105,103,"both"),
                 (112,110,"perp"),(100,98,"spot"),(111,99,"no_convergence"),
                 (104,94,"no_convergence"),(100,102,"crossed")]
        for s,f,tag in cases:
            for sign in (1,-1):
                a,b,c,d = [105+sign*(v-105) for v in (110,100,s,f)]
                result,x,y = attribution(a,b,c,d,complete=True)
                self.assertEqual(result,tag)
                self.assertEqual(x+y,10-sign*(c-d))
        self.assertEqual(attribution(100,100,90,95,complete=True)[0],"no_gap")
        self.assertEqual(attribution(110,100,105,103,complete=False)[0],"unknown")
        self.assertEqual(attribution(110,100,105,float("nan"),complete=True)[0],"unknown")

    def test_style(self):
        from next_step import Card, present
        from itertools import product
        hint = suggest(Context(spread_case=True))
        for mood, danger, decision in product(
                ("steady","warm","wry","quiet","undefined"), (False,True),
                ("ждать","пропуск","нет данных")):
            card = Card(decision,"Лента опоздала","Исполнение неизвестно",
                        "Повтор запрещён", danger)
            result = present(card,hint,mood)
            self.assertIs(result.facts, card)
            self.assertEqual(result.hint, None if danger else hint)
            if danger or mood in ("quiet","undefined"):
                self.assertEqual(result.aside, "")

if __name__ == "__main__":
    unittest.main()
