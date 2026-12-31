"""Local build-time patch for the 0.5.15 sources. The two pinned readers stay intact."""
from pathlib import Path
import re


_READBACK = '''        from concurrent.futures import ThreadPoolExecutor
        from video_memory_v2 import piece_path
        # read_lesson determines which path is needed and validates each response.
        # It has already checked the canonical manifest before asking for a piece.
        kb, _ = paths(key)
        pending = {}
        index = 0
        checks = None
        with ThreadPoolExecutor(max_workers=4) as pool:
            def ordered(path):
                nonlocal index, checks
                if path in files:
                    return files[path]
                if index == 0:
                    # A failed probe leaves no other piece requests in flight.
                    index = 1
                    return fetch(path)
                if checks is None:
                    checks = json.loads(files[kb])['chunks']
                if not pending:
                    # Do not schedule another batch until the reader has accepted
                    # every member of this one, including canonical JSON checks.
                    names = [piece_path(key, digest) for digest in checks[index:index+4]]
                    if not names or names[0] != path:
                        raise ValueError('Нарушен порядок частей.')
                    if len(names) == 1:
                        index += 1
                        return fetch(path)
                    for name in names:
                        pending[name] = pool.submit(fetch, name)
                index += 1
                return pending.pop(path).result()
            try:
                return head, read_lesson(key, ordered)
            finally:
                for job in pending.values():
                    job.cancel()'''


def patch(name: str, code: str) -> str:
    """Apply once to LF text. An unexpected target layout aborts the build."""
    name = Path(name).name
    if name == 'delivery.py':
        anchor = '        return head, read_lesson(key, lambda path:files[path] if path in files else fetch(path))'
        if code.count(anchor) != 1:
            raise ValueError('delivery.py: unexpected read_lesson callback')
        return code.replace(anchor, _READBACK)
    if name not in ('quick.py', 'engine.py'):
        return code
    if name == 'quick.py':
        start, end, var, expected = 'def dashboard(', 'def confirmed(', 'result', 35
        footer = "    write(file,(result+'</main></html>').encode())"
        finish = "    result.append('</main></html>')\n    write(file,''.join(result).encode())"
    else:
        start, end, var, expected = 'def lesson(', 'def get_ready(', 'page', 6
        footer = "    write(out/'index.html',page.encode())"
        finish = "    write(out/'index.html',''.join(page).encode())"
    if code.count(start) != 1 or code.count(end) != 1:
        raise ValueError(name + ': unexpected function layout')
    a = code.index(start)
    b = code.index(end, a)
    body = code[a:b]
    if body.count(footer) != 1 or body.count(var + '+=') != expected:
        raise ValueError(name + ': unexpected report layout')
    body, count = re.subn(r'(?m)^    ' + var + r'=(doc\(.*)$', r'    '+var+r'=[\1]', body)
    if count != 1:
        raise ValueError(name + ': missing report header')
    # The final inline JavaScript spans several lines. Preserve it literally.
    body, edits = re.subn(var + r"\+=('''[\s\S]*?</script></html>'''|[^\n]+)",
                          var + r'.append(\1)', body)
    if edits != expected or var + '+=' in body:
        raise ValueError(name + ': incomplete report conversion')
    return code[:a] + body.replace(footer, finish) + code[b:]
