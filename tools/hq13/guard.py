"""Necessary budget condition for a fully funded, synthetic, one-unit long only.
Never approve a trade. No submitted order, connection, stop guarantee or forecasting.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Envelope:
    # Source = immutable venue guarantee simulated in test only. A bar is not such evidence.
    symbol:str
    at:int
    through:int
    floor:int
    size:int
    source:str
    available:int

def check(*,symbol,price,at,end,fee,budget,free,reserved,evidence=None):
    values=(price,at,end,fee,budget,free,reserved)
    if (type(symbol) is not str or symbol!='TEST-A#1' or any(type(v) is not int or v<0 for v in values)
        or not price or not at or end<=at):
        return dict(fits=False,loss=None,reason='unknown_terms')
    if free<reserved+price+fee:
        return dict(fits=False,loss=None,reason='funds')
    floor=0
    if evidence is not None:
        if (type(evidence) is not Envelope or evidence.symbol!=symbol or evidence.source!='fixture/guarantee'
            or any(type(v) is not int for v in (evidence.at,evidence.through,evidence.floor,evidence.size,evidence.available))
            or not 0<evidence.at<=evidence.available<=at<end<=evidence.through
            or not 0<=evidence.floor<=price or evidence.size!=1):
            return dict(fits=False,loss=None,reason='unusable_evidence')
        floor=evidence.floor
    # No lower bound beyond zero for the price without a guaranteed exit.
    loss=price-floor+fee*2
    return dict(fits=loss<=budget,loss=loss,reason='within_budget' if loss<=budget else 'loss_bound')
