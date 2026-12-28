"""AI03 corrected simulation entry point. check_anchors remains the frozen control."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_anchors as base

POLICY = 'strict-advisors/1'
MODES = {p+'/'+s: (p,s) for p in ('bound','fixed') for s in ('A','B','AB')}


class ConfigError(ValueError):
    """A misconfigured consultation is never an instruction to turn it off."""


def check_shelf(packet):
    """A disabled feature must be an explicit JSON false, never a false-like string."""
    if type(packet) is not dict or type(packet.get('shelf')) is not bool:
        raise ConfigError('shelf must be a boolean')


class Ballot(list):
    """In-process source tag. For persistence use the named vote_receipt envelope."""
    def __init__(self, source, records):
        super().__init__(records)
        self.source = source


def combine(view, out, votes, labels='AB'):
    if view is not None:
        check_shelf(view)
    if type(labels) is not str or labels not in ('A','B','AB'):
        raise ConfigError('expected A, B or AB')
    if (view is None or type(votes) is not list or len(votes) != len(labels)
            or out['t'] != view['t'] or out['version'] != base.enot.VERSION):
        return 'abstain'
    expected = set(base.keys(out['sides'], base.digest(view)))
    for label, group in zip(labels, votes, strict=True):
        if not isinstance(group, Ballot) or group.source != label:
            return 'abstain'
        seen = set()
        for record in group:
            if type(record) is not tuple or len(record) != 2:
                return 'abstain'
            key, passed = record
            if (type(passed) is not bool or type(key) is not tuple or len(key) != 7
                    or not all(type(key[i]) is str for i in (0,1,6))
                    or not all(type(i) is int for i in key[2:6])
                    or key in seen or key not in expected):
                return 'abstain'
            seen.add(key)
        if seen != expected:
            return 'abstain'
    return base.combine(view, out, votes)


def consult(p, out, mode, calls):
    check_shelf(p)
    if type(mode) is not str:
        raise ConfigError('mode must be a string')
    if mode == 'off':
        return out['action'], []
    if mode not in MODES:
        raise ConfigError('invalid policy or advisor set')
    policy, labels = MODES[mode]
    if policy == 'fixed':
        return base.consult(p, out, mode, calls)
    view = base.snapshot(p)
    if view is None:
        return 'abstain', None
    votes = []
    for label in labels:
        calls[mode+'/'+label] += 1
        votes.append(Ballot(label, base.ballot(view,label)))
    return combine(view,out,votes,labels), votes
