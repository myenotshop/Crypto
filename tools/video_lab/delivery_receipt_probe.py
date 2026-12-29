"""Synthetic replay oracle for L1. No editor imports, files, clients or network."""
from itertools import product


def outcome(saved, remote, boundary, retry):
    """Model one run after preparation. A means original, B means different."""
    if retry:
        if saved != 'A':
            return saved, remote, False, 0
        if remote == '-' and boundary != 'before':
            remote = 'A'
        if remote != 'A' or boundary != 'ok':
            return saved, remote, False, 0
        return '-', remote, True, 0
    if saved != '-' or boundary == 'before':
        return saved, remote, False, 0
    if remote != '-':
        return saved, remote, True, 0
    return 'A' if boundary == 'lost' else '-', 'A', boundary == 'ok', 2


def probe():
    checked = 0
    for saved, remote, boundary, retry in product(('-', 'A', 'bad'), ('-', 'A', 'B'),
                                                  ('before', 'lost', 'ok'), (False, True)):
        local, published, receipt, runs = outcome(saved, remote, boundary, retry)
        if remote != '-':
            assert published == remote
        if retry or saved != '-':
            assert runs == 0
        if saved != '-' and local == '-':
            assert retry and saved == published == 'A' and receipt
        if retry and receipt:
            assert boundary == 'ok' and saved == published == 'A'
        checked += 1
    lost = outcome('A', '-', 'lost', True)
    assert lost == ('A', 'A', False, 0)
    assert outcome(*lost[:2], 'ok', True) == ('-', 'A', True, 0)
    # An identity based on source, captions and mode cannot prove equal picks.
    old = (0, 7, 14, 29)
    current = (0, 6, 7, 14, 29)
    _, _, url, runs = outcome('A', 'A', 'ok', True)
    assert url and not runs and set(current) - set(old) == {6}
    print(checked, 'states; readback lost then recovered; receipt does not certify frame 6')


if __name__ == '__main__':
    probe()
