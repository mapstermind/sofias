"""Whether a respondent has anything left to answer."""

from apps.accounts.roles import EMPLOYEE
from apps.responses.models import SurveySubmission
from apps.surveys.models import SurveyAssignment


def has_finished_all_surveys(user, company) -> bool:
    """True for an Empleado with a completed survey and no active one pending.

    Anyone with dashboard access has other work here, so they are never told to
    leave. An assignment that closed unanswered is not pending.
    """
    if user.has_perm("accounts.can_view_dashboard"):
        return False
    if not user.groups.filter(name=EMPLOYEE).exists():
        return False

    completed = set(
        user.submissions.filter(
            assignment__company=company,
            status=SurveySubmission.Status.COMPLETED,
        ).values_list("assignment_id", flat=True)
    )
    if not completed:
        return False

    return not (
        SurveyAssignment.objects.filter(
            company=company, status=SurveyAssignment.Status.ACTIVE
        )
        .exclude(id__in=completed)
        .exists()
    )
