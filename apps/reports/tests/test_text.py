import pytest

from apps.core.charts import largest_remainder
from apps.nom035 import _nom035_scoring as cfg
from apps.nom035 import constants as c
from apps.nom035.results import DistributionRow
from apps.reports import text
from apps.reports.content import RECOMMENDATIONS
from apps.reports.snapshot import build_report_data

NB = " "


def row(key, counts, children=()):
    full = {lvl: 0 for lvl in c.NDR_ORDER} | counts
    return DistributionRow(
        key=key,
        label=cfg.group_label(key),
        n=sum(full.values()),
        counts=tuple((lvl, full[lvl]) for lvl in c.NDR_ORDER),
        children=tuple(children),
    )


def test_final_sentence():
    r = row(
        "final",
        {
            c.NDR_NULO: 120,
            c.NDR_BAJO: 70,
            c.NDR_MEDIO: 35,
            c.NDR_ALTO: 20,
            c.NDR_MUY_ALTO: 5,
        },
    )
    assert text.final_sentence(r) == (
        f"De los 250 trabajadores evaluados, el 48{NB}% presentó niveles de riesgo "
        f"Nulo, 28{NB}% Bajo, 14{NB}% Medio, y el restante 10{NB}% Alto o Muy alto."
    )


def test_final_sentence_one_person():
    sentence = text.final_sentence(row("final", {c.NDR_BAJO: 1}))
    assert sentence.startswith(f"De 1 trabajador evaluado, el 0{NB}%")
    assert f"100{NB}% Bajo" in sentence


def test_categoria_finding_single_leader():
    rows = [
        row(cfg.CAT_AMBIENTE, {c.NDR_NULO: 9, c.NDR_ALTO: 1}),
        row(cfg.CAT_LIDERAZGO, {c.NDR_NULO: 6, c.NDR_ALTO: 2, c.NDR_MUY_ALTO: 2}),
    ]
    assert text.categoria_finding(rows) == (
        "La categoría con mayor proporción de trabajadores en niveles Alto o "
        f"Muy alto es Liderazgo y relaciones en el trabajo (40{NB}%)."
    )


def test_categoria_finding_tie_lists_each_leader():
    rows = [
        row(cfg.CAT_AMBIENTE, {c.NDR_NULO: 3, c.NDR_ALTO: 1}),
        row(cfg.CAT_TIEMPO, {c.NDR_NULO: 6, c.NDR_MUY_ALTO: 2}),
    ]
    sentence = text.categoria_finding(rows)
    assert sentence.startswith("Las categorías con mayor proporción")
    assert f"son: {rows[0].label} (25{NB}%) y {rows[1].label} (25{NB}%)." in sentence


def test_categoria_finding_tie_with_different_displayed_shares():
    # Both are exactly 25 %. A (n=8: 3 Nulo, 3 Bajo, 1 Alto, 1 Muy alto) has raw
    # 37.5/37.5/12.5/12.5, floors 37/37/12/12, two spare points go to the first
    # two .5 remainders (Nulo, Bajo) -> Alto + Muy alto = 24. B (n=4: 3 Nulo,
    # 1 Alto) is 75/25 -> 25. Each row prints its own share, as its chart does.
    a = row(
        cfg.CAT_AMBIENTE,
        {c.NDR_NULO: 3, c.NDR_BAJO: 3, c.NDR_ALTO: 1, c.NDR_MUY_ALTO: 1},
    )
    b = row(cfg.CAT_TIEMPO, {c.NDR_NULO: 3, c.NDR_ALTO: 1})
    sentence = text.categoria_finding([a, b])
    assert f"{a.label} (24{NB}%) y {b.label} (25{NB}%)." in sentence


def test_categoria_finding_none():
    rows = [row(cfg.CAT_AMBIENTE, {c.NDR_NULO: 3, c.NDR_MEDIO: 2})]
    assert text.categoria_finding(rows) == (
        "Ninguna categoría tiene trabajadores en niveles Alto o Muy alto."
    )


