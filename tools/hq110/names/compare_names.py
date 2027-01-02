"""python3 -B compare_names.py ПУТЬ_R/seen.py ПУТЬ_D/seen.py

Только две доверенные версии исходников. Реестры не читаются. Проверка различий словарей
ничего не утверждает о фактическом времени переименований или свойствах инструментов.
"""
from importlib.util import module_from_spec, spec_from_file_location
import sys

from enot_identity import Resolver, Window, annotate


def code(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(risk_path, data_path):
    versions = (("R", code("risk_seen", risk_path)), ("D", code("data_seen", data_path)))
    resolver = Resolver("no-accepted-entries", [])
    start, end, cutoff = "2001-01-01", "2001-01-02", "2001-01-03"
    checks = [
        ("MATIC", "POL", (True, True)),
        ("FTM", "S", (False, True)),
        ("EOS", "A", (False, True)),
        ("LUNA", "LUNA2", (False, True)),
        ("1000000BOB", "BOB", (True, False)),
    ]
    for first, second, expected in checks:
        result = resolver.compare(Window(first, start, end), Window(second, start, end),
                                  asof=cutoff, versions=versions)
        if tuple(hit for _, hit in result.legacy) != expected:
            raise AssertionError((first, second, result.legacy))
        if result.relation != "open" or result.clean or not result.review:
            raise AssertionError("Нельзя подтверждать по одним именам")
        for index, (_, version) in enumerate(versions):
            # Самодельная строка в оперативной памяти. Без вызовов load() и без доступа к файлам реестра.
            row = {"id": "mock", "coins": frozenset([version.plain(first)]), "level": "качество",
                   "a": version.when(start), "b": version.when(end)}
            answer = version.ask([row], second, start, end, asof=cutoff, now=cutoff)
            enriched = annotate(answer, result)
            if bool(answer["seen"]) != expected[index] or enriched["clean"] or not enriched["identity_review"]:
                raise AssertionError((version.__name__, first, second, answer["verdict"]))
            if any(enriched[k] != value for k, value in answer.items()):
                raise AssertionError("Изменён старый ответ")
        print(f"{first}/{second}: R={expected[0]} D={expected[1]} NAMES={result.relation}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    run(*sys.argv[1:])
