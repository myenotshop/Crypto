"""SCR-005: план, загрузка и расчёт. До утверждения параметров работает только plan.

python run.py plan               показать файлы предложенного периода, без сети
python run.py download ПАПКА     список пар и архивы со сверкой CHECKSUM
python run.py calc ПАПКА         расчёт, вторая сверка и result.json в этой папке
"""
import datetime as dt
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

import check2
import diagnostics
import report
import loader
import path6h


def plain(x):
    if isinstance(x, Fraction):
        return float(x)
    raise TypeError(type(x))


def main(argv):
    if argv == ['plan']:
        p = json.loads(loader.CONFIG.read_text(encoding='utf-8'))['proposed']
        for kind, label, first, last in loader.plan(*(dt.date.fromisoformat(p[k]) for k in ('start', 'end'))):
            print(kind, label, first, last)
        return 0
    if len(argv) != 2 or argv[0] not in ('download', 'calc'):
        print(__doc__)
        return 2
    ld = loader.Loader(argv[1])                       # Refused, если параметры не утверждены
    if argv[0] == 'calc':
        for file in ('selection.json','symbols.json','manifest.json'):
            if not (ld.folder / file).is_file():
                raise loader.Refused('нет файла для автономного расчёта: ' + file)
    symbols = ld.universe()
    if argv[0] == 'download':
        sums = {}
        for s in symbols:
            sums.update(ld.download(s))
        loader.save_json(ld.folder/'manifest.json',sums)
        print(len(symbols), 'пар;', sum(v is None for v in sums.values()), 'файлов нет в архиве')
        return 0
    manifest = json.loads((ld.folder / 'manifest.json').read_text(encoding='utf-8'))
    if set(manifest) != {f'{s}-1m-{label}.zip' for s in symbols for _,label,_,_ in ld.files}:
        raise ValueError('manifest.json не совпал со списком пар и датами')
    for s in symbols:
        for _, label, _, _ in ld.files:
            name = f'{s}-1m-{label}.zip'
            path = ld.folder / name
            have = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
            if manifest[name] != have:
                raise ValueError(f'файл не совпал с manifest.json: {name}')
    p = ld.params
    start, end = loader.day_ms(ld.start), loader.day_ms(ld.end + loader.ONE)
    stop, fee = Fraction(p['stop_pct']), Fraction(p['fee_pct_per_side'])
    result = path6h.run(symbols, ld.bars, start, end, stop, fee, p['min_effect_pp'])
    second = check2.recompute(symbols, lambda s: {t: tuple(r) for t, *r in ld.raw(s)},
                              start, end, stop, fee, with_moves=True)
    bad = check2.compare(result, second)
    result.update(params=p, symbols=len(symbols), mismatches=len(bad),
                  selection_sha256=hashlib.sha256((ld.folder/'selection.json').read_bytes()).hexdigest(),
                  manifest_sha256=hashlib.sha256((ld.folder/'manifest.json').read_bytes()).hexdigest(),
                  missing_archives=[k for k,v in manifest.items() if v is None])
    if bad:
        loader.save_json(ld.folder/'mismatch.json',dict(count=len(bad),example=str(bad[0])[:1000]))
        print('РАСХОЖДЕНИЕ двух расчётов, результату не верить:', *bad[:5], sep='\n')
        return 1
    result["diagnostics"] = diagnostics.diagnostics(result)
    temp = ld.folder/'result.json.part'
    with temp.open('w', encoding='utf-8') as f:
        json.dump(result, f, default=plain, ensure_ascii=False, allow_nan=False)
    temp.replace(ld.folder/'result.json')
    html = ld.folder / "result.html.part"
    html.write_text(report.render(result),encoding="utf-8")
    html.replace(ld.folder / "result.html")
    print(json.dumps(result['groups'], default=plain, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
