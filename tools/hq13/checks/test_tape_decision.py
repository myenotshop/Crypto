"""Knowledge at the next listing decision, with external receipt replay."""
from copy import deepcopy
from itertools import permutations
from unittest import TestCase
from unittest.mock import patch

import listing_radar as radar
from memory import as_bytes
from test_funding_evidence import B, scenario
import tick_horizon as tick

H, D, K = 60000, 60100, 62000
STREAM = "synthetic/trade/v1/B#1"


def trade(seq, event, got):
    return dict(stream=STREAM, kind="trade", seq=seq, event_ms=event, received_ms=got, price=30)


def mark(seq, got):
    return dict(stream=STREAM, kind="mark", last_seq=seq, through_ms=H, received_ms=got)


def evidence(rows, cut=K, at=D):
    return tick.decision_evidence(H, cut, STREAM, rows, at)


class ReasonClock(TestCase):
    def test_undetermined_prefix(self):
        old = trade(0, H-2001, H)
        cases = [([], "no_boundary", K), ([mark(0, D+1)], "stale", D+1),
                 ([mark(1, D+2)], "gap", K),
                 ([trade(1, H-1, D+3), mark(1, D+2)], "price", D+3)]
        for tail, final, known in cases:
            fact = evidence([old, *tail])
            self.assertEqual((fact["final"], fact["known_ms"]), (final, known))
            self.assertEqual(fact["strictly_before"], "pending")
            self.assertEqual(fact["through_decision_ms"], "pending")

    def test_first_proof_is_stable_under_reordering(self):
        rows = [trade(3, H-2001, D-1), trade(3, H-2001, D+8),
                trade(4, H, D+2), mark(3, D-4), mark(3, D+6)]
        for order in permutations(rows):
            fact = evidence(list(order))
            self.assertEqual(fact["known_ms"], D-1)
            self.assertEqual(fact["strictly_before"], "stale")
        # A later-numbered trade alone leaves room for another trade.
        self.assertEqual(evidence([rows[0], trade(5, H, D-1)])["known_ms"], K)
        self.assertEqual(evidence([rows[0], rows[2]])["known_ms"], D+2)

    def test_first_trade_and_cutoff(self):
        for seq, known in ((0, D-1), (1, K)):
            fact = evidence([trade(seq, H, D-1)])
            self.assertEqual((fact["final"], fact["known_ms"]), ("gap", known))
        for cut, relation in ((D-1, "before"), (D, "same_ms"), (D+1, "after")):
            fact = evidence([mark(1, H)], cut)
            self.assertEqual((fact["known_ms"], fact["known_at_decision"]), (cut, relation))
        rows = [mark(1, H), trade(1, H-2000, K)]
        self.assertEqual(evidence(rows)["final"], "price")
        self.assertEqual(evidence(rows, K-1)["final"], "gap")
        self.assertEqual(evidence([dict(received_ms=K+1)])["final"], "no_boundary")
        with self.assertRaises(ValueError):
            evidence([trade(0, H, D), trade(0, H-1, D)])

    def test_report_rejects_changed_clock_without_changing_cash(self):
        compare = radar.compare
        observations = []

        def inspect(*args):
            report = compare(*args)
            sale = next(x for x in report["credit_checks"] if x["uid"] == B)
            clock = sale["tape_at_next_decision"]
            self.assertIsNone(sale["earliest_credit_ms"])
            self.assertEqual(clock["next_snapshot"], "r1:snap")
            self.assertEqual(clock["final"], "stale")
            observations.append((clock["known_ms"]-clock["decision_ms"],
                                 clock["known_at_decision"], clock["strictly_before"],
                                 clock["through_decision_ms"]))
            with patch.object(radar, "compare", compare):
                radar.verify_report(*args, as_bytes(report))
                for key, value in (("known_ms", 0), ("strictly_before", "price"),
                                   ("through_decision_ms", "gap"), ("known_at_decision", None)):
                    edited = deepcopy(report)
                    row = next(x for x in edited["credit_checks"] if x["uid"] == B)
                    row["tape_at_next_decision"][key] = value
                    with self.assertRaisesRegex(ValueError, "Saved listing report changed"):
                        radar.verify_report(*args, as_bytes(edited))
            return report

        with patch.object(radar, "compare", inspect):
            books = [scenario("stale", lag=lag) for lag in (399, 400, 401)]
        self.assertEqual(books[0], books[1])
        self.assertEqual(books[1], books[2])
        # Original and reopened journals must expose the same two cuts.
        self.assertEqual(observations, [x for x in (
            (-1, "before", "stale", "stale"), (0, "same_ms", "pending", "stale"),
            (1, "after", "pending", "pending")) for _ in range(2)])
