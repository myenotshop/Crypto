"""HM-L06. Испытание достаточности контрольных случаев. Не рыночный детектор.

Учебные признаки задаёт проверяющий. Специально изменяем их трактовку
в копии. Если ошибка не видна, набор не проверяет нужное различие.
"""
from dataclasses import dataclass, replace
import unittest

EQUAL = "равные свинги"
SHELF = "кандидат на полку"
PIERCED = "проход за первым минимумом"
NONE = "нет фигуры"
WAIT = "нужны данные"


@dataclass(frozen=True)
class Mark:
    low_1: int
    low_2: int
    two_swings: bool
    cluster: bool
    known: int
    frame: str = "M5"


# Только для контрпримера. Не численный порог Хомяка.
TICKS = 2
# Источник смоделирован. Признаки двух свингов и группы заданы, не извлечены из свечей.
CASES = (
    ("eq", Mark(100, 101, True, False, 6), EQUAL),
    ("shelf", Mark(100, 102, False, True, 6), SHELF),
    ("pierced", Mark(100, 99, True, True, 6), PIERCED),
    ("none", Mark(100, 105, False, False, 6), NONE),
)


def decide(mark, t, *, ticks, shelf_enabled=True, leak=False):
    # Кусок будущего намеренно открыт только испорченной реализации.
    if mark is None or ticks is None or ticks < 0 or not mark.frame:
        return WAIT
    if mark.known > t + int(leak):
        return WAIT
    if mark.low_2 < mark.low_1:
        return PIERCED
    if mark.two_swings and mark.low_2 - mark.low_1 <= ticks:
        return EQUAL
    if shelf_enabled and mark.cluster:
        return SHELF
    return NONE


def errors(cases, **options):
    return [key for key, mark, expected in cases
            if decide(mark, 6, ticks=TICKS, **options) != expected]


def replay_three(**options):
    mark = CASES[1][1]
    future = replace(mark, low_2=99)
    return [decide(m, 5, ticks=TICKS, **options) for m in (None, mark, future)]


class TestL06(unittest.TestCase):
    def test_four_controls(self):
        self.assertEqual(errors(CASES), [])

    def test_pretty_only_would_hide_loss(self):
        self.assertEqual(errors(CASES[:1], shelf_enabled=False), [])

    def test_rule_removed_detected_on_shelf_only(self):
        self.assertEqual(errors(CASES, shelf_enabled=False), ["shelf"])

    def test_unknown_tolerance_not_silent_default(self):
        self.assertEqual(decide(CASES[0][1], 6, ticks=None), WAIT)
        self.assertEqual(decide(CASES[0][1], 6, ticks=0), NONE)

    def test_future_is_invisible_to_correct_version(self):
        self.assertEqual(replay_three(), [WAIT, WAIT, WAIT])
        self.assertEqual(decide(CASES[1][1], 6, ticks=TICKS), SHELF)

    def test_one_step_leak_is_detected(self):
        self.assertEqual(replay_three(leak=True), [WAIT, SHELF, PIERCED])

    def test_missing_inputs(self):
        self.assertEqual(decide(None, 6, ticks=TICKS), WAIT)
        self.assertEqual(decide(replace(CASES[1][1], frame=""), 6, ticks=TICKS), WAIT)


if __name__ == "__main__":
    unittest.main()

