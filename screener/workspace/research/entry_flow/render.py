"""Build a standalone interactive inspection of measured events."""

import pandas as pd, numpy as np
from pathlib import Path
import json, sys


def render(months, path):
    a = pd.concat(
        [
            pd.read_csv(f"{mode}{m}.csv").assign(mode=mode)
            for mode in ["m", "r"]
            for m in months
        ],
        ignore_index=True,
    )
    a["bars"] = None
    for s, b in a.groupby("symbol"):
        for m in months:
            x = np.load(s + (".npy" if m == "5" else "06.npy"))
            block = x.reshape(-1, 5, 7)
            bars = np.stack(
                [
                    block[:, 0, 1],
                    block[:, :, 2].max(1),
                    block[:, :, 3].min(1),
                    block[:, -1, 4],
                ],
                axis=1,
            )
            lookup = {int(r[0, 0]): j for j, r in enumerate(block)}
            for row in b.itertuples():
                if row.T[6] != m:
                    continue
                i = lookup[pd.Timestamp(row.T, tz="UTC").value // 1000000]
                a.at[row.Index, "bars"] = bars[i - 13 : i + 6].tolist()
    assert all(len(z) == 19 for z in a.bars)
    payload = a.to_json(orient="records", double_precision=10)
    src = Path("view.html").read_text().replace("__RECORDS__", payload)
    Path(path).write_text(src)


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2])
