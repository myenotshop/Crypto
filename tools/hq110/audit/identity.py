from pathlib import Path
import ast, re
def normalize(file):
    x = ast.parse(Path(__file__).with_name(file).read_text())
    only = [n for n in x.body if (isinstance(n, ast.Assign) and n.targets[0].id in ('RENAMED','OTHER')) or (isinstance(n,ast.FunctionDef) and n.name=='plain')]
    scope={'re':re}
    exec(compile(ast.Module(body=only, type_ignores=[]),file,'exec'),scope)
    return scope['plain']
for name in ['r_screener_core_seen_seen.py','d_tools_eval01_seen.py']:
    f=normalize(name)
    print(name, [f(v) for v in ('MATIC','POL','FTM','S','EOS','A')])
    assert f('MATIC')==f('POL')
    assert (f('FTM')==f('S'))==name.startswith('d_')
