"""Check exactly what is shown for the open exercise."""
from unittest import TestCase
import statement_demo


class Display(TestCase):
    def test_no_invented_intent_and_no_zero_from_missing_outcome(self):
        for mode, loss, wanted, excluded in [
            ("demo", "none", ["Повторное чтение совпало","комиссий 2 · итог +6","Просадка 9"], ["Только сохранённая"]),
            ("reverse", "outcome", ["Только сохранённая","итог -9","Просадка 12"],["Повторное чтение совпало"]),
            ("gap", "role", ["цена выхода неизвестна".capitalize(),"итог неизвестен",
                             "нет подтверждённого ответа Енота","комиссий 1"], ["Обе заявки","отказ по правилу"]),
            ("mid-gap","minute",["отбор не подтверждён","итог +6","не меньше 7"],["Обе заявки","отсеян"]),
            ("late-entry","none",["вход запрещён","итог -7"],["пропуск из-за остатка"]),
            ("held","none",["Выход запрещён","итог неизвестен"],["итог +0"]),
            ("unconfirmed","none",["Допуск выхода не подтверждён","Просадка неизвестна"],["позиция закрыта","итог +0"])]:
            with self.subTest(mode=mode, loss=loss):
                text = statement_demo.demo(mode,loss)
                self.assertIn("имитация",text)
                for term in wanted:
                    self.assertIn(term, text)
                for term in excluded:
                    self.assertNotIn(term, text)
