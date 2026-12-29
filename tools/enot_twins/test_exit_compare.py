import copy
import decimal
import json
import random
import unittest
from fractions import Fraction

from exit_compare import CompareInputError, compare


def ex(ident, qty, price, fee="0"):
    return {"id": ident, "qty": qty, "price": price, "fee": fee}


def run(side="long", qty="2", entry="100", entry_fee="1", full=(), partial=(), mark=None):
    return compare(side, qty, entry, entry_fee, list(full), list(partial), mark)


class Examples(unittest.TestCase):
    """Ожидания посчитаны вручную."""

    def test_long_closed_both(self):
        r = run(full=[ex("f", "2", "110", "2")],
                partial=[ex("a", "1", "110", "1"), ex("b", "1", "95", "0.5")])
        self.assertEqual(r, {
            "full": {"status": "final", "remaining_qty": "0", "realized_gross": "20",
                     "fees_paid": "3", "unrealized_gross": "0", "total_net": "17"},
            "partial": {"status": "final", "remaining_qty": "0", "realized_gross": "5",
                        "fees_paid": "2.5", "unrealized_gross": "0", "total_net": "2.5"},
            "difference": {"status": "final", "partial_minus_full": "-14.5"}})

    def test_short_estimate(self):
        r = run(side="short", full=[ex("f", "2", "90", "2")],
                partial=[ex("a", "0.5", "90", "1")], mark="80")
        self.assertEqual(r["full"]["total_net"], "17")
        self.assertEqual(r["partial"], {
            "status": "estimate", "remaining_qty": "1.5", "realized_gross": "5",
            "fees_paid": "2", "unrealized_gross": "30", "total_net": "33"})
        self.assertEqual(r["difference"], {"status": "estimate", "partial_minus_full": "16"})

    def test_open_loss_is_not_hidden_behind_realized_profit(self):
        fills = [ex("a", "1", "110", "1")]
        blind = run(full=[ex("f", "2", "110", "2")], partial=fills)
        self.assertEqual(blind["partial"], {
            "status": "unknown", "remaining_qty": "1", "realized_gross": "10",
            "fees_paid": "2", "unrealized_gross": None, "total_net": None})
        self.assertEqual(blind["full"]["total_net"], "17")
        self.assertEqual(blind["difference"], {"status": "unknown", "partial_minus_full": None})
        marked = run(full=[ex("f", "2", "110", "2")], partial=fills, mark="70")
        self.assertEqual(marked["partial"]["realized_gross"], "10")
        self.assertEqual(marked["partial"]["total_net"], "-22")

    def test_both_open(self):
        r = run()
        # Остатки равны, но итоги неизвестны, поэтому нуля в разности нет.
        self.assertEqual(r["difference"], {"status": "unknown", "partial_minus_full": None})
        self.assertEqual(r["full"]["fees_paid"], "1")
        r = run(mark="101")
        self.assertEqual(r["full"]["total_net"], "1")
        self.assertEqual(r["difference"], {"status": "estimate", "partial_minus_full": "0"})

    def test_full_open_partial_closed(self):
        r = run(partial=[ex("a", "2", "110")])
        self.assertEqual((r["full"]["status"], r["partial"]["status"],
                          r["difference"]["status"]), ("unknown", "final", "unknown"))
        self.assertEqual(run(partial=[ex("a", "2", "110")], mark="100")
                         ["difference"], {"status": "estimate", "partial_minus_full": "20"})

    def test_mark_does_not_touch_closed(self):
        kw = dict(full=[ex("f", "2", "110")], partial=[ex("a", "1", "1"), ex("b", "1", "9")])
        self.assertEqual(run(**kw), run(mark="999999", **kw))

    def test_same_id_in_alternatives_and_both_record_forms(self):
        a = run(full=[ex("x", "2", "110", "1")], partial=[ex("x", "2", "110", "1")])
        b = run(full=[("x", "2", "110", "1")], partial=[["x", "2", "110", "1"]])
        self.assertEqual(a, b)
        self.assertEqual(a["difference"], {"status": "final", "partial_minus_full": "0"})

    def test_half_exit_like_a1(self):
        # Вход 100, стоп 90 (1R = 10), половина на 110, остаток на 120,
        # расход 0,1% оборота передан готовыми суммами: 0.1 + 0.055 + 0.06.
        r = run(qty="1", entry_fee="0.1", full=[ex("f", "1", "120", "0.12")],
                partial=[ex("a", "0.5", "110", "0.055"), ex("b", "0.5", "120", "0.06")])
        self.assertEqual(r["partial"]["total_net"], "14.785")  # 1.4785R
        self.assertEqual(r["full"]["total_net"], "19.78")      # 1.978R
        self.assertEqual(r["difference"]["partial_minus_full"], "-4.995")


