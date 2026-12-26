# surveys

Survey instrument data model and the employee survey-taking experience. URL prefix: `/encuestas/` (`app_name = "surveys"`). Submitted answers live in `apps/responses`; the NOM-035 seed lives in `apps/core`.

## The Survey → Module → Question model

This is the central concept. Understand it before changing `models.py`. There is **no reusable question library, no numbered versions, and no copy-on-stamp** — surveys are fixed instruments, seeded once. Rationale: `docs/adr/adr-0002-flatten-survey-authoring-model.md`.

- `Survey` — the instrument. `key` (stable unique slug, e.g. `nom035`), `title`, `description`, `status` (draft/published/archived), `headcount_threshold` (default 50). A material change = a **new** `Survey`, not a version.
- `Module` — an ordered group of questions within a survey. `applies_to` ∈ `all`/`small`/`large`; `key` (unique per survey); optional `visible_when`.
- `Question` — owned by a `Module`. `code` (stable, **unique per survey** — the integration key the valuation engine consumes), `question_type`, `text`, `config` (JSON), optional `visible_when`. Carries a denormalized `survey` FK (set in `save()` from `module.survey`) to back the `unique(survey, code)` constraint.
- `Choice` — selectable option for `single_choice`/`multiple_choice`. (Boolean Sí/No renders from hardcoded radios, not `Choice` rows.)
- `SurveyAssignment` — links a `Survey` to a `Company` with a frozen `variant` (`small`/`large`). `resolve_default_variant(company, survey)` computes the default from `company.members.count()` vs `survey.headcount_threshold` (operator-overridable); `modules_for_variant()` returns the modules to present (`all` plus the variant's).

`apps/surveys` stores **no scoring** (no inverted flags, dimensión/dominio/categoría, or thresholds) — that lives in the instrument's engine app, keyed by `Question.code`. For NOM-035 that is `apps/nom035` (see its CLAUDE.md).

### Question types (`Question.QuestionType`)
`text, integer, decimal, date, single_choice, multiple_choice, boolean, rating, likert`. Answer parsing per type is in `views.py._parse_value` (and answer-rendering in `apps/core`) — keep these in sync when adding a type.

## Conditional visibility (`visibility.py`)

`visible_when` (on `Module` and `Question`) is a small JSON rule, evaluated by `is_visible()` / `visible_questions()` — the **single source of truth** for both server-side completeness and the client mirror in `static/ts/survey_progress.ts`. Forms:
- `{"question": "<code>", "equals": <value>}` — single-answer gate.
- `{"any_in_module": "<module key>", "equals": <value>}` — module aggregate.

Null/empty = always visible. A submission is `COMPLETED` only when all **visible** questions are answered; hidden questions never block completion. `_normalize` loosely coerces `"si"/"sí"/"true"` etc. to booleans so rules match boolean answers.

Two companions exist for callers evaluating many respondents at once (dashboards, employee lists):
- `visible_questions_for_modules(modules, answers_by_code)` — same rules against already-fetched modules, so the prefetch happens once instead of per respondent.
- `progress_for_modules(modules, answers_by_qid)` → `(answered, total)` over the questions that **apply** given the answers so far. This is the only correct way to compute survey progress: a nominal question count ignores gates, so a gated-out submission the backend marked `COMPLETED` would read below 100%. Used by `survey_detail` and by both `apps/core` employee views.

## Views (`views.py`) — taking a survey

- `survey_detail(assignment_id)` — `@login_required`; renders modules for the assignment's variant and handles POST. Reuses an in-progress `SurveySubmission` per (user, assignment). Closed/completed assignments redirect to `core:home`. There is **no anonymous path** — surveys are always taken by a logged-in employee.
- `autosave_survey(assignment_id)` — POST-only AJAX; persists single changed fields without changing status.
- `survey_submitted(assignment_id)` — acknowledgement page shown after a confirmed submission. It offers no way back into the form, because there isn't one. An Empleado with nothing left to answer gets `components/_all_done.html` there instead, and on *Mis encuestas* (`completion.py`, `has_finished_all_surveys`).

### Completing takes two keys

`COMPLETED` is a one-way door (a respondent holding one is redirected to `core:home`), so `survey_detail` marks it only when **all visible questions are answered *and* the POST carries `confirm=1`** — which only `_submit_confirm_modal.html` sends. Answering the last question alone yields a `?confirm=1` redirect that reopens the form with the confirmation modal; `confirm` on a half-filled form just saves progress. Every POST persists answers first, so backing out of the confirmation loses nothing.

`?confirm=1` and `?saved=1` are intents left in the URL, and the URL outlives the POST (back button, reload, hand-editing). The view re-derives `show_confirm`/`show_saved` from the stored answers rather than trusting the query string, so a stale URL can't pop a modal that contradicts the form. Neither parameter can change data.

The survey's four dialogs (`_instrucciones_modal.html`, `_progress_saved_modal.html`, `_submit_confirm_modal.html`, `_session_expired_modal.html`) are native `<dialog class="dialog">`s driven by `static/ts/dialog.ts`. `show_instructions`, `show_saved` and `show_confirm` render `data-open-on-load` on theirs (*Progreso guardado* opens with focus on *Seguir respondiendo*); *Tu sesión se cerró* carries `data-dialog-static`, and `survey_progress.ts` opens it with `showModal()`. The confirmation's submit sits outside the form and reaches it through `form="survey-form"`, so keep that attribute.

Every answer option in `_question.html` is a `<label class="answer">` wrapping its input: the whole row is the tap target, and `has-[:checked]` marks the chosen row with no script, so a reload or the back button shows it too. Likert and rating options are rows on a phone and five equal tiles from `lg`. Keep the `.question-card` and `.module-card` classes and the `legend`: `survey_progress.ts` finds the questions by them.

**Every assignment lookup here is scoped by `_respondent_company(user)`** — the caller must hold `can_take_assigned_surveys` *and* have a profile linked to a company, and the assignment must belong to that company. This is the tenant boundary, not a convenience: an unscoped `get_object_or_404(SurveyAssignment, id=...)` lets any authenticated user answer any client's assignment by walking the integer id space, and that submission then feeds the other company's NOM-035 roll-up. A foreign id must 404 identically to a nonexistent one. When adding a view here, scope it the same way — `apps/nom035`'s `_area_of` guard is a second line of defence, not a substitute.

Callers that cannot use a redirect say so in their own dialect: `autosave_survey` returns `403 forbidden` / `403 closed` / `404 not_found` as JSON. The client script writes each outcome into the `#save-status` line (*Cambios guardados*, *La encuesta cerró…*, or *No se pudo guardar…* pointing at the manual save button) and opens the session dialog on a 401.

On a refused answer `survey_detail` saves nothing and renders the posted values (good and refused) over the stored ones; `_question.html` marks the question `aria-invalid` with its message linked, and the page's danger alert (`error_summary`, `first_error_anchor`) takes focus on load. A closed survey or a completed submission redirects home with a `messages.info` saying which.

`_parse_value(question, post)` is the shared per-type parser used by both `survey_detail` and `autosave_survey` — change it once.

## Other files

- `static/ts/survey_progress.ts` — the client half of taking a survey: it mirrors `visibility.py` to hide gated modules/questions, drives the live progress bar, debounce-posts changed fields to `autosave_survey`, and renders the **Pendientes** panel (first six visible-and-unanswered questions, `y N más` beyond that, click to scroll + ring + focus, `Ir a la siguiente pendiente ↓` to walk the form; no smooth scroll under reduced motion), and the `#save-status` line. Each refresh collects the visible cards once and splits them into answered and pending, and every one of those readouts renders that same split — they cannot disagree. Question text comes from each card's `<legend>`, never a duplicated attribute. Classes written here **are** compiled — `static/ts` is an `@source` in `static/css/main.css`.
- `templatetags/survey_extras.py` — `dict_get`, `as_json` (compact JSON for `data-visible-when` attributes), `likert_pairs` (config `labels` → value/label pairs; values 1–5).
- `admin.py` — registers the flat models (`Survey`, `Module`, `Question`, `Choice`, `SurveyAssignment`) for inspection. No authoring actions. The one behavior it adds: on a **new** `SurveyAssignment`, `SurveyAssignmentAdminForm` offers *Automática* as the variant and resolves it with `resolve_default_variant` when the form validates; an explicit pick overrides it, and the change form shows the stored variant as a plain required choice.
- `tests/` — `test_models.py`, `test_views.py`, `test_visibility.py`, `test_admin.py`, `test_answer_controls.py` (every option an `answer` row) and `test_survey_page_contract.py` (the ids `survey_progress.ts` resolves).

## Gotchas

- Answers are **not** stored here — see `apps/responses.Answer` (FK to `surveys.Question`).
- The NOM-035 instrument is built by `python manage.py seed_nom035_survey` (data in `apps/core/management/commands/_nom035_data.py`). There is no interactive authoring CLI.
- User-facing strings/URLs are Spanish, including `_parse_value`'s error messages. The instructions (`_instrucciones_content.html`) are the norm's own points; the questions keep the norm's wording.
