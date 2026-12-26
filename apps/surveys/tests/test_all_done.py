"""The message for an Empleado with nothing left to answer.

See docs/platform/survey-model.md (Nothing left to answer).
"""

import pytest
from django.urls import reverse

from apps.responses.models import SurveySubmission
from apps.surveys.models import Survey, SurveyAssignment

pytestmark = pytest.mark.django_db

TITLE = "Terminaste tus encuestas"
LIST_URL = reverse("core:employee_survey_list")


def _submitted_url(assignment):
    return reverse("surveys:survey_submitted", args=[assignment.id])


@pytest.fixture
def employee(client, company, make_user_with_profile, bootstrap_groups):
    user = make_user_with_profile(email="empleado@example.com", company=company)
    user.groups.add(bootstrap_groups["Empleado"])
    client.force_login(user)
    return user


@pytest.fixture
def assign(company):
    def factory(key, status=SurveyAssignment.Status.ACTIVE, for_company=None):
        survey = Survey.objects.create(
            key=key, title=f"Encuesta {key}", status=Survey.Status.PUBLISHED
        )
        return SurveyAssignment.objects.create(
            company=for_company or company,
            survey=survey,
            variant=SurveyAssignment.Variant.SMALL,
            status=status,
        )

    return factory


def _answer(user, assignment, status=SurveySubmission.Status.COMPLETED):
    SurveySubmission.objects.create(user=user, assignment=assignment, status=status)


def _page(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return response.content.decode()


def test_the_list_says_so_above_the_cards(client, employee, assign):
    done = assign("a")
    _answer(employee, done)

    html = _page(client, LIST_URL)

    assert html.index(TITLE) < html.index("Encuesta a")
    assert "Completada" in html
    assert f'action="{reverse("accounts:logout")}"' in html.split("<main", 1)[1]


def test_the_submitted_page_says_so_after_the_last_survey(client, employee, assign):
    done = assign("a")
    _answer(employee, done)

    html = _page(client, _submitted_url(done))

    assert TITLE in html
    assert "Enviaste tus respuestas a" in html
    assert "Ir al inicio" not in html
    assert html.count("<h1") == 1


def test_the_list_keeps_one_h1(client, employee, assign):
    _answer(employee, assign("a"))

    assert _page(client, LIST_URL).count("<h1") == 1


@pytest.mark.parametrize("progress", [None, SurveySubmission.Status.IN_PROGRESS])
def test_an_active_survey_left_to_answer_hides_it(client, employee, assign, progress):
    done = assign("a")
    _answer(employee, done)
    pending = assign("b")
    if progress:
        _answer(employee, pending, status=progress)

    assert TITLE not in _page(client, LIST_URL)
    submitted = _page(client, _submitted_url(done))
    assert TITLE not in submitted
    assert "Ir al inicio" in submitted


def test_a_survey_that_closed_unanswered_is_not_pending(client, employee, assign):
    _answer(employee, assign("a"))
    assign("b", status=SurveyAssignment.Status.CLOSED)

    assert TITLE in _page(client, LIST_URL)


def test_having_completed_nothing_hides_it(client, employee, assign):
    assign("a", status=SurveyAssignment.Status.CLOSED)

    assert TITLE not in _page(client, LIST_URL)


def test_another_companys_survey_is_not_pending(client, employee, assign, make_company):
    _answer(employee, assign("a"))
    assign("b", for_company=make_company(name="Otra"))

    assert TITLE in _page(client, LIST_URL)


@pytest.mark.parametrize("group", ["Ejecutivo principal", "Ejecutivo secundario"])
def test_an_executive_who_answers_never_sees_it(
    client, employee, assign, bootstrap_groups, group
):
    done = assign("a")
    _answer(employee, done)
    employee.groups.add(bootstrap_groups[group])

    assert TITLE not in _page(client, LIST_URL)
    assert TITLE not in _page(client, _submitted_url(done))
