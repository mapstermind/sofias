import pytest
from django.template.loader import render_to_string

from apps.reports.models import Report, ReportSignatory
from apps.reports.sections import REGISTRY, context_for, render_sections

pytestmark = pytest.mark.django_db


def _render(report):
    ctx = context_for(report)
    return render_to_string(
        "reports/_document.html", {"sections": render_sections(ctx), "ctx": ctx}
    )


@pytest.fixture
def report(scored_assignment):
    report = Report.objects.create(
        assignment=scored_assignment,
        issued_in="Ciudad de México",
        activities_summary="Compras\nAlmacén",
        evaluator_name="Sofía Santana Arciniega",
        evaluator_license="1234567",
        conclusions="Primera.\n\nSegunda.",
    )
    ReportSignatory.objects.create(
        report=report, title="Dirección de RH", name="Lic. Ana", order=1
    )
    return report


def _flatten(sections):
    for s in sections:
        yield s
        yield from _flatten(s.children)


def test_numbering_skips_the_portada_and_nests_results():
    from apps.reports.sections import number_sections

    numbers = [(s.key, s.number) for s in _flatten(number_sections(REGISTRY))]
    assert numbers[0] == ("portada", "")
    assert ("datos", "1") in numbers
    assert ("resultados.final", "6.3") in numbers


def test_document_renders_every_section(report):
    html = _render(report)
    for heading in (
        "Datos del centro de trabajo",
        "Objetivo",
        "Principales actividades",
        "Selección de la población",
        "Resultados",
        "Criterios de acción",
        "Conclusiones",
        "Responsables",
        "Anexo",
    ):
        assert heading in html, heading
    assert "Planta Norte" in html and "Manufactura" in html
    assert "Lic. Ana" in html and "1234567" in html


def test_admin_text_is_escaped_and_keeps_paragraphs(report):
    report.conclusions = "<script>x</script>\n\nSegundo párrafo."
    report.save()
    html = _render(report)
    assert "<script>x</script>" not in html
    assert "&lt;script&gt;" in html
    assert html.count("<p") >= 2


def test_optional_blocks_are_left_out(report):
    report.signatories.all().delete()
    html = _render(report)
    assert "Responsables de la empresa" not in html
    assert "Número de trabajadores" not in html  # no headcounts entered
    assert "Recomendaciones adicionales" not in html
    assert 'id="sec-recomendaciones"' not in html


def test_without_additional_recommendations_the_later_sections_close_up(report):
    numbers = {s.key: s.number for s in render_sections(context_for(report))}
    assert "recomendaciones" not in numbers
    assert numbers["conclusiones"] == "8"
    assert numbers["anexo"] == "10"


def test_additional_recommendations_are_section_8(report):
    report.additional_recommendations = "Revisar turnos."
    numbers = {s.key: s.number for s in render_sections(context_for(report))}
    assert numbers["recomendaciones"] == "8"
    assert numbers["conclusiones"] == "9"
    assert numbers["anexo"] == "11"


def test_clasificacion_follows_the_population_and_precedes_the_results(report):
    numbers = {s.key: s.number for s in render_sections(context_for(report))}
    assert numbers["poblacion"] == "4"
    assert numbers["clasificacion"] == "5"
    assert numbers["resultados"] == "6"


def test_item_classification_lives_in_its_own_section_not_the_method(report):
    html = _render(report)
    clasificacion = html.split('id="sec-clasificacion"')[1].split("<section")[0]
    anexo = html.split('id="sec-anexo"')[1]
    for heading in (
        "Categorías, dominios, dimensiones e ítems",
        "Calificación de las opciones de respuesta",
    ):
        assert heading in clasificacion
        assert heading not in anexo
    assert "Método utilizado" in anexo
    assert "Calificación final del cuestionario" in anexo


def test_optional_blocks_render_when_filled(report):
    report.headcount_in_person = 10
    report.headcount_hybrid = 4
    report.additional_recommendations = "Revisar turnos."
    report.save()
    html = _render(report)
    assert "Número de trabajadores" in html
    assert "Responsables de la empresa" in html
    assert "Recomendaciones adicionales" in html and "Revisar turnos." in html
    assert ">14<" in html  # the headcount sum


def test_poblacion_prints_the_bare_application_span(report):
    html = _render(report)
    poblacion = html.split('id="sec-poblacion"')[1].split("</section>")[0]
    assert "en el periodo 3 feb – 10 mar 2026." in poblacion
    assert "Guía I y la Guía III" in poblacion
    assert "Guía III ·" not in poblacion
    assert "sin cuestionarios contestados" not in poblacion


