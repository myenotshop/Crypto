"""Teach the difference between local geometry and a structurally anchored event.
Use only steps known at t. Until independent labels are available, no credit."""
from inspect57 import relation

def evaluate(bars,anchor,side,prior,proven_at,t):
    # anchor and prior refer to already identified points, not evidence for their roles.
    if not 1<=prior<anchor<t<=len(bars) or side not in ('up','down'):raise ValueError('bounds')
    s=1 if side=='up' else -1
    edge=bars[prior-1][2 if s==1 else 1]
    label,path=relation(bars[anchor-1:t],edge,s)
    out=dict(geometry=label,credit=False,trade=False)
    if proven_at is None or not prior<proven_at<=anchor:
        return dict(out,state='unknown_role')
    if label=='three_closes':
        first=next(i for i in range(2,len(path)) if path[i-2:i+1] in ('XBB','BBB'))
        if any(x in path[:first+1] for x in ('G','=','R')):
            return dict(out,state='review')
        return dict(out,state='opposite_break',known=anchor+1+first)
    if label in ('boundary_or_gap','return_third','other_body'):
        if path.endswith(('X','XB')) and not any(x in path for x in ('R','G','=')):
            return dict(out,state='wait')
        return dict(out,state='review')
    return dict(out,state='no_opposite_break')

def guarded(bars,episode,prior,proof):
    """Preserve the first invalidation even if the graph recrosses later."""
    a,edge,t,side=episode
    for i in range(a+1,t+1):
        state=evaluate(bars,a,side,prior,proof,i)
        if state['state'] in ('opposite_break','unknown_role','review'):return state
    return state
