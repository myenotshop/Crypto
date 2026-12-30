"""Build local readers from the exact 0.5.15 LF sources. No I/O at import."""
import hashlib

PINS = {
    'video_memory.py':'8baffb66010d113c9b2fb222c2d454fa627e26cfc8f22cfe675e9d194088a1bf',
    'video_memory_v2.py':'9a16584f1919be2324882996bcc74c99d43d2bfe064297f28d64aadf05dc0d93',
}

_CACHE = '''
# Store only canonical bytes of completely accepted packages. No parsed trees.
from collections import OrderedDict as _OrderedDict, deque as _deque
from threading import Lock as _Lock

_MAX_PAGES = __LIMIT__
_pages = _OrderedDict()
_page_lock = _Lock()


def _snapshot(raw, limit):
    require(type(raw) in (bytes, bytearray) and 0 < len(raw) < limit)
    raw = bytes(raw)
    require(0 < len(raw) < limit)
    return raw


def _verified_json(raw, key, scope, pending, expected=None):
    digest = hashlib.sha256(raw).hexdigest()
    if expected is not None:
        require(digest == expected)
    tag = (SCHEMA, key, scope, digest)
    with _page_lock:
        hit = _pages.get(tag) == raw
    # Decode anew even on a hit. Callers own their entire mutable result.
    obj = json.loads(raw)
    if not hit:
        require(encoded(obj) == raw)
    pending.append((tag, raw))
    return obj


def _commit_pages(pending):
    with _page_lock:
        for tag, raw in pending:
            _pages[tag] = raw
            _pages.move_to_end(tag)
            while len(_pages) > _MAX_PAGES:
                _pages.popitem(last=False)
'''

# The removed branch contains a mandatory literal @, even under IGNORECASE.
# Never swap the expression for subclasses or if the original policy changes.
_FAST_PRIVATE = r'''
_original_private = PRIVATE
_email_branch = r'|[\w.+-]+@[\w.-]+\.\w+'
if PRIVATE.pattern.count(_email_branch) != 1:
    raise RuntimeError('unknown privacy expression')
_without_email = re.compile(PRIVATE.pattern.replace(_email_branch, ''), PRIVATE.flags)
'''


def _one(code,old,new):
    if code.count(old)!=1:
        raise ValueError('unexpected source shape')
    return code.replace(old,new)


def patch(name: str,code: str) -> str:
    name=name.replace('\\','/').split('/')[-1]
    if name not in PINS:
        return code
    if hashlib.sha256(code.encode('utf-8')).hexdigest()!=PINS[name]:
        raise ValueError('unexpected 0.5.15 reader: '+name)
    legacy=name=='video_memory.py'
    code=_one(code,'\ndef read_lesson(', _CACHE.replace('__LIMIT__','2' if legacy else '12')+'\n\ndef read_lesson(')
    if legacy:
        code=_one(code,'\ndef clean(value):', _FAST_PRIVATE+'\n\ndef clean(value):')
        code=_one(code,'    require(not PRIVATE.search(value)',"""    pattern = _without_email if type(value) is str and '@' not in value and PRIVATE is _original_private else PRIVATE
    require(not pattern.search(value)""")
        code=_one(code,"""    raw = read_bytes(kb)
    require(0 < len(raw) < 800000)
    obj = json.loads(raw)
    require(validate(obj) == key and encoded(obj) == raw and read_bytes(hq) == report(obj))""",
                  """    pending = _deque(maxlen=_MAX_PAGES)
    raw = _snapshot(read_bytes(kb), 800000)
    obj = _verified_json(raw, key, 'single', pending)
    require(validate(obj) == key and read_bytes(hq) == report(obj))
    _commit_pages(pending)""")
    else:
        code=_one(code,"""    raw=read_bytes(kb)
    require(0<len(raw)<700000)
    obj=json.loads(raw)
    require(raw==encoded(obj))""",
                  """    pending = _deque(maxlen=_MAX_PAGES)
    raw = _snapshot(read_bytes(kb), 700000)
    obj = _verified_json(raw, key, 'manifest', pending)""")
        code=_one(code,"""        chunk=read_bytes(piece_path(key,check))
        require(0<len(chunk)<700000 and hashlib.sha256(chunk).hexdigest()==check)
        rows=json.loads(chunk)
        require(isinstance(rows,list) and rows and chunk==encoded(rows))""",
                  """        chunk = _snapshot(read_bytes(piece_path(key,check)), 700000)
        rows = _verified_json(chunk, key, 'chunk', pending, check)
        require(isinstance(rows,list) and rows)""")
        code=_one(code,'    require(validate(obj)==key and read_bytes(hq)==report(obj,key))',
                  '    require(validate(obj)==key and read_bytes(hq)==report(obj,key))\n    _commit_pages(pending)')
    compile(code,name,'exec')
    return code


def local_readers(originals):
    """Two extra local modules. Preserve both delivery readers byte for byte."""
    old,new=PINS
    return {'fast_video_memory.py':patch(old,originals[old]),
            'fast_video_memory_v2.py':patch(new,originals[new]).replace(
                'from video_memory import ', 'from fast_video_memory import ')}
