"""Reopen synthetic episodes without querying a policy or an outcome."""
import unittest
from unittest.mock import patch

import plan_history as plans
import gap_history as gaps
import test_packet_scope as fixtures

case, app = gaps.case, gaps.app
A, B = case.A, case.B


class History(unittest.TestCase):
    def sample(self, **kwargs):
        attempt = fixtures.Scope()
        self.addCleanup(attempt.doCleanups)
        return attempt.episode(**kwargs)

    def reopen(self, sample, full=False, expected=0):
        root, name = sample.root, sample.name
        stamp = app.inventory(root)
        with patch.object(case, "_policy") as policy, patch.object(case, "_world") as world, \
                patch.object(case.trial, "run") as run:
            code, text = plans.inspect(name, root) if full else gaps.inspect(root, name)
            for mock in (policy, world, run):
                mock.assert_not_called()
        self.assertEqual(code, expected, text)
        self.assertEqual(stamp, app.inventory(root))
        return text

    def test_full_plan(self):
        for price, turnover, leader in ((75, 287, B), (10, 222, A)):
            text = self.reopen(self.sample(first_price=price), full=True)
            self.assertIn("в пакете роли нет оборота M1", text)
            self.assertIn(f"{A} = 230, {B} = {turnover}", text)
            self.assertIn("Лидер по журналу · " + leader, text)

    def test_one_eligible(self):
        for price, decision in ((75, "явный отказ"), (10, "план входа")):
            text = self.reopen(self.sample(field="oi", value=1249876, first_price=price))
            self.assertIn("в пакете роли нет оборота M1", text)
            self.assertIn(A + " · роль A · " + decision, text)
            self.assertIn("совпадает с правилом M1", text)
            self.assertNotIn(B + " · роль", text)
            self.assertNotIn("1249876", text)

    def test_hidden_price_never_printed(self):
        outputs = []
        for v in (234567, 765432):
            sample = self.sample(field="price", value=v)
            text = self.reopen(sample)
            self.assertIn("в пакете роли нет оборота M1", text)
            outputs.append(text.splitlines()[2:-1])
            self.assertNotIn(str(v), str(outputs[-1]))
        self.assertEqual(*outputs)

    def test_disagreement_is_not_a_leader_explanation(self):
        policy = case._policy

        def swapped(role, candidates, values):
            return policy("B" if role == "A" else role, candidates, values)

        with patch.object(case, "_policy", swapped):
            sample = self.sample(field="oi", value=701, first_price=10)
        text = self.reopen(sample)
        self.assertIn(A + " · роль A · явный отказ", text)
        self.assertIn("расходится с правилом M1", text)
        self.assertNotIn("совпадает с правилом M1", text)

    def test_changed_proof_rejected(self):
        sample = self.sample(field="oi", value=701)
        select = app._select_minute

        def bad(messages):
            return dict(select(messages), proof=b"changed")

        with patch.object(app, "_select_minute", bad):
            text = self.reopen(sample, expected=2)
        self.assertNotIn(A, text)
        self.assertNotIn("pass", text)
