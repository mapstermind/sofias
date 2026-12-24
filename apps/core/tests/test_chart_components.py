import re
from dataclasses import dataclass

import pytest
from django.template import Context, Template
from django.test import override_settings


@dataclass
class Item:
    key: str
    label: str
    value: int
    color: str


def _render(source, **context):
    return Template("{% load charts %}" + source).render(Context(context))


def test_stacked_bar_renders_segments_with_fill_and_no_focusable_marks():
    html = _render(
        "{% stacked_bar items label='Distribución' %}",
        items=[
            Item("bajo", "Bajo", 1, "ndr-bajo"),
            Item("alto", "Alto", 3, "ndr-alto"),
        ],
    )
    assert 'aria-label="Distribución"' in html
    assert "fill-orange-500" in html
    assert "tabindex" not in html and "data-tooltip" not in html
    assert 'x="25.0%"' in html
    assert "<title>" not in html


@override_settings(USE_THOUSAND_SEPARATOR=True)
def test_svg_numbers_never_localized():
    html = _render(
        "{% stacked_bar items %}",
        items=[Item("a", "A", 1, "none"), Item("b", "B", 2, "none")],
    )
    assert 'width="33.333%"' in html


def test_column_chart_labels_every_column():
    html = _render(
        "{% column_chart items %}",
        items=[Item("15-19", "15–19", 2, "age"), Item("none", "Sin dato", 0, "none")],
    )
    assert "15–19" in html and "Sin dato" in html
    assert "fill-series-1" in html
    assert 'aria-label="15–19 · 2 personas; Sin dato · 0 personas"' in html
    assert "tabindex" not in html


def test_range_strip_renders_bands_and_labelled_markers():
    html = _render(
        "{% range_strip bands 200 points %}",
        bands=[(100, "ndr-nulo", "Nulo"), (float("inf"), "ndr-muy_alto", "Muy alto")],
        points=[("mean", "Prom.", 84.3)],
    )
    assert "Prom. 84.3" in html
    assert "fill-red-500" in html
    assert ">100<" in html and ">200<" in html  # boundary and end ticks
    assert 'aria-label="Prom.: 84.3 · Nulo; Nulo: 0 a 100; Muy alto: 100 a 200"' in html
    assert "tabindex" not in html


def test_level_columns_render_every_level_with_percent_and_count():
    html = _render(
        "{% level_columns items %}",
        items=[
            Item("bajo", "Bajo", 1, "ndr-bajo"),
            Item("medio", "Medio", 0, "ndr-medio"),
            Item("alto", "Alto", 3, "ndr-alto"),
        ],
    )
    assert "repeat(3, minmax(0, 1fr))" in html
    assert html.count('class="fill-neutral-300"') == 3  # a baseline for every slot
    assert html.count('rx="2"') == 2  # no bar for the empty level
    assert 'height="75.0%"' in html and "fill-orange-500" in html
    assert ">Medio<" in html and "0 %" in html
    assert '<span class="sr-only"> cuestionario</span>' in html
    assert '<span class="sr-only"> cuestionarios</span>' in html
    assert "h-28" in html
    assert "tabindex" not in html and "data-tooltip" not in html


def _scale(html):
    return (
        html.split("data-chart-scale")[1].split("</div>")[0]
        if "data-chart-scale" in html
        else ""
    )


def test_level_columns_scale_and_heights_by_size():
    items = [Item("bajo", "Bajo", 1, "ndr-bajo")]
    for size, height in (("lg", "h-40"), ("md", "h-28")):
        html = _render(f"{{% level_columns items size='{size}' %}}", items=items)
        assert height in html
        labels = _scale(html)
        assert labels.index(">100 %<") < labels.index(">50 %<") < labels.index(">0 %<")
        assert 'aria-hidden="true"' in html.split("data-chart-scale")[0][-80:] + labels
    small = _render("{% level_columns items size='sm' %}", items=items)
    assert "h-18" in small
    assert "data-chart-scale" not in small


def test_level_columns_draw_gridlines_at_0_50_and_100():
    html = _render(
        "{% level_columns items size='sm' %}", items=[Item("a", "A", 1, "ndr-bajo")]
    )
    for y in ('y1="0"', 'y1="50%"'):
        assert y in html, y


