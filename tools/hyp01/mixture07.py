"""Fixed horizon, fixed prior on starts. Diagnostic on synthetic outcomes only."""
from itertools import islice


def mixture_path(anchor, outcomes):
    """Sum the active likelihood ratios and carry inactive units unchanged."""
    if anchor not in (0,1):
        raise ValueError('frozen direction required')
    active = 0.
    for n,y in enumerate(islice(outcomes,30),1):
        if y not in (None,0,1):
            raise ValueError('binary or absent outcome required')
        active = (active+1)*(1.8 if y is not None and y!=anchor else .2)
        yield (active + (30-n))/30


def mixture_cross(anchor, outcomes):
    return next((n for n,v in enumerate(mixture_path(anchor,outcomes),1) if v>=20),None)
