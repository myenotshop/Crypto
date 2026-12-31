"""Host-side single-use transcript. The player gets only prompt bytes.
The storage directory and callbacks must belong to the isolated test runner.
"""
import os, tempfile
from pathlib import Path
from paired71 import digest,encode,seal_first
from check import require,parse

def publish(directory,name,obj):
    # Complete the write before the target name becomes visible. No overwriting.
    data=encode(obj)
    with tempfile.NamedTemporaryFile(dir=directory,delete=False) as stream:
        source=Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            source.unlink(missing_ok=True)
            raise
    try:
        os.link(source,directory/name)
    finally:
        source.unlink(missing_ok=True)
    if os.name=='posix':
        fd=os.open(directory,os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
    require((directory/name).read_bytes()==data,'receipt mismatch')

def record_pair(root,session,item,before,early_prompt,make_later,player):
    """No preloaded second prompt. A failed attempt is recorded, never retried here."""
    folder=Path(root)/digest([session,item])
    folder.mkdir(mode=0o700,exist_ok=False)
    publish(folder,'start.json',dict(session=session,item=item,at=before,prompt=digest(early_prompt)))
    first=parse(player(encode(early_prompt)))
    stamp=seal_first(session,item,before,first)
    publish(folder,'first.json',dict(response=first,seal=stamp))
    later=make_later()
    require(parse((folder/'first.json').read_bytes())==dict(response=first,seal=stamp),'first changed')
    publish(folder,'second-prompt.json',dict(prompt=digest(later),previous=stamp))
    second=parse(player(encode(later)))
    require(parse((folder/'first.json').read_bytes())==dict(response=first,seal=stamp),'first changed')
    row=dict(id=item,first=dict(first=first,later=second),extra=[])
    publish(folder,'answer.json',row)
    return row,stamp
