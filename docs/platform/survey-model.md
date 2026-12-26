# Survey model

How SOFIA-S represents survey instruments and presents them to respondents.
Surveys are **fixed instruments** (NOM-035 today, an unrelated second survey
later): operators seed them once and rarely change them. Why the model is a flat
tree is recorded in
[`docs/adr/adr-0002-flatten-survey-authoring-model.md`](../adr/adr-0002-flatten-survey-authoring-model.md).

## The instrument: Survey → Module → Question → Choice

A survey is a direct ownership tree. There is no reusable question library, no
numbered versions, and no copy-on-stamp; a material change to a published
instrument is made by creating a **new** `Survey`.

- **`Survey`** — the instrument. `key` (stable unique slug, e.g. `nom035`),
  `title`, `description`, `status` (draft/published/archived), and
  `headcount_threshold` (default 50).
- **`Module`** — an ordered group of questions.
  `applies_to` is `all`, `small`, or `large`; `key` is unique per survey;
  `visible_when` is an optional branching rule.
- **`Question`** — owned by a `Module`. Carries a stable `code` (unique per
  survey), `question_type`, `text`, `config`, and an optional `visible_when`. A
  denormalized `survey` FK (kept in sync in `save()`) backs the per-survey `code`
  uniqueness constraint.
- **`Choice`** — selectable option for `single_choice`/`multiple_choice`
  questions. (Boolean Sí/No renders from fixed radios, not `Choice` rows.)
- **`SurveyAssignment`** — links a `Survey` to a `Company` with a frozen
  `variant`. The company-level campaign through which all submissions flow.

## NOM-035 is modular

NOM-035 ships as three reference guides, which map onto module applicability
(see `docs/internal/Guias de Referencia.md`):

| Guide | Items | `applies_to` | Type | Scored into NDR? |
|---|---|---|---|---|
| Guía I — Acontecimientos traumáticos severos | 15 | `all` | boolean (Sí/No) | No — produces a clinical-referral flag via its own rules |
| Guía II — Factores de riesgo psicosocial | 46 | `small` | likert (Siempre…Nunca) | Yes |
| Guía III — … y entorno organizacional | 72 | `large` | likert | Yes |

Guía I is identical for everyone; a respondent receives Guía I plus **either**
Guía II **or** Guía III, selected by company size. The instrument is seeded
declaratively by `python manage.py seed_nom035_survey` (data in
`apps/core/management/commands/_nom035_data.py`).

## Variant selection

When a `SurveyAssignment` is created, the default variant is computed from the
company's headcount (`company.members.count()`) versus `survey.headcount_threshold`
— greater than the threshold → `large`, otherwise `small`
(`SurveyAssignment.resolve_default_variant`). The operator may override it, and
the chosen value is **frozen on the assignment**, so a later headcount change does
not alter an in-flight or historical assignment.

At take-time the respondent sees `assignment.modules_for_variant()` — modules
tagged `all` plus those matching the assignment's variant.

## Conditional visibility

NOM-035 has intrinsic branching: Guía I skips its follow-up questions when the
trigger is answered "No"; Guía II/III gate the "atiendo clientes" and "soy jefe"
blocks. This is expressed by a generic JSON `visible_when` rule on `Module` and
`Question`, evaluated by `apps/surveys/visibility.py` — the single source of truth
used by both server-side completeness logic and the client mirror in
`static/ts/survey_progress.ts`. Forms:

- `{"question": "<code>", "equals": <value>}` — single-answer gate.
- `{"any_in_module": "<module key>", "equals": <value>}` — module aggregate.

A null/empty rule means always visible. Completion requires every **visible**
question to be answered; hidden questions never block it, and `_normalize`
loosely coerces `"si"/"true"` etc. to booleans so rules match boolean answers.

## Taking a survey and storing answers

`apps/surveys/views.py` renders the variant's modules and handles submission:
`survey_detail` (form + POST), `autosave_survey` (AJAX field saves), and
`survey_submitted` (the acknowledgement page). `_parse_value` is the shared
per-type parser used by both POST paths. Answers persist in `apps/responses`
(`SurveySubmission` one-per-(user, assignment); `Answer` FK to `surveys.Question`,
JSON value typed by `question_type`). `apps/core` reads these for dashboards and
per-employee progress.

### The page, saving and errors

The form comes before the sidebar in the source, as it does on screen, so a
keyboard or a screen reader meets the title, then the questions, then progress
and **Pendientes**. Below `lg:` the action bar is fixed to the bottom of the
screen, and the page's scroll padding keeps a question reached by Tab or a link
above it.

The first visit opens the instructions: the norm's own points from Guía II/III
(*cómo aplicarse*) — the two last months, no right or wrong answers, answer
honestly, every question, confidentiality — and how saving works. They say the
questions are the norm's official ones, which is why the questions speak
*usted* around a *tú* page.

