"""02.2 teaching aid. Apply supplied facts only. No pivot, trade or exam logic.
Bounds are UTC integers [start, end) for explicitly identified episodes,
not chart viewport bounds. Parent window must be the dated correction.
"""
from dataclasses import dataclass
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'school65'))
from terms import delta

@dataclass(frozen=True)
class Slice:
    symbol:str
    minutes:int
    start:int
    end:int
    available:int
    first:str
    last:str
    trend:str='?'
    correction:bool|None=None

    def __post_init__(self):
        if (not isinstance(self.symbol,str) or not self.symbol.strip() or
            any(type(n)!=int for n in (self.minutes,self.start,self.end,self.available)) or
            self.minutes<1 or not self.start<self.end<=self.available or
            self.trend not in ('U','V','?') or
            self.correction is not None and type(self.correction)!=bool):
            raise ValueError('invalid evidence')

def see(item,now):
    if item is None or item.available>now:return None
    return dict(period=item.minutes,net=delta(item.first,item.last),trend=item.trend,
                correction=item.correction)

def compare(parent,local,now):
    if type(now)!=int:raise ValueError('cutoff')
    high,low=see(parent,now),see(local,now)
    if high is None or low is None:reason='insufficient'
    elif parent.symbol!=local.symbol:reason='different_instrument'
    elif parent.minutes<=local.minutes:reason='wrong_scale'
    elif not parent.start<=local.start<local.end<=parent.end:reason='outside'
    elif high['correction'] is not True:reason='parent_correction_not_established'
    else:reason='inside'
    return dict(parent=high,local=low,link=reason,
                local_structure_inside=reason=='inside' and low['trend']!='?')
