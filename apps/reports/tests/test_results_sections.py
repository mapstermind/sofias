import pytest
from django.template.loader import render_to_string

from apps.nom035 import _nom035_scoring as cfg
from apps.nom035 import constants as c
from apps.reports.content import RECOMMENDATIONS
from apps.reports.models import Report
from apps.reports.sections import context_for, render_sections

pytestmark = pytest.mark.django_db
SMALL_GROUP_NOTICE = "Grupo demasiado pequeño"


def _html(report):
    ctx = context_for(report)
    return render_to_string(
        "reports/_document.html", {"sections": render_sections(ctx), "ctx": ctx}
    )


def test_results_use_the_dashboard_charts(scored_assignment):
    html = _html(Report(assignment=scored_assignment))
    assert html.count("<svg") >= 10
    assert "De los 12 trabajadores evaluados" in html
    assert "La categoría con mayor proporción" in html
    assert "Los dominios con mayor proporción" in html or "El dominio con mayor" in html


def test_categoria_and_dominio_results_read_as_body_sentences(scored_assignment):
    html = _html(Report(assignment=scored_assignment))
    for key, opening in (
        ("resultadoscategoria", '<p class="report-prose">La categoría'),
        ("resultadosdominio", '<p class="report-prose">'),
    ):
        section = _slice(html, key)
        assert opening in section
        assert "con mayor proporción de trabajadores" in section
    assert "report-finding" not in html


def test_the_final_result_reads_as_one_body_sentence(scored_assignment):
    final = _slice(_html(Report(assignment=scored_assignment)), "resultadosfinal")
    assert '<p class="report-prose">De los 12 trabajadores evaluados, el ' in final
    assert "report-finding" not in final


def test_participation_lists_only_who_responded_per_area(scored_assignment):
    section = _slice(
        _html(Report(assignment=scored_assignment)), "resultadosparticipacion"
    )
    assert "<table" in section
    assert ">Respondieron</th>" in section
    body = section.split("<tbody>")[1]
    assert body.count("<tr>") == 3  # Operaciones, Ventas, Sin área
    for label, n in (("Operaciones", 6), ("Ventas", 5), ("Sin área", 1)):
        assert f'<th scope="row">{label}</th>' in body
        assert f">{n}</td>" in body
    for absent in ("<svg", "report-swatch", "report-legend", "Registrados:"):
        assert absent not in section, absent


def test_per_area_results_list_only_areas_at_medio_or_above(scored_assignment):
    section = _slice(_html(Report(assignment=scored_assignment)), "resultadosarea")
    # Operaciones is Alto; Ventas (Bajo) and Sin área (Nulo) are left out.
    rows = section.split("report-legend")[0].split('class="report-area-row"')[1:]
    assert len(rows) == 1
    assert "Operaciones" in rows[0]
    assert "Ventas" not in section and "Sin área" not in section
    assert "<svg" in rows[0]  # the stacked bar of the calificación final
    assert rows[0].count("report-swatch--") == 5
    assert 'class="report-area-risk"' in rows[0]
    assert "respondi" not in section
    assert "Calificación final, en Alto o Muy alto a la derecha." in section
    assert (
        "Solo se listan las áreas en las que al menos una persona obtuvo un nivel "
        "de riesgo Medio, Alto o Muy alto."
    ) in section
    assert 'class="report-legend"' in section
    assert "report-group-label" not in section  # no per-área categoría charts


def test_per_area_results_empty_state(company, nom035_survey, make_area):
    from apps.nom035.tests.factories import make_assignment, make_score

    assignment = make_assignment(company, nom035_survey)
    make_score(assignment, final_ndr=c.NDR_BAJO)
    section = _slice(_html(Report(assignment=assignment)), "resultadosarea")
    assert "Ninguna área presenta niveles de riesgo Medio, Alto o Muy alto." in section
    assert "report-area-row" not in section


def test_dominios_are_always_expanded(scored_assignment):
    html = _html(Report(assignment=scored_assignment))
    assert "<details" not in html
    assert "Condiciones en el ambiente de trabajo" in html


def test_the_report_prints_no_statistics(scored_assignment):
    html = _html(Report(assignment=scored_assignment))
    for absent in (
        "report-stats",
        "Mediana",
        "Prom.",
        "Máx. posible",
        "Calificación</p>",
    ):
        assert absent not in html, absent


def test_the_report_has_no_dimension_section(scored_assignment):
    html = _html(Report(assignment=scored_assignment))
    assert 'id="sec-resultadosdimension"' not in html
    assert "Resultados por dimensión" not in html
    assert "Sin umbral oficial" not in html


def _slice(html, key):
    return html.split(f'id="sec-{key}"')[1].split("</section>")[0]


def test_empty_assignment_shows_empty_states(company, nom035_survey):
    from apps.nom035.tests.factories import make_assignment

    html = _html(Report(assignment=make_assignment(company, nom035_survey)))
    assert "Aún no hay cuestionarios valorados" in html
    assert "<svg" not in html


