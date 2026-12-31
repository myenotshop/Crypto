"""Synthetic notes only. No answers or keys needed."""
from unittest import TestCase, main
from tempfile import TemporaryDirectory
from random import Random
import check_listening_103ya20 as c


class Listening(TestCase):
    def rows(self, body, digest=None):
        with TemporaryDirectory() as tmp:
            p=c.Path(tmp)/'example'
            raw=(c.NOTES+'\n'+body).encode()
            p.write_bytes(raw)
            return c.first_rows(p,digest or c.sha256(raw).hexdigest())

    def test_fingerprint(self):
        line='1\t0\t5\tслово\tвероятно'
        digest=c.sha256((c.NOTES+'\n'+line).encode()).hexdigest()
        self.assertEqual(len(self.rows(line,digest)),1)
        with self.assertRaises(ValueError):
            self.rows(line+'\n',digest)

    def test_invalid(self):
        for s in ['', '2\t0\t2\t', '0\t0\t2\t','1\t0\t0\t','1\t-1\t1\t',
                  '1\t0\t109763244\t', '1\t0\t1.2\t','1\t0\t1\t\t']:
            with self.assertRaises(ValueError):
                self.rows(s+'слово\tвероятно')
        for s in ['...\tвероятно','слово\tда','\tотчётливо']:
            with self.assertRaises(ValueError):
                self.rows('1\t0\t1\t'+s)

    def test_second_cannot_fill(self):
        rows=self.rows(f'1\t0\t{c.END-1}\tслово\tвероятно\n2\t0\t{c.END}\tслово\tотчётливо')
        self.assertEqual(c.review(rows)['rest'],[(c.END-1,c.END)])

    def test_overlap(self):
        rows=self.rows(('1\t0\t100\tшум\tнет речи\n'*2)+'1\t50\t200\t\tнеразборчиво')
        r=c.review(rows)
        self.assertEqual((r['duplicate_intervals'],r['repeat'],r['silent_with_text'],
                          r['unique'],r['unclear']),(1,150,2,200,1))

    def test_middle(self):
        ends=[0]+[(a+b)//2 for a,b in c.timeline()[0]]+[c.END]
        r=c.review([(a,b,'нет речи',False) for a,b in zip(ends,ends[1:])])
        self.assertEqual(r['missing'],0)
        self.assertEqual(len(r['covered_cues_without_speech']),2324)
        self.assertEqual(len(r['cut_without_bridge']),2324)

    def test_single_sample(self):
        self.assertEqual(c.minus([(0,c.END)],[(0,15),(16,c.END)]),[(15,16)])

    def test_difference(self):
        rand=Random(41)
        def fixture():
            return [tuple(sorted(rand.sample(range(50),2))) for _ in range(rand.randrange(11))]
        def points(seq):
            return {i for a,b in seq for i in range(a,b)}
        for _ in range(500):
            a,b=fixture(),fixture()
            remainder=c.minus(a,b)
            self.assertEqual(points(a)-points(b),points(remainder))
            self.assertEqual(c.length(remainder),len(points(remainder)))

    def test_reference(self):
        extra,_=c.base()
        self.assertEqual(c.render(extra),(c.HERE/'extra-103ya20.tsv').read_text(encoding='utf8'))
        rest=c.parse((c.HERE/'remaining-103ya20.tsv').read_text(encoding='utf8'))
        self.assertEqual((len(rest),c.length(c.union(rest))),(69,74263963))


if __name__=='__main__':
    main()