class Exactness(unittest.TestCase):
    def test_tiny_beside_huge(self):
        r = run(qty="1", entry="1", entry_fee="0." + "0" * 59 + "1",
                full=[ex("f", "1", "1" + "0" * 60)], partial=[ex("a", "1", "1")])
        self.assertEqual(r["full"]["total_net"], "9" * 59 + "8." + "9" * 60)
        self.assertEqual(r["partial"]["total_net"], "-0." + "0" * 59 + "1")

    def test_beyond_int_string_limit(self):
        n = 5000
        r = run(qty="1", entry="1", entry_fee="0", full=[ex("f", "1", "1" + "0" * n)])
        self.assertEqual(r["full"]["total_net"], "9" * n)

    def test_hostile_outer_context(self):
        kw = dict(qty="0.3", entry="0.1234567", full=[ex("f", "0.3", "7654321.1", "0.01")],
                  partial=[ex("a", "0.1", "3.3333333")], mark="2.2222222")
        want = run(**kw)
        old = decimal.getcontext().copy()
        try:
            hostile = decimal.Context(prec=1, Emax=0, Emin=0, rounding=decimal.ROUND_UP,
                                      capitals=0, clamp=1, traps=list(old.flags))
            decimal.setcontext(hostile)
            before = repr(decimal.getcontext())
            self.assertEqual(run(**kw), want)
            self.assertEqual(repr(decimal.getcontext()), before)
        finally:
            decimal.setcontext(old)

    def test_canonical_text(self):
        r = run(qty="1.000", entry="00100.0", entry_fee="0.00",
                full=[ex("f", "1", "100.00", "0.0")], partial=[ex("a", "1.0", "200")])
        self.assertEqual(r["full"]["total_net"], "0")
        self.assertEqual(r["partial"]["total_net"], "100")

    def test_random_against_cash_flow_oracle(self):
        rng = random.Random(20261229)

        def num(low, scale):
            s = rng.randint(0, scale)
            v = rng.randint(low, 10 ** rng.randint(1, 9))
            return f"{v // 10**s}.{v % 10**s:0{s}d}" if s else str(v)

        def oracle(sign, qty, entry, fee, fills, mark):
            # Другая формула: денежный поток плюс стоимость остатка.
            left, cash = Fraction(qty), -sign * Fraction(qty) * Fraction(entry) - Fraction(fee)
            for f in fills:
                left -= Fraction(f["qty"])
                cash += sign * Fraction(f["qty"]) * Fraction(f["price"]) - Fraction(f["fee"])
            if left and mark is None:
                return left, None
            return left, cash + (sign * left * Fraction(mark) if left else 0)

        statuses = {"final": 0, "estimate": 0, "unknown": 0}
        for _ in range(5000):
            side = rng.choice(("long", "short"))
            units = rng.randint(1, 10 ** 6)
            show = lambda u: f"{u // 1000}.{u % 1000:03d}"
            pieces, left = [], units
            for i in range(rng.randint(0, 5)):
                if not left:
                    break
                u = left if rng.random() < .3 else rng.randint(1, left)
                left -= u
                pieces.append(ex(f"p{i}", show(u), num(1, 7), num(0, 7)))
            full = [ex("f", show(units), num(1, 7), num(0, 7))] if rng.random() < .7 else []
            mark = num(1, 7) if rng.random() < .6 else None
            entry, fee = num(1, 7), num(0, 7)
            r = compare(side, show(units), entry, fee, full, pieces, mark)
            sign, totals = (1 if side == "long" else -1), []
            for name, fills in (("full", full), ("partial", pieces)):
                left_q, total = oracle(sign, show(units), entry, fee, fills, mark)
                got = r[name]
                self.assertEqual(Fraction(got["remaining_qty"]), left_q)
                self.assertEqual(got["total_net"] is None, total is None)
                self.assertEqual(Fraction(got["fees_paid"]),
                                 Fraction(fee) + sum(Fraction(f["fee"]) for f in fills))
                self.assertEqual(Fraction(got["realized_gross"]), sign * sum(
                    Fraction(f["qty"]) * (Fraction(f["price"]) - Fraction(entry)) for f in fills))
                if total is not None:
                    self.assertEqual(Fraction(got["total_net"]), total)
                totals.append(total)
            d = r["difference"]
            statuses[d["status"]] += 1
            if None in totals:
                self.assertEqual(d, {"status": "unknown", "partial_minus_full": None})
            else:
                self.assertEqual(Fraction(d["partial_minus_full"]), totals[1] - totals[0])
                closed = r["full"]["remaining_qty"] == r["partial"]["remaining_qty"] == "0"
                self.assertEqual(d["status"], "final" if closed else "estimate")
        self.assertTrue(all(n > 100 for n in statuses.values()), statuses)


