"""PROTOTYPE, throwaway. Ticket: "What does the calling code look like?".

Four call styles for describing a Map and getting SVG back, side by side.
Every snippet on the page is executed against a rough renderer, so what you
read is what runs. Style arguments, Background arguments and view fitting are
placeholders: they belong to other tickets.

Run:  uv run python prototypes/call_styles.py
Then open prototypes/call_styles.html
"""

from dataclasses import dataclass, replace
from html import escape
from pathlib import Path

from pygeoif.factories import shape

HERE = Path(__file__).parent

# --- rough renderer, shared by all styles (not what is being judged) ---------


def _path(rings, style):
    d = "".join(
        "M" + " L".join(f"{p[0]},{-p[1]}" for p in ring) + " Z" for ring in rings
    )
    return f'<path d="{d}" fill-rule="evenodd" {style}/>'


def _draw(data, fill, stroke):
    if isinstance(data, list):
        return "".join(_draw(d, fill, stroke) for d in data)
    geo = getattr(data, "__geo_interface__", data)
    if geo["type"] == "FeatureCollection":
        return _draw(geo["features"], fill, stroke)
    if geo["type"] == "Feature":
        return _draw(geo["geometry"], fill, stroke)
    g = shape(geo)
    style = f'fill="{fill}" stroke="{stroke}" stroke-width="0.3"'
    if g.geom_type == "Point":
        return f'<circle cx="{g.x}" cy="{-g.y}" r="1" {style}/>'
    if g.geom_type == "LineString":
        d = "M" + " L".join(f"{p[0]},{-p[1]}" for p in g.coords)
        return f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="0.5"/>'
    return _path([g.exterior.coords, *(r.coords for r in g.interiors)], style)


def _svg(layers, background, width):
    """Layers are (data, fill, stroke) tuples."""
    bg = ""
    if background:
        bg = '<rect x="-25" y="-72" width="70" height="40" fill="#123a5a"/>'
    body = "".join(_draw(*layer) for layer in layers)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{width * 40 // 70}" viewBox="-25 -72 70 40">{bg}{body}</svg>'
    )


@dataclass(frozen=True)
class Background:
    image: str
    bounds: tuple = (-180, -90, 180, 90)


@dataclass(frozen=True)
class Layer:
    data: object
    fill: str = "#cfd8c0"
    stroke: str = "#556"


def _layer(item):
    if isinstance(item, Layer):
        return item.data, item.fill, item.stroke
    return item, Layer.fill, Layer.stroke


# --- A: one function ---------------------------------------------------------


def render(*layers, background=None, width=800):
    return _svg([_layer(x) for x in layers], background, width)


# --- B: mutable Map, add then export -----------------------------------------


class MapB:
    def __init__(self, *, background=None, width=800):
        self.background, self.width, self.layers = background, width, []

    def add(self, data, **style):
        self.layers.append(Layer(data, **style))

    def to_svg(self):
        return _svg([_layer(x) for x in self.layers], self.background, self.width)

    _repr_svg_ = to_svg


# --- C: declarative value, everything in the constructor ---------------------


@dataclass(frozen=True)
class MapC:
    layers: tuple
    background: Background | None = None
    width: int = 800

    def to_svg(self):
        return _svg([_layer(x) for x in self.layers], self.background, self.width)

    _repr_svg_ = to_svg


# --- D: immutable chain ------------------------------------------------------


@dataclass(frozen=True)
class MapD:
    background: Background | None = None
    width: int = 800
    layers: tuple = ()

    def add(self, data, **style):
        return replace(self, layers=(*self.layers, Layer(data, **style)))

    def to_svg(self):
        return _svg([_layer(x) for x in self.layers], self.background, self.width)

    _repr_svg_ = to_svg


# --- the snippets ------------------------------------------------------------

STYLES = {
    "A: one function": (
        {"render": render},
        "Smallest surface. Returns a str, so a notebook shows text, not a picture.",
    ),
    "B: add to a Map": (
        {"Map": MapB},
        "Familiar (folium, matplotlib). Mutable, so deriving a variant needs care.",
    ),
    "C: describe a Map": (
        {"Map": MapC},
        "A Map is a value matching the glossary. More brackets; conditional Layers "
        "mean building a list first.",
    ),
    "D: chain": (
        {"Map": MapD},
        "A value that reads top to bottom. Forgetting to reassign after add() "
        "silently drops the Layer.",
    ),
}