def test_dominio_finding_top_three_skipping_zero():
    rows = [
        row(cfg.DOM_CARGA, {c.NDR_NULO: 6, c.NDR_ALTO: 4}),
        row(cfg.DOM_LIDERAZGO, {c.NDR_NULO: 5, c.NDR_MUY_ALTO: 5}),
        row(cfg.DOM_JORNADA, {c.NDR_NULO: 9, c.NDR_ALTO: 1}),
        row(cfg.DOM_VIOLENCIA, {c.NDR_NULO: 8, c.NDR_ALTO: 2}),
        row(cfg.DOM_CONTROL, {c.NDR_NULO: 10}),
    ]
    assert text.dominio_finding(rows) == (
        "Los dominios con mayor proporción de trabajadores en niveles Alto o "
        f"Muy alto son: Liderazgo (50{NB}%), Carga de trabajo (40{NB}%) y "
        f"Violencia (20{NB}%)."
    )


def test_dominio_finding_tie_at_cutoff_included():
    rows = [
        row(cfg.DOM_CARGA, {c.NDR_NULO: 1, c.NDR_ALTO: 1}),
        row(cfg.DOM_LIDERAZGO, {c.NDR_NULO: 1, c.NDR_ALTO: 1}),
        row(cfg.DOM_JORNADA, {c.NDR_NULO: 1, c.NDR_ALTO: 1}),
        row(cfg.DOM_VIOLENCIA, {c.NDR_NULO: 1, c.NDR_ALTO: 1}),
    ]
    assert text.dominio_finding(rows).count(f"(50{NB}%)") == 4


def test_dominio_finding_joins_with_e_before_an_i():
    rows = [
        row(cfg.DOM_CARGA, {c.NDR_ALTO: 1}),
        row(cfg.DOM_INTERFERENCIA, {c.NDR_NULO: 1, c.NDR_ALTO: 1}),
    ]
    assert f"(100{NB}%) e Interferencia" in text.dominio_finding(rows)


def test_dominio_finding_single_and_none():
    one = [
        row(cfg.DOM_CARGA, {c.NDR_NULO: 3, c.NDR_ALTO: 1}),
        row(cfg.DOM_JORNADA, {c.NDR_NULO: 4}),
    ]
    assert text.dominio_finding(one) == (
        "El dominio con mayor proporción de trabajadores en niveles Alto o "
        f"Muy alto es Carga de trabajo (25{NB}%)."
    )
    assert text.dominio_finding([row(cfg.DOM_JORNADA, {c.NDR_NULO: 4})]) == (
        "Ningún dominio tiene trabajadores en niveles Alto o Muy alto."
    )


@pytest.mark.django_db
def test_levels_present_and_criteria(scored_assignment):
    data = build_report_data(scored_assignment)
    assert text.levels_present(data) == [
        c.NDR_NULO,
        c.NDR_BAJO,
        c.NDR_ALTO,
        c.NDR_MUY_ALTO,
    ]
    levels = [lvl for lvl, _label, _text in text.action_criteria(data)]
    assert levels == text.levels_present(data)


@pytest.mark.django_db
def test_recommendation_is_the_highest_level_reached(scored_assignment):
    data = build_report_data(scored_assignment)
    dominios = {
        dom.key: dom for cat in data.categoria_distribution for dom in cat.children
    }
    condiciones = text.recommendation(dominios[cfg.DOM_CONDICIONES])
    assert condiciones.level == c.NDR_ALTO  # 45 % Bajo, 55 % Alto
    assert condiciones.text == RECOMMENDATIONS[cfg.DOM_CONDICIONES][c.NDR_ALTO]
    assert text.recommendation(dominios[cfg.DOM_LIDERAZGO]).level == c.NDR_MUY_ALTO


