"""Verified minute constituents and one shared SVG drawing for both exports."""
from html import escape

import m1_turnover as m1
from costs import require


def series(rule, at, evidence, messages):
    grouped = {symbol: [] for symbol in evidence}
    for row in messages:
        if row["got_ms"] <= at:
            grouped[row["symbol"]].append(row)
    result = {}
    for symbol,rows in grouped.items():
        points = []
        measured = m1._measure(rule,rows,at,trace=points)
        require(measured["status"]=="complete" and measured==evidence[symbol]
                and measured["count"]==len(points)
                and sum(p*q for _,_,p,q in points)==measured["value"],
                "Chart does not match minute evidence")
        result[symbol] = tuple(points)
    return result


def columns(points):
    # Reserve space for the longest price and up to three fractional digits.
    digits = max((len(str(p)) for _,_,p,_ in points),default=1)
    return max(1,min(5,300//max(60,11*digits+10)))


def height(points):
    return 92+40*((max(1,len(points))-1)//columns(points))


def drawing(symbol, points):
    """X is event time. The legend reads in sequence order, including ties."""
    name = escape(symbol,quote=True)
    if not points:
        return (f'<g data-symbol="{name}" data-count="0">'
                '<text x="152" y="49" text-anchor="middle" fill="#466077" '
                'font-size="15">За минуту сделок нет</text></g>')
    prices = [p for _,_,p,_ in points]
    lo,hi = min(prices),max(prices)
    def location(offset,price):
        x = 8 + 288*offset/m1.MINUTE
        y = 26 if hi==lo else 44-36*(price-lo)/(hi-lo)
        return f"{x:.5f}",f"{y:.3f}"
    coords = [location(offset,price) for offset,_,price,_ in points]
    poly = " ".join(x+","+y for x,y in coords)
    out = [f'<g data-symbol="{name}" data-count="{len(points)}" font-family="DejaVu Sans,sans-serif">',
           '<path d="M8 48H296" stroke="#ccdbe3"/>',
           f'<polyline fill="none" stroke="#008e85" stroke-width="2" points="{poly}"/>']
    cols = columns(points)
    for i,((offset,seq,price,qty),(x,y)) in enumerate(zip(points,coords,strict=True)):
        t = f"{offset//1000}.{offset%1000:03d}".rstrip("0").rstrip(".")
        cells = min(cols,len(points)-i//cols*cols)
        cx = 152 if cells==1 else 152+(i%cols-(cells-1)/2)*300/cells
        cy = 67 + (i//cols)*40
        out.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#00766e" '
                   f'data-seq="{seq}" data-ms="{offset}" data-qty="{qty}">'
                   f'<title>№{seq} · {t} с · {price} × {qty}</title></circle>'
                   f'<text x="{cx:.2f}" y="{cy}" text-anchor="middle" fill="#152f49" '
                   f'font-size="15" class="price">{price}</text>'
                   f'<text x="{cx:.2f}" y="{cy+16}" text-anchor="middle" fill="#466077" '
                   f'font-size="12" class="time">{t} с</text>')
    return "".join(out)+"</g>"