SCENARIOS = {
    "1. Just draw my data": [
        "svg = render(countries)",
        """\
m = Map()
m.add(countries)
svg = m.to_svg()""",
        "svg = Map([countries]).to_svg()",
        "svg = Map().add(countries).to_svg()",
    ],
    "2. Background, three Layers, size": [
        """\
svg = render(
    countries,
    Layer(route, stroke="#e33"),
    Layer(cities, fill="#fc0"),
    background=Background("bluemarble.jpg"),
    width=1200,
)""",
        """\
m = Map(
    background=Background("bluemarble.jpg"),
    width=1200,
)
m.add(countries)
m.add(route, stroke="#e33")
m.add(cities, fill="#fc0")
svg = m.to_svg()""",
        """\
svg = Map(
    layers=[
        countries,
        Layer(route, stroke="#e33"),
        Layer(cities, fill="#fc0"),
    ],
    background=Background("bluemarble.jpg"),
    width=1200,
).to_svg()""",
        """\
svg = (
    Map(background=Background("bluemarble.jpg"), width=1200)
    .add(countries)
    .add(route, stroke="#e33")
    .add(cities, fill="#fc0")
    .to_svg()
)""",
    ],
    "3. A Layer only sometimes": [
        """\
layers = [countries]
if show_route:
    layers.append(Layer(route, stroke="#e33"))
svg = render(*layers)""",
        """\
m = Map()
m.add(countries)
if show_route:
    m.add(route, stroke="#e33")
svg = m.to_svg()""",
        """\
layers = [countries]
if show_route:
    layers.append(Layer(route, stroke="#e33"))
svg = Map(layers).to_svg()""",
        """\
m = Map().add(countries)
if show_route:
    m = m.add(route, stroke="#e33")
svg = m.to_svg()""",
    ],
    "4. One base, two Maps": [
        """\
base = [countries]
plain = render(*base)
svg = render(*base, Layer(cities, fill="#fc0"))""",
        """\
def base():
    m = Map()
    m.add(countries)
    return m

plain = base().to_svg()
m = base()
m.add(cities, fill="#fc0")
svg = m.to_svg()""",
        """\
base = [countries]
plain = Map(base).to_svg()
svg = Map([*base, Layer(cities, fill="#fc0")]).to_svg()""",
        """\
base = Map().add(countries)
plain = base.to_svg()
svg = base.add(cities, fill="#fc0").to_svg()""",
    ],
}


def _square(w, s, e, n):
    ring = [(w, s), (e, s), (e, n), (w, n), (w, s)]
    return {"type": "Polygon", "coordinates": [ring]}


DATA = {
    "countries": {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "properties": {}, "geometry": g}
            for g in (
                _square(-9, 37, 3, 49),
                _square(5, 46, 17, 55),
                _square(-6, 50, 2, 59),
            )
        ],
    },
    "route": {
        "type": "LineString",
        "coordinates": [(-0.1, 51.5), (2.3, 48.9), (13.4, 52.5), (24, 60)],
    },
    "cities": [
        {"type": "Point", "coordinates": c}
        for c in ((-0.1, 51.5), (2.3, 48.9), (13.4, 52.5))
    ],
    "show_route": True,
}


def main():
    head = "".join(
        f"<th>{escape(name)}<p>{escape(note)}</p></th>"
        for name, (_, note) in STYLES.items()
    )
    rows = []
    for title, snippets in SCENARIOS.items():
        cells, outputs = [], set()
        for (api, _), code in zip(STYLES.values(), snippets, strict=True):
            scope = {**DATA, **api, "Layer": Layer, "Background": Background}
            exec(code, scope)  # noqa: S102  # our own snippets
            outputs.add(scope["svg"])
            cells.append(f"<td><pre>{escape(code)}</pre></td>")
        assert len(outputs) == 1, f"styles disagree in {title}"  # noqa: S101
        picture = outputs.pop().replace('width="1200"', 'width="800"', 1)
        rows.append(
            f'<tr><td colspan="4"><h2>{escape(title)}</h2>'
            f'<div class="out">{picture}</div></td></tr><tr>{"".join(cells)}</tr>'
        )
    page = f"""<!doctype html><meta charset="utf-8">
<title>PROTOTYPE: call styles</title>
<style>
body{{font:15px system-ui;margin:24px}}
table{{border-collapse:collapse;width:100%;table-layout:fixed}}
th,td{{vertical-align:top;text-align:left;padding:8px;border-right:1px solid #ddd}}
th{{position:sticky;top:0;background:#fff}} th p{{font-weight:400;color:#555}}
pre{{background:#f5f5f5;padding:10px;overflow:auto;font-size:13px}}
.out svg{{width:280px;height:auto;border:1px solid #ccc}}
</style>
<h1>PROTOTYPE: what does the calling code look like?</h1>
<table><tr>{head}</tr>{"".join(rows)}</table>"""
    out = HERE / "call_styles.html"
    out.write_text(page, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
