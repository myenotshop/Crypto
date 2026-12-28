"""AI03 open experiment: retain a delivered SIM/M1 slot 3 in the reader's journal."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_anchors as a
import strict_advisors
from vote_receipt import _unique


def _delivery(ep, t, memo):
    # A memo denotes a delivery NOW, not everything present at the source.
    if (type(memo) is not tuple or len(memo) != 3 or memo[0] != ep
            or type(memo[1]) is not int or not 3 <= memo[1] <= t
            or type(memo[2]) is not str):
        return None
    try:
        row = json.loads(memo[2], object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        return None
    if (type(row) is not dict or row.get('end') != 3
            or type(row.get('received')) is not int
            or row['received'] > memo[1]):
        return None
    # Use the original validator for the single delivered slot. Slots 1 and 2
    # are deliberately absent here. The full prefix is checked by the rule.
    accepted, _ = a.enot.validate([row], memo[1], 3)
    return row if accepted else None


def visible(db, ep, packet, delivered):
    """Prepare a missing-slot cut for replay.append on the same single-reader DB.

    One trusted journal per run. Supply only observed deliveries and a packet
    with slot 3 absent. Switch-off experiments use a separate history.
    """
    strict_advisors.check_shelf(packet)
    t = packet['t']
    if (type(ep) is not str or not ep.strip() or type(t) is not int or t < 3
            or packet['length'] < 3 or any(r['end'] == 3 for r in packet['rows'])):
        raise ValueError('expected episode and gap at slot 3')
    last = db.execute('SELECT t, record FROM log WHERE ep=? ORDER BY t DESC LIMIT 1',
                      (ep,)).fetchone()
    prior = None
    if last is not None:
        entry = json.loads(last[1], object_pairs_hook=_unique)
        if entry['ep'] != ep or entry['input']['t'] != last[0] or last[0] >= t:
            raise ValueError('wrong reader history')
        prior = next((r for r in entry['input']['rows'] if r['end'] == 3), None)
    source = _delivery(ep, t, delivered)
    if prior is not None:
        if source is not None and dict(source, received=prior['received']) != prior:
            raise ValueError('conflicting final')
        effective = prior
    elif source is not None:
        effective = dict(source, received=t)
    else:
        return packet
    return a.c.packet(packet['rows']+[effective], t, packet['length'],
                      packet['tolerance'], packet['shelf'])
