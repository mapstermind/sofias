import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.nom035 import _nom035_scoring as cfg
from apps.nom035 import constants as c
from apps.nom035.results import report_results
from apps.nom035.tests.factories import make_assignment, make_score

pytestmark = pytest.mark.django_db


def _cat(key, score, ndr):
    return (c.LEVEL_CATEGORIA, key, score, ndr)


@pytest.fixture
def two_areas(make_company, make_user_with_profile, make_area, nom035_survey):
    """Ops: 6 respondents (3 Alto in Ambiente, 1 Guía I positive); Dirección: 2."""
    company = make_company()
    ops = make_area(company, name="Operaciones")
    dir_ = make_area(company, name="Dirección")
    assignment = make_assignment(company, nom035_survey, variant="large")
    for i in range(6):
        user = make_user_with_profile(email=f"o{i}@x.mx", company=company, area=ops)
        ndr = c.NDR_ALTO if i < 3 else c.NDR_NULO
        make_score(
            assignment,
            user,
            final_ndr=ndr,
            guia1_event=i == 0,
            guia1_positive=i == 0,
            groups=[_cat(cfg.CAT_AMBIENTE, 12 if i < 3 else 2, ndr)],
        )
    for i in range(2):
        user = make_user_with_profile(email=f"d{i}@x.mx", company=company, area=dir_)
        make_score(assignment, user, groups=[_cat(cfg.CAT_AMBIENTE, 2, c.NDR_NULO)])
    return {"assignment": assignment, "ops": ops, "dir": dir_}


def test_report_results_is_the_whole_assignment(two_areas):
    data = report_results(two_areas["assignment"])
    assert data.results.size == 8
    assert data.results.filtered is False
    assert data.registered == 8


def test_registered_counts_every_profile_activated_or_not(
    two_areas, make_user_with_profile
):
    company = two_areas["assignment"].company
    make_user_with_profile(email="pend@x.mx", company=company, is_activated=False)
    assert report_results(two_areas["assignment"]).registered == 9


def test_every_area_shows_its_numbers_however_small(two_areas):
    data = report_results(two_areas["assignment"])
    by_label = {a.label: a for a in data.areas}
    assert by_label["Dirección"].n == 2
    assert by_label["Dirección"].guia1 is not None
    assert not any(row.suppressed for row in data.results.participation)


def test_area_results_numbers_when_visible(
    make_company, make_user_with_profile, make_area, nom035_survey
):
    company = make_company()
    a = make_area(company, name="A")
    b = make_area(company, name="B")
    assignment = make_assignment(company, nom035_survey, variant="large")
    for area, prefix in ((a, "a"), (b, "b")):
        for i in range(5):
            user = make_user_with_profile(
                email=f"{prefix}{i}@x.mx", company=company, area=area
            )
            make_score(
                assignment,
                user,
                final_ndr=c.NDR_MEDIO if prefix == "a" else c.NDR_BAJO,
                guia1_event=prefix == "a" and i == 0,
                groups=[_cat(cfg.CAT_AMBIENTE, 9, c.NDR_MEDIO)],
            )
    data = report_results(assignment)
    row = next(x for x in data.areas if x.label == "A")
    assert row.n == 5
    assert not hasattr(row, "categorias")
    assert (row.guia1.none, row.guia1.event, row.guia1.positive) == (4, 1, 0)


def test_report_results_carry_no_dimension_statistics(two_areas):
    assert not hasattr(report_results(two_areas["assignment"]), "dimensions")


def test_report_results_sin_area_and_deleted_user(
    make_company, make_user_with_profile, nom035_survey
):
    company = make_company()
    assignment = make_assignment(company, nom035_survey)
    for i in range(5):
        make_score(
            assignment, make_user_with_profile(email=f"n{i}@x.mx", company=company)
        )
    make_score(assignment, user=None)  # deleted account
    data = report_results(assignment)
    assert data.results.size == 6
    assert [a.label for a in data.areas] == ["Sin área"]
    assert data.areas[0].n == 6


def _populate(company, assignment, make_user_with_profile, make_area, per_area):
    for name in ("Operaciones", "Ventas", "Dirección"):
        area = make_area(company, name=name)
        for i in range(per_area):
            user = make_user_with_profile(
                email=f"{name[:3].lower()}{i}-{company.pk}@x.mx",
                company=company,
                area=area,
            )
            make_score(
                assignment,
                user,
                final_ndr=c.NDR_ALTO if i % 2 else c.NDR_BAJO,
                guia1_event=i == 0,
                guia1_positive=i == 0,
                groups=[_cat(cfg.CAT_AMBIENTE, 12, c.NDR_ALTO)],
            )


def _query_count(assignment):
    with CaptureQueriesContext(connection) as ctx:
        report_results(assignment)
    return len(ctx.captured_queries)


def test_report_results_query_count_does_not_grow(
    make_company, make_user_with_profile, make_area, nom035_survey
):
    counts = []
    for per_area in (1, 4):  # 3 vs 12 respondents across three áreas
        company = make_company()
        assignment = make_assignment(company, nom035_survey, variant="large")
        _populate(company, assignment, make_user_with_profile, make_area, per_area)
        counts.append(_query_count(assignment))
    assert counts[0] == counts[1]
