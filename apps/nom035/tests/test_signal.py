import pytest
from django.core.management import call_command

from apps.nom035._nom035_scoring import is_inverted
from apps.nom035.models import SubmissionScore
from apps.responses.models import Answer, SurveySubmission
from apps.surveys.models import Question, Survey, SurveyAssignment

pytestmark = pytest.mark.django_db


@pytest.fixture
def assignment(make_company):
    call_command("seed_nom035_survey")
    return SurveyAssignment.objects.create(
        company=make_company(),
        survey=Survey.objects.get(key="nom035"),
        variant=SurveyAssignment.Variant.LARGE,
        status=SurveyAssignment.Status.ACTIVE,
    )


def test_completed_submission_is_scored_automatically(assignment):
    sub = SurveySubmission.objects.create(
        assignment=assignment, status=SurveySubmission.Status.IN_PROGRESS
    )
    q = Question.objects.filter(survey=assignment.survey, code="g3-1").first()
    Answer.objects.create(submission=sub, question=q, value=5)
    assert not SubmissionScore.objects.filter(submission=sub).exists()

    sub.status = SurveySubmission.Status.COMPLETED
    sub.save()

    assert SubmissionScore.objects.filter(submission=sub).exists()


def test_non_nom035_submission_is_not_scored(make_company, survey):
    # `survey` fixture has key "test-survey"; the engine is NOM-035-specific.
    assignment = SurveyAssignment.objects.create(
        company=make_company(),
        survey=survey,
        variant=SurveyAssignment.Variant.LARGE,
        status=SurveyAssignment.Status.ACTIVE,
    )
    sub = SurveySubmission.objects.create(
        assignment=assignment, status=SurveySubmission.Status.COMPLETED
    )
    assert not SubmissionScore.objects.filter(submission=sub).exists()


def test_submission_without_user_is_scored(assignment):
    # `user` goes null when an employee is deleted (SET_NULL); the submission they
    # left behind must still score, so it keeps counting in the company aggregates.
    sub = SurveySubmission.objects.create(
        assignment=assignment, user=None, status=SurveySubmission.Status.IN_PROGRESS
    )
    q = Question.objects.get(survey=assignment.survey, code="g3-1")
    Answer.objects.create(submission=sub, question=q, value=5)

    sub.status = SurveySubmission.Status.COMPLETED
    sub.save()

    assert SubmissionScore.objects.filter(submission=sub).exists()


def _all_risk_answers(assignment):
    """POST data for a full submit, every scored item at its highest risk."""
    data = {"confirm": "1"}
    for question in Question.objects.filter(
        module__in=assignment.modules_for_variant()
    ):
        if question.question_type == Question.QuestionType.LIKERT:
            data[f"question_{question.id}"] = 1 if is_inverted(question.code) else 5
        else:
            data[f"question_{question.id}"] = "true"
    return data


@pytest.fixture
def respondent(client, assignment, make_user_with_profile, bootstrap_groups):
    user = make_user_with_profile(
        email="respondent@example.com", company=assignment.company
    )
    user.groups.add(bootstrap_groups["Empleado"])
    client.force_login(user)
    return user


def _submit(client, assignment):
    url = f"/encuestas/asignados/{assignment.pk}/"
    response = client.post(url, _all_risk_answers(assignment))
    assert response["Location"] == f"{url}enviada/"


def _assert_scored_from_every_answer(user):
    submission = SurveySubmission.objects.get(user=user)
    score = SubmissionScore.objects.get(submission=submission)
    items = submission.answers.filter(
        question__question_type=Question.QuestionType.LIKERT
    ).count()
    assert score.final_score == items * 4
    assert score.guia1_event is True
    assert score.guia1_positive is True


def test_final_submit_without_autosave_scores_every_answer(
    client, assignment, respondent
):
    _submit(client, assignment)

    _assert_scored_from_every_answer(respondent)


def test_final_submit_scores_the_posted_answers_over_the_autosaved_ones(
    client, assignment, respondent
):
    # Autosave got one answer through, and the respondent changed it afterwards.
    submission = SurveySubmission.objects.create(assignment=assignment, user=respondent)
    question = Question.objects.get(survey=assignment.survey, code="g3-1")
    lowest_risk = 5 if is_inverted(question.code) else 1
    Answer.objects.create(submission=submission, question=question, value=lowest_risk)

    _submit(client, assignment)

    _assert_scored_from_every_answer(respondent)
