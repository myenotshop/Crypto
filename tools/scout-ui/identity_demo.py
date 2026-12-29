"""Disposable synthetic registrations. No user paths or real profiles."""
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated or len(sys.argv) != 1:
        raise SystemExit("Нужен запуск python -I -B identity_demo.py без параметров")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from contextlib import contextmanager, ExitStack
from datetime import datetime
import shutil
from unittest.mock import patch
import uuid

import plan_versions as versions
import test_plan_checkpoint as fixture

app = fixture.app


@contextmanager
def sample(*, legacy=False, other_peer=False, later=False):
    """Construct independent twins with a fixed synthetic episode ID and clock.

    All fixture changes precede the first verified checkpoint. Never adapt
    a saved profile, never derive a replacement token after the archive loss.
    """
    x = fixture.Registered()
    policy = app.case._policy

    def choose(role, candidates, values):
        answers = policy(role, candidates, values)
        if other_peer and role == "B":
            answers[app.case.A] = app.case.decision("pass", app.case.D, 60, "OTHER_PEER")
        return answers

    render = app.case.export if legacy else app._desktop_export
    try:
        with patch.object(app, "_desktop_export", render), \
                patch.object(app, "datetime") as clock, \
                patch.object(app.uuid, "uuid4", return_value=uuid.UUID(int=10)), \
                patch.object(app.case.trial.time, "time_ns", side_effect=[10, 11, 13 if later else 12, 14, 15, 16]), \
                patch.object(app.case, "_policy", choose):
            clock.now.return_value = datetime(2026, 12, 29)
            x.setUp()
        root, archive, name, first = x.args
        code, text = fixture.check.inspect(*x.args)
        prior = app.digest(x.seal.read_bytes())
        app.require(code == 0 and text.endswith(prior), "No initial checkpoint")
        shutil.rmtree(archive)
        yield root, name, first, prior
    finally:
        x.doCleanups()


def run():
    with ExitStack() as stack:
        a, b, c, d = (stack.enter_context(sample(**params)) for params in
                   ({}, {"legacy": True}, {"other_peer": True}, {"later": True}))
        app.require(a[1:3] == b[1:3] == c[1:3] == d[1:3], "Not a controlled pair")
        status, one = versions.identity.inspect(*a)
        app.require(status == 0, "Unverified example")
        lines = [one]
        for other in (b, c, d):
            code, text = versions.compare(a[0], other[0], *a[1:], other[3])
            app.require(code == 3, "Expected a difference")
            lines.append(text)
        return "\n\n".join(lines)


if __name__ == "__main__":
    print(run())