Each answer autosaves as it is chosen. A line under the progress bar
(`#save-status`, `aria-live="polite"`) says *Guardando…*, then *Cambios
guardados*; when a save fails — no network, a server error, an expired security
token — it says *No se pudo guardar. Revisa tu conexión y presiona Guardar
progreso.*, and for a survey that has closed, *La encuesta cerró; ya no se
guardan cambios.* A 401 opens the *Tu sesión se cerró* dialog, whose sign-in
link carries `next` back to the survey.

A POST with an answer `_parse_value` refuses saves nothing. The page comes back
with what was posted, the good answers and the refused text alike, rather than
the stored ones, so a typo costs one correction. Each refused question's
`fieldset` carries `aria-invalid` and `aria-describedby` to its message, and the
danger alert at the top (*Corrige N respuestas para poder guardar.*) links to the
first one and takes focus on load.

A link to a closed survey, or to one the respondent already sent, lands on
`core:home` with a message saying which.

### Finding what is left to answer

A respondent who skips a question and comes back to a 72-item form should not have
to hunt for it. On load and on every `change`/`input`,
`static/ts/survey_progress.ts` collects the question cards a respondent can
currently see and answer — mirroring `visibility.py`, so a card gated out by
`visible_when` is in neither set — and splits that one collection into answered
and pending. The progress bar and the **Pendientes** panel are two renderings of
that split, not two computations of it, so they cannot report different totals.

The panel is the last card in the sticky sidebar, below **Guardar progreso**. It
renders only while at least one visible question is unanswered and removes itself
once the count reaches zero. It lists the **first six** pending questions in
document order, each a button showing the question text clamped to two lines and
read straight out of that card's own `<legend>` — the text is never duplicated
into a data attribute or a second context variable. When more than six remain, a
`y N más` line sits below the list and outside its scroll container, so the
remaining count is legible without scrolling.

Adding a fourth card to the sidebar puts it over the height of a laptop window,
and a `position: sticky` column taller than the viewport simply hangs its bottom
below the fold with no way to reach it. So the sticky column caps itself at the
window height and scrolls internally, and each card that can grow without bound
carries its own cap inside that budget — instructions and the pending list both.
The column's `overflow-y` clips the x-axis too, which is why it carries a
sliver of horizontal padding: without it the save button's focus ring is shaved
off at the sides.

Clicking an entry scrolls its card to the centre of the viewport (without the
smooth scroll under `prefers-reduced-motion`), flashes a ring
for 1.5 s, and moves keyboard focus to the card's first control. Focus moves
because scrolling alone leaves the tab order untouched — a keyboard or
screen-reader user would end up looking at the question without being in it. What
they hear on arrival is why `_question.html` wraps each question in a
`<fieldset>` with its text as the `<legend>`: most types are a group of radios,
and the control focus lands on is named by its *option*, so without the legend a
screen reader announces "Nunca" and never the question. Only one card wears the
ring at a time — jumping to a card that is still ringed restarts the 1.5 s rather
than letting the earlier timer strip it moments later.

The list itself is rebuilt only when the six questions it names change, so typing
into a text answer does not throw away its scroll position on every keystroke.
The panel carries no `aria-live`: its count moves with every answer, and
announcing each move would make it chatter continuously.

**Ir a la siguiente pendiente ↓** walks the pending set: it jumps to the first pending
question that *follows the last one jumped to* in document order, wrapping to the
top when there is none. The cursor is a document position and never a viewport
position — once the page is scrolled to its limit `scrollIntoView` cannot move it
further, so the final few cards hold a fixed screen position and any
"below the fold" test picks the same one forever while stranding its neighbours.
Comparing against the previous element rather than its index also survives the
respondent answering the question they jumped to: it leaves the pending set, and
the walk still resumes from where it left off.

Between the two controls nothing is unreachable: the six listed entries are the
*earliest* pending questions, which is exactly where a skipped one lands, and the
button covers the tail below the reader. A one-line hint under the heading says
the entries are selectable, since a hover state alone does not advertise it.

The panel is the sidebar's last card on a wide screen. Below `lg:` the sidebar
stacks after the form, as it sits in the source, so the panel is what a respondent meets on reaching the
end of the questions — where **Ir a la siguiente pendiente** walks them back through
whatever is still blank. Progress and **Guardar progreso** stay reachable
throughout in an action bar pinned to the bottom of the screen; it is the same
element as the sidebar block, repositioned, so the panel and the bar can never
disagree about what is left. See
[`responsive-layout.md`](./responsive-layout.md).

### Confirming a submission

A `COMPLETED` submission is final — `survey_detail` redirects a respondent who
already has one to `core:home` with *Ya enviaste tus respuestas a esta encuesta.*, so there is
no way back into the form. Locking it
therefore takes **two independent keys**: the server finding every visible
question answered, *and* an explicit `confirm` in the POST. Answering the last
question does not lock anything by itself, and a `confirm` posted against a
half-filled form only saves progress.

