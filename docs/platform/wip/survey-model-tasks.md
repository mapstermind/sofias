## What changes

An Empleado who has answered everything is told so, on *Mis encuestas* and on *Respuestas
enviadas*, with a *Cerrar sesión* button. Today the cards only say *Completada*, and nothing
says the person can leave.

- **Shows when:** they are in the Empleado group without dashboard access, have completed at
  least one of their company's assignments, and no *Activa* assignment lacks their completed
  submission. Status alone decides; a past due date does not.
- **Mis encuestas:** above the cards. **Respuestas enviadas:** replaces the confirmation card,
  adding *Enviaste tus respuestas a {encuesta}.*; *Ir al inicio* is not offered there.
- **Copy:** *Terminaste tus encuestas* / *Gracias por tus respuestas. Por ahora no tienes nada
  más que hacer: puedes cerrar sesión y esperar las indicaciones de tu empresa.*
- **Look:** an answer-sheet drawing with a check seal, stacked on a phone, beside the text
  from `sm`. No animation.
- **Approaches:** one check in `apps/surveys` and one shared component. Computing it in each
  view would let the two pages disagree.
- **Stale sections:** `survey-model.md` *Taking a survey*; `design-system.md` components and
  *Phone shape*. No ADR is affected.

# All Surveys Done: plan

**Spec:** the brief above. **Constraints:** Spanish copy verbatim; palette tokens only; 360px
without horizontal scroll; no migration; nothing is committed without the user's review.

**Review focus:** a closed unanswered assignment (not pending); an in-progress one (pending);
another company's assignment (ignored); an executive who answers surveys (never shown); an
Empleado with only closed, unanswered surveys (not shown).

- [x] **1. Tests** in `apps/surveys/tests/test_all_done.py`, covering both pages and each
  review-focus line. Run `pytest apps/surveys/tests/test_all_done.py`; expect failure.
- [x] **2. Check:** `has_finished_all_surveys(user, company) -> bool` in
  `apps/surveys/completion.py`; both views pass it to their template as `all_done`.
- [x] **3. Component:** `templates/components/_all_done.html` (`page_title`, `survey_title`)
  and `_answer_sheet.html`; use it in `employee_survey_list.html`, `survey_submitted.html`
  and `/estilos/`. `npm run build:css`. Run `pytest`, `ruff check .`, `ruff format --check`.
- [x] **4. Documentation:** `survey-model.md`, `design-system.md`, `apps/surveys/CLAUDE.md`.
