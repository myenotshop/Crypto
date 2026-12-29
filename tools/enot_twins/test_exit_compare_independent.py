import decimal
import unittest
from fractions import Fraction

from exit_compare import CompareInputError, compare


class IndependentExitChecks(unittest.TestCase):
    def test_pre_registered_cash_flow(self):
        full = [('x', '10', '98', '0.98')]
        first = [('x', '3', '110', '0.33')]
        tail = [('y', '7', '98', '0.686')]
        expected = [
            ('long', 1, '-21.98', '13.984', '35.964', '-13.33', '8.65'),
            ('short', -1, '18.02', '-18.016', '-36.036', '10.67', '-7.35'),
        ]

        def cash_at_cutoff(sign, fills, mark):
            cash = -sign * 1000 - 1
            left = 10
            for _, qty, price, fee in fills:
                left -= int(qty)
                cash += sign * int(qty) * int(price) - Fraction(fee)
            return cash + sign * left * mark

        for side, sign, baseline, closed, closed_delta, marked, marked_delta in expected:
            for fills, mark, status, net, delta in (
                (first + tail, None, 'final', closed, closed_delta),
                (first, '94', 'estimate', marked, marked_delta),
            ):
                with self.subTest(side=side, status=status):
                    result = compare(side, '10', '100', '1', full, fills, mark)
                    expected_cash = cash_at_cutoff(sign, fills, int(mark or 0))
                    self.assertEqual(expected_cash, Fraction(net))
                    self.assertEqual(result['full']['total_net'], baseline)
                    self.assertEqual(result['partial']['total_net'], net)
                    self.assertEqual(result['difference'], {
                        'status': status, 'partial_minus_full': delta})
            result = compare(side, '10', '100', '1', full, first)
            self.assertEqual(result['partial'], {
                'status': 'unknown', 'remaining_qty': '7',
                'fees_paid': '1.33', 'realized_gross': str(sign * 30),
                'unrealized_gross': None, 'total_net': None})
            self.assertEqual(result['difference'], {
                'status': 'unknown', 'partial_minus_full': None})

    def test_identical_economics_when_splitting_same_price(self):
        for side in ('long', 'short'):
            result = compare(
                side, '1', '100', '0.03',
                [('single', '1', '102', '0.07')],
                [('a', '0.00001', '102', '0.01'),
                 ('b', '0.99999', '102', '0.06')],
            )
            self.assertEqual(result['full'], result['partial'])
            self.assertEqual(result['difference'], {
                'status': 'final', 'partial_minus_full': '0'})

    def test_same_booked_gain_different_mark_reverses_comparison(self):
        full = [('f', '5', '100', '0')]
        partial = [('p', '2', '103', '0')]
        for mark, delta in [('97', '-3'), ('98', '0'), ('99', '3')]:
            result = compare('long', '5', '100', '0', full, partial, mark)
            self.assertEqual(result['partial']['realized_gross'], '6')
            self.assertEqual(result['difference'], {
                'status': 'estimate', 'partial_minus_full': delta})
        self.assertIsNone(compare('long', '5', '100', '0', full, partial)
                          ['difference']['partial_minus_full'])

    def test_overfill_by_one_unit_at_the_80th_decimal_place(self):
        tiny = '0.' + '0' * 79 + '1'
        with decimal.localcontext() as outer:
            outer.prec = 1
            with self.assertRaises(CompareInputError) as error:
                compare('short', '1', '7', '0', [],
                        [('a', '1', '6', '0'), ('b', tiny, '6', '0')])
            self.assertEqual((error.exception.code, error.exception.path),
                             ('OVERSELL', 'partial[1].qty'))
            result = compare('short', '1', '7', '0', [],
                             [('a', '0.' + '9' * 80, '6', '0'),
                              ('b', tiny, '6', '0')])
            self.assertEqual(result['partial']['remaining_qty'], '0')
            self.assertEqual(result['partial']['total_net'], '1')

    def test_open_full_loses_mark_while_closed_partial_stays_known(self):
        partial = [('p', '3.25', '11', '0.5')]
        unseen = compare('short', '3.25', '12', '0.25', [], partial)
        seen = compare('short', '3.25', '12', '0.25', [], partial, '14')
        self.assertEqual(unseen['partial'], seen['partial'])
        self.assertEqual(unseen['partial']['total_net'], '2.5')
        self.assertIsNone(unseen['full']['total_net'])
        self.assertEqual(seen['full']['total_net'], '-6.75')
        self.assertEqual(seen['difference'], {
            'status': 'estimate', 'partial_minus_full': '9.25'})

    def test_zero_fee_cannot_stand_in_for_missing_fee(self):
        fill = ['p', '1', '2', '0']
        self.assertEqual(compare('long', '1', '1', '0', [], [fill])
                         ['partial']['fees_paid'], '0')
        fill[-1] = None
        with self.assertRaises(CompareInputError) as error:
            compare('long', '1', '1', '0', [], [fill])
        self.assertEqual((error.exception.code, error.exception.path),
                         ('MISSING', 'partial[0].fee'))
