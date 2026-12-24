"""Inclusion tags for the chart components in templates/components/charts/.

This module is the chart palette: a color key from the data layer becomes a
pair of Tailwind classes here (an SVG fill, and a background for legend
swatches). NDR entries come from valuation_extras so the risk ramp has one
source, in two tiers: `ndr-<level>` for categorías and the final score, and the
deeper `dom-<level>` for dominios. Classes are spelled out in full so Tailwind's scan of templatetags/
compiles them.

Each color key also has a hex, emitted as the mark's SVG `fill` attribute. On
screen the class wins (CSS beats presentation attributes); WeasyPrint draws
inline SVG without the page's stylesheets, so the PDF report paints from the
attribute. Risk levels and Guía I are fixed colors with a fixed hex (`_HEX`).
Series that are not a level (sex, age) and the empty baseline follow the
palette: their classes name palette tokens, and their hex is that token's value
in static/css/main.css (`_PALETTE_TOKENS`, read through `brand.palette_hex`).
"""

from dataclasses import asdict

from django import template

from apps.core import charts
from apps.core.brand import palette_hex
from apps.core.templatetags.valuation_extras import ndr_bar, ndr_fill
from apps.nom035 import constants as c

register = template.Library()

_COLORS = {
    **{f"ndr-{level}": (ndr_fill(level), ndr_bar(level)) for level in c.NDR_ORDER},
    **{
        f"dom-{level}": (ndr_fill(level, "dominio"), ndr_bar(level, "dominio"))
        for level in c.NDR_ORDER
    },
    "sex-female": ("fill-series-1", "bg-series-1"),
    "sex-male": ("fill-series-2", "bg-series-2"),
    "age": ("fill-series-1", "bg-series-1"),
    "none": ("fill-neutral-300", "bg-neutral-300"),
    "guia1-none": ("fill-neutral-300", "bg-neutral-300"),
    "guia1-event": ("fill-[#CA9429]", "bg-[#CA9429]"),
}
_FALLBACK = ("fill-neutral-300", "bg-neutral-300")
_FALLBACK_TOKEN = "neutral-300"

# Keys whose hex is a palette token's value.
_PALETTE_TOKENS = {
    "sex-female": "series-1",
    "sex-male": "series-2",
    "age": "series-1",
    "none": "neutral-300",
    "guia1-none": "neutral-300",
}

_HEX = {
    "ndr-nulo": "#D1D5DB",
    "ndr-bajo": "#22C55E",
    "ndr-medio": "#F59E0B",
    "ndr-alto": "#F97316",
    "ndr-muy_alto": "#EF4444",
    "dom-nulo": "#9CA3AF",
    "dom-bajo": "#4A8039",
    "dom-medio": "#CA9429",
    "dom-alto": "#B5531F",
    "dom-muy_alto": "#7A1010",
    "guia1-event": "#CA9429",
}

UNITS = {
    "cuestionario": ("cuestionario", "cuestionarios"),
    "persona": ("persona", "personas"),
}


@register.filter
def swatch(color_key) -> str:
    """The background class of a chart color key, for a legend swatch or a bar."""
    return _COLORS.get(color_key, _FALLBACK)[1]


def _paint(mark) -> dict:
    fill, swatch = _COLORS.get(mark.color, _FALLBACK)
    hex_ = (
        _HEX.get(mark.color)
        or palette_hex()[_PALETTE_TOKENS.get(mark.color, _FALLBACK_TOKEN)]
    )
    return {**asdict(mark), "fill": fill, "swatch": swatch, "hex": hex_}


@register.inclusion_tag("components/charts/stacked_bar.html")
def stacked_bar(items, unit="cuestionario", label=""):
    segments = [_paint(s) for s in charts.stacked_segments(items, UNITS[unit])]
    return {
        "segments": segments,
        "aria_label": label or "; ".join(s["description"] for s in segments),
    }


def _ink(hex_: str) -> str:
    """Text color that reads on `hex_`: near-black on a light fill, white on a dark one."""
    r, g, b = (int(hex_[i : i + 2], 16) for i in (1, 3, 5))
    return "#111827" if (0.299 * r + 0.587 * g + 0.114 * b) > 140 else "#FFFFFF"


