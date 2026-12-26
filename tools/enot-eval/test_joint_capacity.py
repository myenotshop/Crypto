"""Schedule admission uses the full product before matching execution orders."""
from unittest import TestCase
from unittest.mock import Mock, patch

import audit_schedule as audit
import paired_order
import test_paired_order as fx
from test_audit_schedule import assignments, setup_plan


class Joint(TestCase):
    def group(self, lengths, first=None):
        n = max(lengths)
        offsets = [60000*i for i in range(n)]
        plan = setup_plan([("S",)]*n, offsets)
        pin = audit.pin(plan)
        roles = {r:{(i,"S"):"now" for i in range(m)}
                 for r,m in zip(("local","A","B"), lengths, strict=True)}
        if first:
            roles["B"][0,"S"] = first
        refs, data = fx.Paired.decisions(self, [[("S",30,35)]]*n, roles, offsets=offsets)
        return (plan,pin,refs), data

    def clean_refusal(self, args, reason):
        self.assertEqual(audit.joint_capacity(*args)["status"],reason)
        with self.assertRaisesRegex(ValueError,reason):
            audit.freeze(*args,assignments(args[0]))
        for f,_ in args[2]:
            for name in ("cohort.json","efficiency.json","outcome.started","outcome.json"):
                self.assertFalse((f/name).exists())

    def test_exact_boundary_counts_the_empty_path(self):
        for lengths in ((6,6,7),(9,9,0)):
            args, _ = self.group(lengths)
            r = audit.joint_capacity(*args)
            self.assertEqual((r["product_of_capped_bounds"],r["status"]),(65536,"admitted"))
            self.assertEqual(r["accounts"]["B"]["path_bound_capped"],64 if lengths[2] else 1)
            audit.freeze(*args, assignments(args[0]))

    def test_large_product_and_individual_limit_are_distinct(self):
        args, _ = self.group((6,7,7))
        self.clean_refusal(args,"triple_limit_possible")
        args, _ = self.group((10,0,0))
        self.clean_refusal(args,"account_limit_possible")

    def test_gap_precedes_overflow(self):
        for choice in ("unknown","legacy"):
            args, _ = self.group((6,7,7),choice)
            self.clean_refusal(args,"incomplete_decisions")

    def test_recheck_before_loader_even_after_one_receipt(self):
        args, data = self.group((2,2,2))
        receipt = audit.freeze(*args,assignments(args[0]))
        load = Mock(return_value=data[0])
        first = audit.release_next(*args,receipt,[],load)
        with patch.object(paired_order,"MAX_TRIPLES",7):
            with self.assertRaisesRegex(ValueError,"triple_limit_possible"):
                audit.release_next(*args,receipt,[first],load)
        load.assert_called_once_with()
        self.assertFalse((args[2][1][0]/"outcome.started").exists())
        second = audit.release_next(*args,receipt,[first],lambda:data[1])
        result = audit.compare(*args,receipt,[first,second])
        self.assertEqual((len(result["shared"]),len(result["separate"])),(2,8))
