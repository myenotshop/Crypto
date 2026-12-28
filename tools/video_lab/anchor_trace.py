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
        "Y — яркость, U и V — цвет. previous_changed и anchor_changed — "
        "есть ли отличия, null — не сравнивали. hold и previous_hold отмечают "
        "долгий показ этого и предыдущего кадров, не доказывают потерю. "
        "edge — сила перехода из source_lines.edges, null — отметки нет. "
        "Показаны отличия от указанного опорного кадра. Сжатие может сдвинуть "
        "отметки или скрыть изменение. По ним нельзя установить время действия. "
        "Пустая отметка не исключает движения. Смотреть весь оригинал со звуком.")

REASONS = {
    "busy": "Частые изменения, поиск отрезков пропущен",
    "overload": "Слишком много отрезков для списка",
    "changed": "Отрезки яркости от опоры не найдены",
    "empty": "Сжатие могло скрыть детали",
    "visible": "Найдены отрезки яркости относительно опоры",
}


def comparison(i, anchor, adjacent, baseline, state, gap, holds):
    """Describe decoded samples only. A long display is not a proven cut."""
    def planes(counts):
        return ", ".join(name.upper() for name, n in counts.items() if n)

    prev = None if adjacent is None else any(adjacent.values())
    base = None if baseline is None else any(baseline.values())
    parts = []
    hold, prior = holds.get(i), holds.get(i-1)
    if prior:
        duration = prior["end_s"] - prior["first_s"]
        parts.append(f"Кадр {i-1} показан {duration:.6g} с, внутри интервала нет сравнения")
    if gap:
        parts.append("Перед кадром разрыв, с предыдущим не сравнивали")
    elif prev is True:
        parts.append(f"Отличие от кадра {i-1} ({planes(adjacent)})")
    elif prev is False:
        parts.append(f"Кадр совпадает с предыдущим ({i-1})")
    if base is None:
        parts.append(f"Новая опора {anchor}, сравнения с опорой нет")
    elif base:
        parts.append(f"Отличие от опоры {anchor} ({planes(baseline)})")
    elif prev:
        parts.append(f"Возврат к опоре {anchor}")
    else:
        parts.append(f"Совпадение с опорой {anchor}")
    if state in REASONS:
        parts.append(REASONS[state])
    if hold:
        duration = hold["end_s"] - hold["first_s"]
        parts.append(f"Долгий показ {duration:.6g} с, проверьте интервал в оригинале")
    return dict(previous_changed=prev, anchor_changed=base, hold=hold,
                previous_hold=prior, label=". ".join(parts) + ".")


def trace(bounds, source, read, size, locate, *, holds=()):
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
    hold_map = {item["frame"]: item for item in holds}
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
                         segments=groups, **comparison(i, anchor, adjacent, baseline,
                                                       state, i in cuts, hold_map)))
    return dict(state="local_only", note=NOTE, rows=rows)