# A segment narrower than this prints its percent below the bar, not inside it.
_LABEL_INSIDE_MIN = 12


def _stack_colliding(segments) -> None:
    """Drop a label below the bar to a second line when it would print over its
    neighbour's. The label nearer the middle keeps the first line, so no tick
    crosses its text."""
    for anchor in ("start", "end"):
        side = [s for s in segments if not s["inside"] and s["anchor"] == anchor]
        side.sort(key=lambda s: s["edge"], reverse=anchor == "start")
        for inner, outer in zip(side, side[1:]):
            close = abs(outer["edge"] - inner["edge"]) < _LABEL_INSIDE_MIN
            outer["row"] = 1 if close and not inner["row"] else 0


@register.inclusion_tag("components/charts/split_bar.html")
def split_bar(items, unit="cuestionario", dagger="", label=""):
    """A bar of one whole split into a few named parts, each printing its percent
    (inside the segment, or just below when it is too narrow), a 0 / 50 / 100 %
    scale, and a key giving each part's percent and count. `dagger` is the key of
    the part whose label carries a † that a footnote below the chart explains."""
    items = list(items)
    percents = (
        charts.largest_remainder([i.value for i in items])
        if any(i.value for i in items)
        else [0] * len(items)
    )
    # Every part is in the key, a part with nobody in it included.
    key = [
        {
            "label": i.label,
            "value": i.value,
            "percent": p,
            "swatch": _COLORS.get(i.color, _FALLBACK)[1],
            "dagger": bool(dagger) and i.key == dagger,
        }
        for i, p in zip(items, percents)
    ]
    segments = []
    for seg in (_paint(s) for s in charts.stacked_segments(items, UNITS[unit])):
        inside = seg["percent"] >= _LABEL_INSIDE_MIN
        left = seg["x"] + seg["width"] / 2 < 50
        segments.append(
            {
                **seg,
                "ink": _ink(seg["hex"]),
                "inside": inside,
                "center": round(seg["x"] + seg["width"] / 2, 3),
                "edge": seg["x"] if left else round(seg["x"] + seg["width"], 3),
                "anchor": "start" if left else "end",
                "row": 0,
            }
        )
    _stack_colliding(segments)
    return {
        "segments": segments,
        "key": key,
        "outside": any(not s["inside"] for s in segments),
        "stacked": any(s["row"] for s in segments),
        "aria_label": label or "; ".join(s["description"] for s in segments),
    }


@register.inclusion_tag("components/charts/column_chart.html")
def column_chart(items, unit="persona", label=""):
    cols = [_paint(col) for col in charts.columns(items, UNITS[unit])]
    return {
        "cols": cols,
        "aria_label": label or "; ".join(col["description"] for col in cols),
    }


@register.inclusion_tag("components/charts/range_strip.html")
def range_strip(bands, scale_max, points, label=""):
    strip = charts.range_strip(bands, scale_max, points)
    if strip is None:
        return {"strip": None}
    return {
        "strip": {
            "bands": [_paint(b) for b in strip.bands],
            "markers": [asdict(m) for m in strip.markers],
            "ticks": [asdict(t) for t in strip.ticks],
        },
        "aria_label": label
        or "; ".join(
            [m.description for m in strip.markers]
            + [b.description for b in strip.bands]
        ),
    }


@register.inclusion_tag("components/charts/level_columns.html")
def level_columns(items, unit="cuestionario", size="md", label=""):
    """One column per item on a fixed 0–100 % scale, each with its percent and count.

    `size` is the plot height: "sm", "md" or "lg". Every size draws gridlines at
    0, 50 and 100 %; "md" and "lg" also label them on a scale at the left.
    """
    singular, plural = UNITS[unit]
    cols = [
        {**_paint(col), "unit": singular if col.value == 1 else plural}
        for col in charts.level_columns(items, UNITS[unit])
    ]
    return {
        "cols": cols,
        "size": size,
        "scale": size != "sm",
        "aria_label": label or "; ".join(col["description"] for col in cols),
    }