def test_recommendation_skips_lower_recommended_levels():
    r = row(
        cfg.DOM_CARGA,
        {c.NDR_BAJO: 1, c.NDR_MEDIO: 1, c.NDR_ALTO: 1, c.NDR_MUY_ALTO: 1},
    )
    rec = text.recommendation(r)
    assert rec.level == c.NDR_MUY_ALTO
    assert rec.text == RECOMMENDATIONS[cfg.DOM_CARGA][c.NDR_MUY_ALTO]


def test_no_recommendation_below_medio():
    r = row(cfg.DOM_CARGA, {c.NDR_NULO: 2, c.NDR_BAJO: 1})
    assert text.recommendation(r) is None
    assert text.recommendation_list([r]) == []


def test_recommendation_list_has_one_entry_per_dominio():
    a = row(cfg.DOM_CARGA, {c.NDR_MEDIO: 1, c.NDR_ALTO: 1})
    b = row(cfg.DOM_CONDICIONES, {c.NDR_MEDIO: 2})
    listed = text.recommendation_list([a, b])
    assert [label for label, _r in listed] == [a.label, b.label]
    assert [r.level for _l, r in listed] == [c.NDR_ALTO, c.NDR_MEDIO]


def test_method_reference_names_the_subsection_and_section_number():
    assert text.method_reference("Calificación final del cuestionario", "11") == (
        "Los rangos que determinan cada nivel de riesgo se detallan en "
        "«Calificación final del cuestionario», sección 11 (Método utilizado)."
    )


def test_dominio_finding_share_is_the_sum_of_largest_remainder_percents():
    # n=3, 1 Alto + 1 Muy alto + 1 Nulo: raw 33.33 each, floors 33/33/33, the one
    # spare point goes to Nulo (first index) -> Alto 33 + Muy alto 33 = 66, not 67.
    r = row(cfg.DOM_CARGA, {c.NDR_NULO: 1, c.NDR_ALTO: 1, c.NDR_MUY_ALTO: 1})
    pct = dict(zip(c.NDR_ORDER, largest_remainder([n for _l, n in r.counts])))
    assert pct[c.NDR_ALTO] + pct[c.NDR_MUY_ALTO] == 66
    assert f"{r.label} (66{NB}%)" in text.dominio_finding([r])


def test_guia1_lead_counts_everyone_who_lived_an_ats():
    from apps.nom035.results import Guia1

    assert text.guia1_lead(Guia1(none=3, event=1, positive=1)) == (
        "Del total de encuestas aplicadas, 2 casos fueron positivos para "
        f"Acontecimiento Traumático Severo, lo que representa el 40{NB}%."
    )
    assert text.guia1_lead(Guia1(none=3, event=0, positive=1)).startswith(
        "Del total de encuestas aplicadas, 1 caso fue positivo para"
    )


def test_guia1_shares_follow_the_chart_rounding():
    from apps.nom035.results import Guia1

    g = Guia1(none=1, event=1, positive=1)
    assert text.guia1_shares(g) == (f"33{NB}%", f"67{NB}%")
    assert text.guia1_lead(g).endswith(f"el 67{NB}%.")


def test_guia1_referral_counts_the_people_referred():
    from apps.nom035.results import Guia1

    assert text.guia1_referral(Guia1(none=3, event=1, positive=1)) == (
        "1 persona debe ser canalizada para recibir valoración clínica."
    )
    assert text.guia1_referral(Guia1(none=3, event=1, positive=2)) == (
        "2 personas deben ser canalizadas para recibir valoración clínica."
    )


def test_elevated_categorias_pairs_each_categoria_with_its_level():
    from apps.nom035.results import ParticipationRow

    row = ParticipationRow(
        area_id=1,
        label="A",
        registered=1,
        responded=1,
        participation=100,
        counts=(),
        suppressed=False,
        elevated_categorias=(("Ambiente", c.NDR_ALTO), ("Liderazgo", c.NDR_MEDIO)),
    )
    assert text.elevated_categorias(row) == [
        ("Ambiente", c.NDR_ALTO, "Alto"),
        ("Liderazgo", c.NDR_MEDIO, "Medio"),
    ]