Every POST saves the answers first, then routes on those two keys:

| Every visible question answered | `confirm` posted | Result |
| --- | --- | --- |
| no | either | `IN_PROGRESS` → redirect `?saved=1` |
| yes | no | `IN_PROGRESS` → redirect `?confirm=1` |
| yes | yes | `COMPLETED` → redirect to `survey_submitted` |

`?confirm=1` re-renders the form with the confirmation modal
(`_submit_confirm_modal.html`) open, warning that submitting is irreversible. Its
"Enviar respuestas" button is a `form="survey-form"` submit carrying
`name="confirm"`, so accepting reposts the whole form; "Seguir respondiendo" just
closes the modal, since the answers are already saved. Abandoning the page at
this point leaves the submission `IN_PROGRESS` with everything stored, and the
next save offers the same confirmation.

`?saved=1` opens `_progress_saved_modal.html`, which names how many questions
are still unanswered — `survey_detail` passes `pending_count` alongside the
progress figures, and the modal states it in full (`Te falta 1 pregunta` /
`Te faltan 3 preguntas`, since the Spanish verb inflects with the noun). Saving is
the moment a respondent believes they are finished, so it is where the count has
to appear; the sentence is suppressed at `pending_count == 0`, which a stale
`?saved=1` in the URL can still produce.

Both query parameters are *intents*, not state: the URL outlives the POST that
set it, via the back button, a reload, or hand-editing. `survey_detail` therefore
re-checks each against the stored answers before opening a modal — `show_confirm`
requires the progress count to actually be complete, and `show_saved` requires a
submission to exist. Neither parameter can change data; the POST body is the only
thing that completes a submission.

### Nothing left to answer

An Empleado who has answered everything is told so and can leave.
`has_finished_all_surveys` (`apps/surveys/completion.py`) is true when the viewer:

- is in the Empleado group and has no dashboard access;
- has completed at least one of their company's assignments;
- and every *Activa* assignment of that company has their completed submission.

Only the status counts: a *Cerrada* assignment they never answered is not pending, and an
*Activa* one past its due date is. It is computed on each request, so assigning a new
survey removes the message.

`templates/components/_all_done.html` draws it in two places:

- **Mis encuestas**, above the survey cards.
- **Respuestas enviadas**, in place of the acknowledgement, with a line naming the survey
  just sent.

It says *Terminaste tus encuestas*, thanks them, tells them to wait for their company's
instructions and offers *Cerrar sesión*, which posts to logout. While a survey is pending,
the acknowledgement names the survey sent and offers *Ir al inicio*.

### Who may answer an assignment

A respondent must hold `can_take_assigned_surveys` and have an **activated**
profile linked to a company, and the assignment must belong to **that** company.
All three views resolve the caller's company first and filter the assignment
lookup by it, so an assignment id belonging to another client is
indistinguishable from one that does not exist — the id space cannot be walked to
reach another company's survey.

`RequireProfileActivationMiddleware` already turns unactivated users away before
they reach these views; the activation condition is repeated here so the survey
path stays correct on its own rather than depending on middleware ordering.

This is a tenancy guarantee rather than a convenience. `SurveySubmission` rows
feed `apps/nom035`, which rolls them up per company: a submission written against
the wrong assignment would silently contaminate another client's NOM-035 results,
and nothing downstream could tell it apart from a legitimate one. `apps/nom035`
independently refuses to label a score with an área from a different company, but
that guard only cleans up a display symptom — the boundary is enforced here.

Administradores hold no `can_take_assigned_surveys` and have no profile, so they cannot
open a survey at all; there is no operator preview path today.

The *Tus respuestas* strip on each of the company dashboard's survey cards is
gated on the viewer holding the permission **and** having a profile in the
company on screen, rather than on the permission alone. A superuser satisfies
every `perms.*` check a template makes regardless of group, so the permission by
itself would offer an admin a *Responder* button leading to a page the view
turns them away from.

## The scoring boundary

`apps/surveys` stores **no scoring** — no inverted flags, no
dimensión/dominio/categoría grouping, no threshold tables. `Question.code` is the
stable integration key consumed by the valuation engine, which holds that
configuration as data, keyed by `code`. For NOM-035 that engine lives in
`apps/nom035` (see `docs/platform/nom-035-analytics.md`); a future instrument would
get its own engine app rather than adding scoring here.

## Out of scope

A second survey instrument. The representative-sample math lives in `apps/core`, the
NOM-035 scoring / NDR engine (dimensión/dominio/categoría config and thresholds) in
`apps/nom035`, and the results report in `apps/reports` — all deliberately outside
`apps/surveys`. The survey model is built not to block a second instrument — chiefly via the stable `Question.code` and the survey-agnostic
`visible_when`.
