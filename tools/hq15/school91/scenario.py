"""Teacher-only replay of the edited line drawing. No candle reconstruction."""
from dataclasses import dataclass,replace

@dataclass(frozen=True)
class View:
    version: int
    observations: tuple
    assessment: str=''
    extended: bool=False

def path(views,version):
    branch=[v.observations for v in views if v.version==version]
    if not branch or any(b[:len(a)]!=a for a,b in zip(branch,branch[1:])):
        raise ValueError('rewritten history')
    return branch[-1]

def replay(samples):
    # Verified by eye on this fixed scene. Crossing count alone cannot identify a range.
    early=View(1,('out',))
    back=replace(early,observations=('out','back'))
    edited=replace(back,extended=True)
    later=replace(edited,assessment='deviation')
    alternative=View(2,early.observations,extended=True)
    below=replace(alternative,observations=('out','below'))
    views={230494:early,230556:back,230640:edited,231284:later,
           232457:later,232559:alternative,232676:below}
    for n,v in views.items():
        num,extended=samples[n]
        if (num,extended)!=(1+int('back' in v.observations),v.extended):
            raise ValueError(n)
    if early.assessment or back.assessment or edited.assessment or not later.assessment:
        raise ValueError('earlier assessment')
    if path(views.values(),1)!=('out','back') or path(views.values(),2)!=('out','below'):
        raise ValueError('scenario')
    try:path([replace(v,version=1) for v in views.values()],1)
    except ValueError:pass
    else:raise ValueError('merged scenarios')
    print('PASS. Original path and alternative separate. Forced merge rejected.')