def test_poblacion_counts_registered_workers_one_per_line(report):
    html = _render(report)
    poblacion = html.split('id="sec-poblacion"')[1].split("</section>")[0]
    assert "Colaboradores registrados y activos" not in poblacion
    assert "Trabajadores registrados: <strong>12</strong>.<br>" in poblacion
    assert "Cuestionarios respondidos: <strong>12</strong> (100" in poblacion
    assert "de participación).</p>" in poblacion


def test_objetivo_prints_the_fixed_text_with_indented_paragraphs(report):
    html = _render(report)
    objetivo = html.split('id="sec-objetivo"')[1].split("</section>")[0]
    assert "pendiente de definir" not in objetivo
    assert "Evaluar los Factores de Riesgo Psicosocial" in objetivo
    assert objetivo.count("<p") == 4
    assert objetivo.count('class="report-indent"') == 3


def test_objetivo_paragraphs_are_indented_whole():
    from pathlib import Path

    from django.conf import settings

    css = (Path(settings.BASE_DIR) / "static/css/report.css").read_text()
    rule = css.split(".report-prose .report-indent {")[1].split("}")[0]
    assert "margin-left" in rule and "text-indent" not in rule


def test_poblacion_omits_the_period_without_answer_dates(company, nom035_survey):
    from apps.nom035.tests.factories import make_assignment, make_score

    assignment = make_assignment(company, nom035_survey, variant="small")
    make_score(assignment)
    html = _render(Report(assignment=assignment))
    poblacion = html.split('id="sec-poblacion"')[1].split("</section>")[0]
    assert "periodo" not in poblacion


def test_unsaved_report_previews(scored_assignment):
    html = _render(Report(assignment=scored_assignment))
    assert "Datos del centro de trabajo" in html


def test_small_variant_report_renders(company, nom035_survey):
    from apps.nom035.tests.factories import make_assignment, make_score

    assignment = make_assignment(company, nom035_survey, variant="small")
    make_score(assignment)
    html = _render(Report(assignment=assignment))
    assert "Guía II" in html
    assert "Entorno organizacional" not in html.split("Anexo")[0]


def test_reordering_the_registry_renumbers():
    from apps.reports.sections import number_sections

    swapped = (REGISTRY[0], REGISTRY[2], REGISTRY[1], *REGISTRY[3:])
    numbers = {s.key: s.number for s in number_sections(swapped)}
    assert numbers["objetivo"] == "1"
    assert numbers["datos"] == "2"


def test_render_sections_numbers_like_number_sections(report):
    from apps.reports.sections import number_sections

    report.additional_recommendations = "Revisar turnos."
    rendered = [
        (s.key, s.number) for s in _flatten(render_sections(context_for(report)))
    ]
    plain = [(s.key, s.number) for s in _flatten(number_sections(REGISTRY))]
    assert rendered == plain


def test_method_tables_match_the_engine():
    from apps.nom035 import _nom035_scoring as cfg
    from apps.reports.sections import method_tables

    large = method_tables("large", cfg.taxonomy_for_variant("large"))
    assert large["final"][0][1] == "< 50"
    assert large["final"][-1][1] == "≥ 140"
    assert large["final"][2][1] == "75 a < 99"
    small = method_tables("small", cfg.taxonomy_for_variant("small"))
    assert len(small["categorias"]) == 4
    assert "1" in small["inverted"].split(", ")  # Guía II item 1 scores 4→0


def test_poblacion_says_whether_the_sample_is_representative(
    company, nom035_survey, make_user_with_profile
):
    from apps.nom035.results import representative_minimum
    from apps.nom035.tests.factories import make_assignment, make_score

    assignment = make_assignment(company, nom035_survey)
    users = [
        make_user_with_profile(email=f"r{i}@x.mx", company=company) for i in range(30)
    ]
    minimum = representative_minimum(30)
    assert 0 < minimum < 30
    for user in users[: minimum - 1]:
        make_score(assignment, user)
    below = _render(Report(assignment=assignment))
    section = below.split('id="sec-poblacion"')[1].split("</section>")[0]
    assert "no cumple con el tamaño mínimo de la muestra representativa" in section
    assert "[sección X de la NOM-035]" in section
    make_score(assignment, users[minimum - 1])
    above = _render(Report(assignment=assignment))
    section = above.split('id="sec-poblacion"')[1].split("</section>")[0]
    assert "respondieron cumple con el tamaño mínimo" in section
    assert "no cumple" not in section