class Purity(unittest.TestCase):
    def test_inputs_unchanged_and_output_is_json(self):
        full, part = [ex("f", "2", "110")], [ex("a", "1", "110"), ["b", "0.5", "1", "0"]]
        saved = copy.deepcopy((full, part))
        r = compare("long", "2", "100", "1", full, part, "99")
        self.assertEqual((full, part), saved)
        self.assertEqual(json.loads(json.dumps(r)), r)
        r["full"]["total_net"] = "x"
        self.assertNotEqual(compare("long", "2", "100", "1", full, part, "99"), r)


class Rejection(unittest.TestCase):
    def bad(self, code, path, **kw):
        with self.assertRaises(CompareInputError) as caught:
            run(**kw)
        self.assertEqual((caught.exception.code, caught.exception.path), (code, path))

    def test_every_number_field(self):
        garbage = [(None, "MISSING"), (1, "TYPE"), (1.0, "TYPE"), (True, "TYPE"),
                   (float("nan"), "TYPE"), (decimal.Decimal("1"), "TYPE"), (b"1", "TYPE")]
        garbage += [(s, "FORMAT") for s in (
            "", " ", "NaN", "sNaN", "Infinity", "-inf", "1e3", "1E-3", "-1", "-0", "+1",
            " 1", "1 ", "1\n", "1_000", "1,5", ".5", "1.", "1.2.3", "0x1", "١", "１")]
        for value, code in garbage:
            for field in ("qty", "entry", "entry_fee", "mark"):
                if field == "mark" and value is None:
                    continue
                with self.subTest(field=field, value=value):
                    self.bad(code, field, **{field: value})
            for field in ("qty", "price", "fee"):
                for branch in ("full", "partial"):
                    record = ex("x", "2", "110")
                    record[field] = value
                    with self.subTest(branch=branch, field=field, value=value):
                        self.bad(code, f"{branch}[0].{field}", **{branch: [record]})

    def test_zero(self):
        for field in ("qty", "entry", "mark"):
            self.bad("RANGE", field, **{field: "0.00"})
        self.bad("RANGE", "partial[0].qty", partial=[ex("a", "0", "1")])
        self.bad("RANGE", "partial[0].price", partial=[ex("a", "1", "0")])
        run(entry_fee="0", partial=[ex("a", "1", "1", "0")])  # нулевая комиссия допустима

    def test_volume(self):
        self.bad("OVERSELL", "partial[1].qty", partial=[ex("a", "1", "1"), ex("b", "1.0000000001", "1")])
        self.bad("OVERSELL", "partial[1].qty", partial=[ex("a", "2", "1"), ex("b", "0.1", "1")])
        self.bad("OVERSELL", "full[0].qty", full=[ex("f", "3", "1")])
        self.bad("FULL_QTY", "full[0].qty", full=[ex("f", "1.9999999999", "1")])
        self.bad("FULL_COUNT", "full", full=[ex("f", "1", "1"), ex("g", "1", "1")])

    def test_ids(self):
        self.bad("ID_DUPLICATE", "partial[1].id", partial=[ex("a", "1", "1"), ex("a", "1", "1")])
        for ident, code in (("", "ID_EMPTY"), (" ", "ID_EMPTY"), (None, "MISSING"),
                            (1, "TYPE"), (True, "TYPE")):
            self.bad(code, "partial[0].id", partial=[ex(ident, "1", "1")])

    def test_record_shape(self):
        for field in ("id", "qty", "price", "fee"):
            record = ex("a", "1", "1")
            del record[field]
            self.bad("MISSING", "partial[0]", partial=[record])
        self.bad("FIELDS", "partial[0]", partial=[dict(ex("a", "1", "1"), slippage="1")])
        self.bad("MISSING", "partial[0]", partial=[("a", "1", "1")])
        self.bad("FIELDS", "partial[0]", partial=[("a", "1", "1", "0", "0")])
        for raw in (None, "abcd", 5):
            self.bad("TYPE", "partial[0]", partial=[raw])

    def test_containers_and_side(self):
        for raw in (None, "", {}, iter(())):
            for name in ("full", "partial"):
                args = {"full": [], "partial": [], name: raw}
                with self.assertRaises(CompareInputError) as caught:
                    compare("long", "1", "1", "0", args["full"], args["partial"])
                self.assertEqual((caught.exception.code, caught.exception.path), ("TYPE", name))
        for side in ("LONG", "buy", "", None, 1, True, ["long"]):
            self.bad("SIDE", "side", side=side)

    def test_bad_branch_rejects_whole_comparison(self):
        self.bad("OVERSELL", "partial[0].qty", full=[ex("f", "2", "110")], partial=[ex("a", "9", "1")])


if __name__ == "__main__":
    unittest.main()