def test_unknown_color_key_falls_back_to_neutral():
    html = _render("{% stacked_bar items %}", items=[Item("a", "A", 1, "mystery")])
    assert "fill-neutral-300" in html


def test_marks_carry_their_color_as_a_fill_attribute():
    """Renderers that skip CSS (WeasyPrint's SVG) still paint each mark."""
    html = _render(
        "{% stacked_bar items %}{% column_chart ages %}",
        items=[Item("alto", "Alto", 3, "ndr-alto"), Item("x", "X", 1, "sex-female")],
        ages=[Item("15-19", "15–19", 2, "age")],
    )
    assert 'class="fill-orange-500 stroke-white" fill="#F97316"' in html
    assert 'class="fill-series-1 stroke-white" fill="#47546C"' in html
    assert 'fill="#47546C"' in html


def test_palette_series_carry_the_palette_hex():
    """The class paints on screen; the hex, which the PDF reads, comes from the palette."""
    html = _render(
        "{% stacked_bar items %}",
        items=[
            Item("m", "Mujeres", 3, "sex-female"),
            Item("h", "Hombres", 1, "sex-male"),
        ],
    )
    assert 'class="fill-series-1 stroke-white" fill="#47546C"' in html
    assert 'class="fill-series-2 stroke-white" fill="#7787A2"' in html


def test_every_color_key_has_a_hex():
    from apps.core.brand import palette_hex
    from apps.core.templatetags.charts import _COLORS, _HEX, _PALETTE_TOKENS

    assert not _HEX.keys() & _PALETTE_TOKENS.keys()
    assert _HEX.keys() | _PALETTE_TOKENS.keys() == _COLORS.keys()
    tokens = palette_hex()
    for key, token in _PALETTE_TOKENS.items():
        assert tokens[token].startswith("#"), key


def test_dominio_keys_have_classes_and_hexes():
    from apps.core.templatetags.charts import _COLORS, _HEX

    expected = {
        "nulo": "#9CA3AF",
        "bajo": "#4A8039",
        "medio": "#CA9429",
        "alto": "#B5531F",
        "muy_alto": "#7A1010",
    }
    for level, hex_ in expected.items():
        assert _COLORS[f"dom-{level}"] == (f"fill-[{hex_}]", f"bg-[{hex_}]")
        assert _HEX[f"dom-{level}"] == hex_


def test_guia1_takes_the_risk_ramp_colors():
    """A traumatic event reads in the same family as the risk levels."""
    from apps.core.templatetags.charts import _COLORS, _HEX

    assert _HEX["guia1-event"] == "#CA9429"
    assert _COLORS["guia1-event"] == ("fill-[#CA9429]", "bg-[#CA9429]")


def _split(*values):
    items = [Item(f"k{i}", f"Parte {i}", v, "none") for i, v in enumerate(values)]
    return _render('{% split_bar items dagger="k1" %}', items=items)


def _outside_labels(html):
    """{percent text: baseline y} for the labels printed below the bar."""
    return re.findall(r'<text x="[\d.]+%" y="(\d+)" text-anchor="(start|end)"', html)


@pytest.mark.parametrize("values", [(98, 1, 1), (1, 1, 98)])
def test_split_bar_stacks_neighbouring_small_labels_on_two_lines(values):
    labels = _outside_labels(_split(*values))
    assert len(labels) == 2
    assert len({y for y, _anchor in labels}) == 2


@pytest.mark.parametrize("values", [(95, 5), (1, 98, 1)])
def test_split_bar_keeps_labels_that_do_not_collide_on_one_line(values):
    assert {y for y, _anchor in _outside_labels(_split(*values))} == {"17"}


def test_split_bar_prints_wide_parts_inside_with_the_dagger_in_the_key():
    html = _split(60, 40, 0)
    assert _outside_labels(html) == []
    assert 'text-anchor="middle"' in html
    assert html.count("†") == 1
    assert "Parte 2" in html  # an empty part stays in the key


def test_split_bar_percents_sum_to_100():
    html = _split(1, 1, 1)
    assert [int(p) for p in re.findall(r">(\d+) %</text>", html)] == [34, 33, 33]


def test_split_bar_with_nobody_draws_an_empty_bar():
    html = _split(0, 0)
    assert "<svg" not in html and "<li" not in html