def _blocks(section, css_class):
    return section.split(f'class="{css_class}')[1:]


def test_a_categoria_block_names_its_categoria_once(scored_assignment):
    html = _html(Report(assignment=scored_assignment))
    section = _slice(html, "resultadoscategoria")
    blocks = _blocks(section, 'report-group"')
    assert blocks
    for block in blocks:
        label = block.split('<h4 class="report-h4">')[1].split("</h4>")[0]
        assert block.count(label) == 1, label
        assert "Distribución por nivel" in block


def test_a_dominio_block_opens_with_its_recommendations(scored_assignment):
    html = _html(Report(assignment=scored_assignment))
    section = _slice(html, "resultadosdominio")
    blocks = _blocks(section, "report-group report-group--nested")
    by_label = {
        b.split('<p class="report-group-label">')[1].split("</p>")[0]: b for b in blocks
    }
    condiciones = by_label["Condiciones en el ambiente de trabajo"]
    assert condiciones.index("Recomendaciones") < condiciones.index(
        "Distribución por nivel"
    )
    assert RECOMMENDATIONS[cfg.DOM_CONDICIONES][c.NDR_ALTO] in condiciones
    assert "report-badge--dom-alto" in condiciones
    assert " en Alto" not in condiciones  # the chart below prints the share
    for label, block in by_label.items():
        if "report-badge--dom-" not in block:
            assert "Recomendaciones" not in block, label


def test_a_dominio_block_names_its_dominio_once(scored_assignment):
    html = _html(Report(assignment=scored_assignment))
    section = _slice(html, "resultadosdominio")
    blocks = _blocks(section, "report-group report-group--nested")
    assert blocks
    for block in blocks:
        label = block.split('<p class="report-group-label">')[1].split("</p>")[0]
        assert block.count(label) == 1, label


def test_the_final_score_is_named_once(scored_assignment):
    html = _html(Report(assignment=scored_assignment))
    section = _slice(html, "resultadosfinal")
    assert section.count("Calificación final") == 1


def test_perfil_is_titled_by_who_responded(scored_assignment):
    html = _html(Report(assignment=scored_assignment))
    assert "Características de quienes respondieron" in html
    assert "Perfil de quienes respondieron" not in html


@pytest.fixture
def guia1_assignment(company, nom035_survey, make_user_with_profile, make_area):
    """Operaciones: 2 none, 1 event, 1 positive. Ventas: 1 none."""
    from apps.nom035.tests.factories import make_assignment, make_score

    assignment = make_assignment(company, nom035_survey)
    ops = make_area(company, name="Operaciones")
    ventas = make_area(company, name="Ventas")
    for i, (event, positive) in enumerate(
        [(False, False), (False, False), (True, False), (True, True)]
    ):
        user = make_user_with_profile(email=f"o{i}@x.mx", company=company, area=ops)
        make_score(assignment, user, guia1_event=event, guia1_positive=positive)
    make_score(
        assignment,
        make_user_with_profile(email="v@x.mx", company=company, area=ventas),
    )
    return assignment


def test_guia1_section_leads_with_the_ats_cases(guia1_assignment):
    section = _slice(_html(Report(assignment=guia1_assignment)), "resultadosguia1")
    lead = section.index(
        "Del total de encuestas aplicadas, 2 casos fueron positivos para "
        "Acontecimiento Traumático Severo, lo que representa el 40\u00a0%."
    )
    chart = section.index("<svg")
    intro = section.index(
        "Sobre el total de encuestas aplicadas (5), se obtuvieron los siguientes "
        "resultados:"
    )
    assert lead < chart < intro < section.index("<table")


def test_guia1_section_uses_the_new_labels(guia1_assignment):
    section = _slice(_html(Report(assignment=guia1_assignment)), "resultadosguia1")
    for label in (
        "No se identificó la presencia de un ATS",
        "Han sido sujetos a un ATS",
        "Requieren apoyo psicológico",
    ):
        assert label in section
    assert "valoración clínica" not in section
    assert "Sin acontecimiento" not in section


def test_guia1_table_gives_shares_and_the_count_needing_support(guia1_assignment):
    section = _slice(_html(Report(assignment=guia1_assignment)), "resultadosguia1")
    head = section.split("<thead>")[1].split("</thead>")[0]
    assert [h.split(">")[-1] for h in head.split("</th>")[:-1]] == [
        "Área",
        "Sin presencia de un ATS",
        "Sujetos a un ATS",
        "Requieren apoyo psicológico",
    ]
    body = section.split("<tbody>")[1]
    ops = body.split('<th scope="row">Operaciones</th>')[1].split("</tr>")[0]
    cells = [c.split(">")[-1] for c in ops.split("</td>")[:-1]]
    assert cells == ["50\u00a0%", "25\u00a0%", "1"]
    ventas = body.split('<th scope="row">Ventas</th>')[1].split("</tr>")[0]
    assert [c.split(">")[-1] for c in ventas.split("</td>")[:-1]] == [
        "100\u00a0%",
        "0\u00a0%",
        "0",
    ]
