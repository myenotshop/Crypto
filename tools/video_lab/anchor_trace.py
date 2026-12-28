"""Optional per-frame navigation for a completed source_lines pass (no credit)."""

try:
    import numpy as np
except ImportError:
    np = None


def delta(left, right, pixels):
    """Count changed samples per decoded plane, including single-code changes."""
    if np is None:
        def count(start, stop):
            return sum(left[i] != right[i] for i in range(start, stop))
    else:
        a, b = (np.frombuffer(buf, dtype=np.uint8) for buf in (left, right))

        def count(start, stop):
            return int(np.count_nonzero(a[start:stop] != b[start:stop]))
    split = pixels + pixels // 4
    return dict(y=count(0, pixels), u=count(pixels, split), v=count(split, len(right)))


NOTE = ("previous_delta и anchor_delta — число изменённых отсчётов Y, U, V "
        "относительно соседа слева и опоры в YUV420p. null — нет сравнения. "
        "edge — сила перехода из source_lines.edges, null — отметки нет. "
        "Показаны отличия от указанного опорного кадра. Сжатие может сдвинуть "
        "отметки или скрыть изменение. По ним нельзя установить время действия. "
        "Пустая отметка не исключает движения. Смотреть весь оригинал со звуком.")

REASONS = {
    "reference": "Опорный кадр, сравнения нет",
    "gap": "После разрыва выбрана новая опора",
    "busy": "Частые изменения, сравнение не определено",
    "overload": "Слишком много отрезков, сравнение не определено",
    "changed": "Есть изменение, отрезки не определены",
    "empty": "Отрезков выше порога не найдено",
    "visible": "Видны отличия от опоры",
}


def trace(bounds, source, read, size, locate):
    """Use detail_reader.at and segment_hints. Caller must discard on decode failure.

    No frame sampling, interval inference or association between separate marks.
    source and bounds must come from the same unchanged original.
    """
    if source["state"] != "local_only" or len(bounds) < 2:
        raise ValueError("source unavailable")
    cuts = set()
    for i, (start, end) in enumerate(bounds):
        if not start < end or (i and not bounds[i-1][1] <= start):
            raise ValueError("clock")
        if i and bounds[i-1][1] != start:
            cuts.add(i)
    if (sorted(cuts) != [x["frame"] for x in source["breaks"]]
            or source["checked_transitions"] != len(bounds)-1-len(cuts)):
        raise ValueError("different timeline")
    busy = set()
    for span in source["busy"]:
        lo, hi = span["first"], span["last"]
        if not 0 <= lo < hi < len(bounds) or cuts.intersection(range(lo+1, hi+1)):
            raise ValueError("busy span")
        busy.update(range(lo, hi+1))

    edges = {e["frame"]: e["strength"] for e in source.get("edges", ())}
    previous = None
    pixels = size[0]*size[1]
    rows = []
    for i, (start, end) in enumerate(bounds):
        frame = bytes(read(i))
        if len(frame) != size[0]*size[1]*3//2:
            raise ValueError("incomplete frame")
        groups = baseline = None
        adjacent = None if not i or i in cuts else delta(previous, frame, pixels)
        previous = frame
        if i in busy or not i or i in cuts:
            anchor, reference = i, bytes(frame)
            state = "busy" if i in busy else "gap" if i else "reference"
        else:
            baseline = adjacent if anchor == i-1 else delta(reference, frame, pixels)
            groups = locate(reference, frame, size)
            if groups is None:
                state = "overload"
            else:
                state = "visible" if any(groups.values()) else "empty"
                if state == "empty" and (any(adjacent.values()) or any(baseline.values())):
                    state = "changed"
        rows.append(dict(frame=i, first_s=float(start), end_s=float(end),
                         anchor=anchor, after_gap=i in cuts, state=state,
                         previous_delta=adjacent, anchor_delta=baseline, edge=edges.get(i),
                         label=REASONS[state], segments=groups))
    return dict(state="local_only", note=NOTE, rows=rows)

