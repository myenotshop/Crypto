"""Open synthetic illustration. No input directory, persistent writes or orders."""
import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import case_screen as case
import case_statement as statement


def show(result):
    row = result["decisions"]
    lines = ["Енот · открытая имитация M1 · условные единицы"]
    if result["scope"] == "archived_only":
        lines += ["Только сохранённая выписка. Полное повторение недоступно.",
                  "Не хватает файлов — " + ", ".join(result["missing"])]
    else:
        lines.append("Повторное чтение совпало с выпиской.")
    local = row["answers"].get("local", {})
    for symbol in row["expected"]:
        if row["routing"] is None:
            text = "отбор не подтверждён"
        elif row["routing"][symbol] == "rejected":
            text = "отсеян до решения"
        elif symbol not in local:
            text = "нет подтверждённого ответа Енота"
        else:
            answer = local[symbol]
            label = {"idea":"план входа", "pass":"отказ по правилу"}[answer["status"]]
            text = label + " · " + answer["reason"]
        lines.append(symbol+" — "+text)
    account = result["historical_accounts"]["local"]
    lines.append("Подтверждённая часть учебной истории Енота")
    for _, symbol in account["denied"]:
        lines.append(symbol+" — вход запрещён")
    for row in account["ledger"]:
        action = dict(enter="вход", skip="пропуск из-за остатка", exit="выход")[row["action"]]
        lines.append(f'{row["key"][1]} — {action} · свободно {row["before"]} → {row["after"]} · комиссия {row["fee"]}')
    labels = dict(closed="позиция закрыта", withheld="выход запрещён",
                  missing_exit="цена выхода неизвестна", entry_only="допуск выхода не подтверждён",
                  denied="вход запрещён", capital="средств не хватило", **{"pass":"отказ по правилу"})
    lines.append(labels[account["state"]].capitalize())
    net = account["net"]
    outcome = f"{net:+d}" if net is not None else "неизвестен"
    lines.append(f'Подтверждено комиссий {account["fees_confirmed"]} · итог {outcome}')
    dd = account["drawdown"]
    if dd is None:
        lines.append("Просадка неизвестна")
    elif dd["exact"] is None:
        lines.append(f'Просадка не меньше {dd["lower"]} · точная величина неизвестна')
    else:
        lines.append(f'Просадка {dd["exact"]}')
    return "\n".join(lines)


def demo(mode, loss):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)/"fixture"
        permission = mode if mode in {"held","unconfirmed","late-entry"} else "normal"
        pin = case.prepare(root, permission)
        token = statement.register(root, pin)
        disclosure = case.reveal(root, pin, mode if permission=="normal" else "demo")
        args = root, pin, token, disclosure
        saved = statement.record(*args)
        if loss != "none":
            file = {"role":"trial/local.json", "minute":"minute", "outcome":"trial/outcome.json"}[loss]
            (root/file).unlink()
        return show(statement.read(*args, saved))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["demo","reverse","gap","mid-gap","held","late-entry","unconfirmed"])
    parser.add_argument("--loss", choices=["none","role","minute","outcome"], default="none")
    args = parser.parse_args()
    print(demo(args.mode, args.loss))
