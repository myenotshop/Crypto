"""Spatial evidence, independent reference tiles and bounded pair retention."""
import heapq
import json
import zlib


class Grid:
    def __init__(self, w, h, threshold, backend):
        self.w, self.h, self.threshold, self.np = w, h, threshold, backend
        self.ref, self.last, self.activity, self.count = {}, {}, {}, {}
        self.cols, self.rows = min(4, w), min(4, h)

    def tiles(self, rgb):
        w, h, np = self.w, self.h, self.np
        if np is not None:
            image = np.frombuffer(rgb, np.uint8).reshape(h, w, 3)
        for y in range(self.rows):
            a, b = y*h//self.rows, (y+1)*h//self.rows
            for x in range(self.cols):
                l, r = x*w//self.cols, (x+1)*w//self.cols
                yield (y*self.cols+x, image[a:b, l:r].copy() if np is not None else
                       b"".join(rgb[3*(i*w+l):3*(i*w+r)] for i in range(a, b)))

    def compare(self, a, b):
        np = self.np
        if np is not None:
            # Compare every byte. A static chart tile needs no difference arrays.
            if not np.any(a != b):
                return 0, 0
            diff = np.subtract(a, b, dtype=np.int16)
            np.abs(diff, out=diff)
            changed = (diff[:, :, 0] | diff[:, :, 1] | diff[:, :, 2])
            return int(diff.max()), int(np.count_nonzero(changed))
        if a == b:
            return 0, 0
        # Whole RGB pixels only. Equal blocks can be skipped without sampling.
        peak = pixels = 0
        block = 3 * 256
        for i in range(0, len(a), block):
            u, v = a[i:i+block], b[i:i+block]
            if u != v:
                pixels += sum(u[j:j+3] != v[j:j+3] for j in range(0, len(u), 3))
                peak = max(peak, max(abs(x-y) for x, y in zip(u, v)))
        return peak, pixels

    def scan(self, rgb):
        cells, hits, score = [], [], 0
        for k, tile in self.tiles(rgb):
            if k in self.last:
                peak, area = self.compare(self.last[k], tile)
                ref = peak if self.last[k] is self.ref[k] else self.compare(self.ref[k], tile)[0]
                if peak or ref:
                    cells.append([k, peak, area, ref])
                if max(peak, ref) >= self.threshold:
                    hits.append(k)
                    score = max(score, round(max(peak, ref)/(1+self.activity[k]), 4))
                    self.ref[k] = tile
                    self.count[k] += 1
                elif not ref:
                    self.ref[k] = tile
                self.activity[k] = .9*self.activity[k]+.1*peak
            else:
                self.ref[k], self.activity[k], self.count[k] = tile, 0, 0
            self.last[k] = tile
        return cells, hits, score


class Pairs:
    """Balance eight time slices by pair count, prefer locally unusual changes."""
    # At most one rejected neighbour. Larger frames use the uncached path.
    cache_bytes = 16 * 1024**2

    def __init__(self, root, budget, encode):
        self.root, self.budget, self.encode = root, budget, encode
        self.used = 0
        self.refs, self.sizes = {}, {}
        self.groups = [[] for _ in range(8)]
        self._pending = None

    def path(self, i):
        return self.root / f"frame-{i:09d}.png"

    def offer(self, i, fraction, score, before, after):
        pending, self._pending = self._pending, None
        if not self.budget:
            return
        target = self.groups[min(7, max(0, int(8*fraction)))]
        entry = score, zlib.crc32(str(i).encode("ascii")), i
        # No partial pair. Account for shared neighbours, including during eviction.
        add = {}
        if i-1 not in self.refs:
            if pending is not None and pending[0] == i-1 and pending[1] is before:
                add[i-1] = pending[2]
            else:
                add[i-1] = self.encode(before)
        del pending
        if i not in self.refs:
            data = add[i] = self.encode(after)
            if (type(after) is bytes and type(data) is bytes
                    and len(after) + len(data) <= self.cache_bytes):
                self._pending = (i, after, data)
        if sum(len(v) for v in add.values())+self.sizes.get(i-1, 0) > self.budget:
            return
        for j in (i-1, i):
            self.refs[j] = self.refs.get(j, 0)+1
            if j in add:
                self.sizes[j] = len(add[j])
                self.used += self.sizes[j]
        heapq.heappush(target, entry)
        while self.used > self.budget:
            group = min((g for g in self.groups if g), key=lambda g: (-len(g), g[0]))
            _, _, victim = heapq.heappop(group)
            for j in (victim-1, victim):
                self.refs[j] -= 1
                if not self.refs[j]:
                    del self.refs[j]
                    self.used -= self.sizes.pop(j)
                    if j not in add:
                        self.path(j).unlink()
        for j, data in add.items():
            if j in self.refs:
                with self.path(j).open("xb") as out:
                    out.write(data)
        if i in self.refs:
            self._pending = None

    def finish(self, spool):
        self._pending = None
        missing, first = 0, None
        active = {}
        spool.seek(0)
        with (self.root/"frames.jsonl").open("x", encoding="utf8") as log, (
                self.root/"events.jsonl").open("x", encoding="utf8") as events:
            def close(k):
                start, end = active.pop(k)
                events.write(json.dumps(dict(cell=k, before=start-1, middle=(start+end)//2,
                                             last=end))+"\n")

            for line in spool:
                row = json.loads(line)
                i = row["index"]
                for k in list(active):
                    if k not in row["hits"] or row.get("boundary") in ("gap", "overlap"):
                        close(k)
                for k in row["hits"]:
                    active[k] = active.get(k, (i,))[0], i
                if row["hits"]:
                    if i-1 in self.refs and i in self.refs:
                        row.update(before=self.path(i-1).name, after=self.path(i).name)
                    else:
                        if not missing:
                            first = row["from_s"]
                        missing += 1
                        row["status"] = "incomplete_pair"
                log.write(json.dumps(row, separators=(",", ":"))+"\n")
            for k in list(active):
                close(k)
        return missing, first
