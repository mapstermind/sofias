# NOM-035 Results Report

## Status

Current — implemented in `apps/reports`; aggregates in `apps/nom035/results.py`;
pages at `/empresas/<código>/reportes/`.

## What this does

An Administrador writes one **Reporte de resultados** per closed NOM-035 survey
assignment of a company: the platform fills every figure, chart, table and
figure-bearing sentence from the survey data, and the Administrador adds the
facts the platform does not hold — the place of issue, the company's main
activities and headcount by work modality, the evaluator and their cédula, the
client's signatories, conclusions and any extra recommendations. Publishing
freezes the figures; from then on the report downloads as a letter-size PDF,
page for page identical every time, which the Administrador delivers to the
company. Only the Administrador reads the report on the platform
(`can_edit_report`). The report states risk as **distributions of
workers across the five Niveles de Riesgo**, never as a single company level,
and draws the results with the shared SVG chart components of `apps/core`. It
prints no score statistics — mean, median, minimum, maximum — which stay on the
results dashboard.

## Why we're building it

The client keeps a formal results document as evidence of having applied the
Guías de Referencia, and the domain expert named its structure the top priority
(`docs/internal/meetings/20260609_00.md`); the report's sections follow the
order of the client's own template. Hand-assembled reports carry
copy-paste errors — figures in the narrative that disagree with the chart beside
them — which generating every figure-bearing sentence from data removes.

## Scope

**In scope:**

- A `Report` per NOM-035 `SurveyAssignment`: draft / published, a frozen data
  snapshot on publish, Administrador-written fields, and an ordered list of
  client signatories.
- Two `Company` fields: `industry` (actividad principal) and `work_center`
  (centro de trabajo).
- Company-level aggregates in `apps/nom035`: categoría NDR distributions per
  área, and Guía I outcomes per área — every área
  shown, however few workers it has.
- The report's sections, generated sentences, recommendations matrix and fixed
  text, declared as an ordered section registry.
- Administrador pages to list, preview, edit, publish, unpublish and download a
  report, reached from the header's *Reportes* section.
- PDF rendering with WeasyPrint, from the same partials as the screen.

**Out of scope:**

- A per-question (per-item) breakdown.
- The sample prevention policy, the conformity-assessment (audit) table, theory
  chapters and the blank questionnaires as annexes.
- Generating the Plan Bianual de Prevención.
- A named list of workers requiring clinical referral — the platform is
  anonymous.
- Filters (sexo, edad, área, localidad) on the report; it always covers the
  whole assignment.
- A report for any instrument other than NOM-035.
- Report access for the company's own users (Ejecutivo principal or secundario);
  the Administrador delivers the PDF.
- Editing the generated text, the recommendations matrix or the fixed text from
  the platform; they change in code.

## How it works

### Lifecycle

A report has two states.

- **Borrador.** Until the first save, the report page previews the assignment
  with every Administrador field empty, and nothing is stored. The edit form
  opens prefilled with the evaluator and the signatories of the company's most
  recent other report, when there is one; every other field starts empty.
  Saving it creates the report. A draft computes every figure live from the
  current scores, so the preview always shows what publishing would freeze.
- **Publicado.** *Publicar* stores the snapshot, `published_at` and
  `published_by`. The published report renders only from the snapshot, so later
  submissions or a `recompute_nom035_scores` run never change it. Its fields
  cannot be edited: the edit page redirects back with *Retira la publicación del
  reporte para editarlo.* — the Django admin shows a published report and its signatories
  read-only as well. Clicking *Publicar* again on a published report changes
  nothing and says nothing. *Retirar publicación* opens a dialog that asks to
  confirm (*¿Retirar la publicación del reporte?* — *Se descartará la versión
  publicada. El reporte vuelve a ser un borrador hasta que lo publiques de nuevo.*);
  its own *Retirar publicación* discards the snapshot and returns the report to
  Borrador (*Publicación retirada.*).

*Publicar* is refused, with one Spanish message per unmet condition, while any
of these holds:

- the assignment's status is **activa** (only a closed assignment can be
  reported);
- the assignment has no scored questionnaire;
- a required field is empty: lugar de emisión, principales actividades,
  evaluator name, evaluator cédula, conclusiones.

A draft's page lists the same conditions under *Antes de publicar, falta:* above the
report (`publishing.blockers`).

Headcounts, signatories and additional recommendations are optional; an empty
optional block is left out of the report, never printed blank.

### Pages and routes

Administrador — requires `can_edit_report`, held by the Administrador alone:

| Route | Purpose |
|---|---|
| `empresas/<reference_code>/reportes/` | The company's NOM-035 assignments, labelled by their answers' date range (`assignment_label`), each with its report state: *Sin borrador*, *Borrador*, *Publicado*, and its count of scored questionnaires — the frozen count once published |
| `empresas/<reference_code>/reportes/<assignment>/` | The report — live while a draft, frozen once published — under a sticky action bar: *Descargar PDF*, then *Editar* and *Publicar* on a draft or *Retirar publicación* on a published report |
| `…/editar/` | One form, saved with *Guardar reporte*: lugar de emisión, principales actividades, headcount presencial / teletrabajo / híbrido, evaluator and cédula, signatories (puesto and name; ordered rows, addable and removable with *Quitar*), additional recommendations, conclusiones. The five fields *Publicar* needs read *Necesario para publicar.* instead of *(opcional)*: a draft may be saved without them |
| `…/publicar/`, `…/despublicar/` | POST only |
| `…/pdf/` | The PDF; a draft carries a *BORRADOR* watermark on every page |

A non-NOM-035 assignment or another company's assignment is a 404, and any
viewer without `can_edit_report` is refused with a 403. Entry point: the
*Reportes* section of the company navigation (`{% company_nav %}`, see
`design-system.md`), offered to the Administrador on any company.

### Report contents

The table of contents (*Contenido*) follows the portada, on screen and in the
PDF. Sections in order, with the numbers the report prints. **G** = generated
from data, **A** = written by the Administrador, **F** = fixed text.

- **Portada** (unnumbered) — *Reporte de resultados*, *Guías de referencia*,
  *NOM-035-STPS-2018* on three lines; the company's `legal_name` (its `name`
  when blank); lugar de emisión and the publication date (the current date on a
  draft); at the foot, *Implementación externa y apoyo logístico* over the
  company's `name`.

1. **Datos del centro de trabajo** (G) — razón social, domicilio, RFC, centro de
   trabajo, actividad principal; a blank fact prints *—*.
2. **Objetivo** (F) — four paragraphs: the evaluation's aim under the norm,
   what it determines, what the results are for, and that it is no individual
   psychological evaluation or diagnosis. Every paragraph after the first is
   set in from the left margin as a whole (`report-indent`).
3. **Principales actividades** (A) — followed, when any headcount is filled, by
   *Número de trabajadores*: the filled modalities and their total, labelled as
   the figures the company reported.
4. **Selección de la población** (G) — the guías applied (Guía I with Guía II
   for `small`, Guía III for `large`), the application period, then on their
   own lines *Trabajadores registrados* and *Cuestionarios respondidos* with the
   participation percent, then a legend saying whether the respondents reach the
   minimum representative sample (`representativeness`), with no counts and a
   placeholder for the norm's section (*[sección X de la NOM-035]*). The minimum
   is `representative_minimum` over the registered workers, the function behind
   the dashboard's *Mínimo representativo* card.
   The period is the span of the scored questionnaires' completion dates
   (`period_span`) and is printed only when there is one. It makes no claim
   about who was invited.
5. **Clasificación de ítems** (G from the scoring constants, for the applied
   guía only) — the categoría → dominio → dimensión → ítem table and the
   answer-option scoring table.
6. **Resultados**
   1. *Características de quienes respondieron* — sex and age band.
   2. *Participación por área* — a table of each área and how many of its
      workers responded. It shows no result: those follow from 6.3 on.
   3. *Calificación final* — its finding, a pointer to the method, and the
      distribution by level.
   4. *Resultados por categoría* — its finding, a pointer to the method, and the
      distribution by level per categoría.
   5. *Resultados por dominio* — its finding, a pointer to the method, the
      distribution by level per dominio grouped under its categoría, and, at the
      end, *Recomendaciones*: one list with one entry per dominio, each a
      dominio-tier badge for the highest of Medio, Alto and Muy alto that at
      least one worker reached in that dominio, the dominio's name and the
      recommendations-matrix text for that dominio and level (G). A dominio
      with no worker at those levels has no entry.

   Each subject is named once: the section's heading, a categoría's `h4` or a
   dominio's label. Its blocks are captioned by what they show
   (*Distribución por nivel*, `report-caption`).
   6. *Resultados por área* — every área with respondents, as the results
      dashboard's *Por área* draws them: the área's name, a bar of the
      calificación final split by level with the five level percents beneath,
      and the share in Alto o Muy alto on the right. Under the row, when at
      least one worker reached Medio, Alto or Muy alto in a categoría, *Categorías
      en Medio o superior* and one chip per categoría, marked in the color of
      the highest level reached and naming it; an área with none has no chips. The section opens with the caption
      *Calificación final, en Alto o Muy alto a la derecha.* and closes with the
      level legend.
   7. *Guía I* — a lead sentence giving how many respondents lived a severe
      traumatic event (*ATS*) and their share; the company's two groups (*No han
      sido sujetos a un ATS* / *Han sido sujetos a un ATS*, the second
      including everyone referred) in `split_bar`, each segment printing its
      percent, with a 0 / 50 / 100 % scale and a key of percent and count; a
      footnote marked † on the second group gives *N personas deben ser
      canalizadas para recibir valoración clínica*, a count with no percent; then, after
      *Sobre el total de encuestas aplicadas (n), se obtuvieron los siguientes
      resultados:*, a table per área with the share in each group and the number
      of people who must be referred. No names appear.
7. **Criterios de acción** (F, from `action_text`) — the norm's verbatim action
   criteria, only for the levels that at least one worker reached in the final
   score or in any categoría or dominio.
8. **Recomendaciones adicionales** (A) — present only when the Administrador
   wrote some; otherwise the section is left out and the ones after it close
   up.
9. **Conclusiones** (A).
10. **Responsables** — the client's signatories, then under *Implementación
    externa y apoyo logístico* the company's `name`, the evaluator and their
    cédula, and the confidentiality notice (F) with the company's `name` filled
    in.
11. **Anexo** — glossary and Ley Federal del Trabajo articles 43 and 473–475
    (F), and *Método utilizado* (G from the scoring constants, for the applied
    guía only): the final, categoría and dominio threshold tables.

Numbers above are those of a report with *Recomendaciones adicionales*; without
that section the later ones close up by one. The pointers in 6.3 to 6.5 read
*Los rangos que determinan cada nivel de riesgo se detallan en «Calificación
final del cuestionario» (or *por categoría*, *por dominio*), sección N (Método
utilizado).* and take N from the registry, never from the text. They are set as
footnotes (`report-footnote`: small type, a short rule above, left-aligned) at the
end of each section.

Each results section that has no scored questionnaire prints *Aún no hay cuestionarios valorados en esta encuesta.*

Counting follows the results dashboard (*Who is counted*): respondents are the
assignment's scored questionnaires; *registrados* are every colaborador profile
of the company, activated or not, as on the results dashboard's Participación
card; age is
computed on the day the data is built and frozen with the snapshot.
Distributions and percent rounding (largest remainder) are the dashboard's.

### Generated findings

Pure functions in `apps/reports/text.py`, in Spanish. Each finding is one
sentence, set as body prose. Every share is the row's largest-remainder
percents — the same figures the chart beside it prints. Ranking and ties are
decided on the exact fractions.

- **Calificación final** (`final_sentence`) — *"De los N trabajadores
  evaluados, el a % presentó niveles de riesgo Nulo, b % Bajo, c % Medio, y el
  restante d % Alto o Muy alto."* (*"De 1 trabajador evaluado"* for a single
  worker). A level with nobody in it prints 0 %.
- **Categoría** (`categoria_finding`) — *"La categoría con mayor proporción de
  trabajadores en niveles Alto o Muy alto es X (a %)."* Tied categorías are
  listed, each with its own share, after *"Las categorías … son:"*. When no
  categoría has a worker at Alto or above, the sentence says so.
- **Dominio** (`dominio_finding`) — the same shape for up to three dominios
  with the largest Alto plus Muy alto share, ties at the cut-off included,
  skipping any at 0 %.

A list joins its last item with *y*, or *e* before an *i* sound.

Findings name categorías and dominios only, never an área.
`recommendation(dominio)` returns the level, its label and the matrix text for
the highest recommended level the dominio row reached; `recommendation_list`
gathers one per dominio for the end of 6.5. `method_reference` writes the
pointers at the method, and `elevated_categorias` the line under an área in 6.6.

### Section registry

`apps/reports/sections.py` declares the report as one ordered tuple,
`REGISTRY`. Each `Section` has a key, a title, a partial template, a function
building that section's context from a `ReportContext` (the report, its data,
the draft flag, the issue date and the signatories), and optional children
(*Resultados* holds its seven). Numbers derive from position: every titled
section is numbered, the untitled portada is not. The screen, the PDF and the
table of contents all iterate the registry through `templates/reports/_document.html`,
so reordering, removing or adding a section is a registry change plus a
partial. The screen and the PDF share every partial. A section's
`break_before` flag makes it start a new page in the PDF (see *PDF*); its
`shown` predicate, given the `ReportContext`, leaves it out of the rendered
report and the numbering when false.

### Snapshot

The snapshot stores **data**, not rendered output: `ReportData`
(`apps/reports/snapshot.py`) — the company facts printed on the report, the
variant and its label, the period label, registered, responded and
participation, the computation date, the sex and age slices, the participation
rows, the final and categoría distributions (dominios as their children), the
área rows with their Guía I counts, the categorías each participation row
reached Medio or above in, and the company's Guía I counts. `dump` and `load` round-trip exactly, so a draft and a
published report render through the same dataclasses. Generated sentences, the
levels for *Criterios de acción*, the recommendations matrix and fixed text
render from the snapshot at view time, so a published report's figures never
change while a wording correction in code reaches it too. A change to the
snapshot's shape is not migrated; the report is unpublished and published again.

### Small groups

The report is computed with the whole assignment and shows every área, however
few workers it has: the small-group rule belongs to the results page, whose
viewers are company users. It affects per-área content only: the participation
table (6.2), the área rows (6.6) and the per-área Guía I table (6.7). Company-wide sections use the whole assignment.

### Visual design

**Finding first, chart as evidence.** Each results section with a finding opens
with its generated finding, a sentence of body prose, then the chart, then the
footnotes. The five-level NDR palette is the
only meaning-bearing color and appears only where a risk level is meant. It
has two tiers: categorías and the final score draw in the base tier, dominios
in a deeper variant of the same five levels, so a reader can tell a dominio's
level from a categoría's at a glance.

| Level | Categoría and final | Dominio |
|---|---|---|
| Nulo | `#D1D5DB` | `#9CA3AF` |
| Bajo | `#22C55E` | `#4A8039` |
| Medio | `#F59E0B` | `#CA9429` |
| Alto | `#F97316` | `#B5531F` |
| Muy alto | `#EF4444` | `#7A1010` |

Dominio marks — the 6.5 columns, the recommendation badges and left rules, the annex's dominio threshold headers — use the dominio
tier; everything else uses the base tier. Categoría badges are tinted; dominio
badges are solid, with white text on Bajo, Alto and Muy alto and `#111827` on
Nulo and Medio. Every block of colored marks closes with the legend of its
tier; 6.5's is headed *Dominios*.

- **Type.** One family, Figtree, the application's typeface, for everything.
  Weight, size and measure tell the roles apart: headings at 600–700; prose
  (findings, Administrador text, fixed text) at 400, 1rem, line-height 1.6,
  measure about 66 characters, justified with Spanish hyphenation, as are the
  glossary definitions and the confidentiality notice; the razón social on the cover
  at 700, 2.5rem, tightly tracked. Sentence case; no all-caps labels. The font
  is bundled under `static/fonts/figtree/` (SIL Open Font License) so screen
  and PDF match.
- **Color.** White sheet; ink, secondary text and rules from the
  palette's `neutral-900`, `neutral-600` and `neutral-200`; the palette's
  `primary-600` only for navigational structure — section numbers, table of
  contents, running header (see [design-system.md](design-system.md)).
- **Cover.** Typographic only: the title on three lines, the razón social as the
  largest element, place and date, the company's `name` at the foot. No risk
  colors.

The report partials carry only `report-*` classes, defined in plain CSS:

| File | Holds |
|---|---|
| `static/css/report.css` | The fonts and every report class, phone first |
| `static/css/report-wide.css` | The wide layout: real tables, two-column people lists |
| `static/css/report-print.css` | Paged media; the PDF only |

The screen page links `report-wide.css` with `media="print, (min-width: 768px)"`.
The PDF links it unconditionally: WeasyPrint matches no width media feature and
discards a media list that contains one, so no breakpoint applies in the PDF
and the letter page always gets the wide layout. The page chrome around the
report (header, action bar, messages) is the app's Tailwind.

Chart placement uses the shared SVG template tags and geometry
(`apps/core/templatetags/charts.py`, `apps/core/charts.py`) through
report-specific partials in `templates/reports/sections/results/` — never the
results page's partials, which carry filter, disclosure and fragment logic:

| Section | Components |
|---|---|
| 5 Clasificación de ítems | numeric tables |
| 6.1 Características | `split_bar` (sex), `column_chart` (age), stacked at full width |
| 6.2 Participación | table: área, respondieron |
| 6.3 Calificación final | `level_columns` (lg) |
| 6.4 Categoría | `level_columns` (md) per categoría |
| 6.5 Dominio | per dominio under its categoría: `level_columns` (sm) in the dominio tier; always expanded; a *Dominios* legend; at the end, each recommendation as a solid dominio-tier badge and the matrix text with a left rule in the dominio tier |
| 6.6 Por área | one row per área: name, `stacked_bar` of the calificación final with the level percents and swatches beneath, the Alto o Muy alto share, and the categoría chips; the NDR legend |
| 6.7 Guía I | lead sentence, `split_bar` for the company with the † referral footnote, table per área (two shares and a count) |
| 7 Criterios de acción | NDR badge and text, with a left rule in the level's color |
| Anexo, Método | numeric tables; threshold header cells carry a bar in each level's color — the dominio table in the dominio tier |

### On a phone

One column at 360 px. A 6.6 row puts the área's name beside its Alto o Muy alto
share, with the bar and level percents below. The Guía I
per-área table becomes stacked rows — one block per área, each value labelled. The two-column
tables (Datos del centro de trabajo, Número de trabajadores) stay tables: they
fit at 360 px. Signatories list in one column; the action bar wraps. The PDF
keeps the letter-page layout.

### PDF

`render_report_pdf(report)` (`apps/reports/pdf.py`) renders the registry inside
the standalone `templates/reports/base_report.html` via `report_pdf.html` (no
app chrome, no action bar). The document links `output.css`, `report.css`,
`report-wide.css` and `report-print.css` relative to a fictitious `BASE_URL`;
`ReportURLFetcher` resolves those links through Django's static finders and
refuses every other URL — no network, no request to the app itself. One
`FontConfiguration` is passed to `write_pdf`, so the `@font-face` rules apply
and both families are embedded as subsets. The response is `application/pdf`,
an attachment named `reporte-nom035-<reference_code>-<yyyy-mm>.pdf` (the month
of publication, or the current month for a draft), generated synchronously per
request without caching. WeasyPrint loads only when a PDF is requested.

WeasyPrint ignores Tailwind's `fill-*` classes, so the chart components also
carry each mark's color as a hex `fill` attribute and give their `<text>` a
`font-family` attribute; on screen the classes win.

Paged media (`report-print.css`):

- letter size; a running header with the razón social, set from the cover, and a
  footer *Página N de M*, both from page 2;
- the portada alone on page 1, the table of contents from page 2, with dotted
  leaders and page numbers from `target-counter()`;
- a new page after the portada and after the table of contents;
- a new page for every section whose registry entry sets `break_before`:
  *Principales actividades*, *Clasificación de ítems*, *Resultados*, 6.4 to 6.7, and every numbered
  section from *Criterios de acción* to *Anexo* — so *Datos del centro de
  trabajo* and *Objetivo* share a page;
- inside 6.5, each categoría's dominios are a `report-page-group`, and every
  group after the first starts a new page, so the first follows its section
  heading; 6.4's categorías follow one another;
- 6.3 as a whole, its heading, sentence and chart, stays on one page;
- charts, categoría groups, participation rows, criteria and
  table rows never split;
  table headers repeat;
- drafts carry a fixed-position *BORRADOR* watermark, repeated on every page.

A WeasyPrint failure surfaces as a logged 500.

## Schema

| Model | Field | Notes |
|---|---|---|
| `accounts.Company` | `industry` | actividad principal; blank allowed |
| | `work_center` | centro de trabajo; blank allowed |
| `reports.Report` | `assignment` | OneToOne → `SurveyAssignment` |
| | `status` | `draft` / `published` |
| | `snapshot` | JSON; null while a draft |
| | `published_at`, `published_by` | null while a draft |
| | `issued_in` | lugar de emisión |
| | `activities_summary` | principales actividades |
| | `headcount_in_person`, `headcount_home_office`, `headcount_hybrid` | nullable positive integers; `headcount_total` sums the filled ones |
| | `evaluator_name`, `evaluator_license` | evaluator and cédula |
| | `additional_recommendations`, `conclusions` | text |
| | `created_at`, `updated_at` | |
| `reports.ReportSignatory` | `report`, `title`, `name`, `order` | the client's signatories, ordered by `order` |

The confidentiality notice (with the company's `name` filled in at render),
the recommendations matrix (keyed by the engine's dominio keys, covering both
variants), the glossary, the Ley Federal del Trabajo articles and the Objetivo
are constants in `apps/reports/content.py`, transcribed from the
client's report template (*Ejemplo Reporte Resultados*) and risk-interpretation
note (*Interpretación de Riesgo*), both kept in the project's shared Drive.

## Where the code lives

| Path | Holds |
|---|---|
| `apps/nom035/results.py` | `report_results` and its dataclasses (`ReportResults`, `AreaResults`); `period_span`, `local_date` |
| `apps/nom035/_nom035_scoring.py` | `action_text`, the norm's action criteria |
| `apps/reports/models.py` | `Report`, `ReportSignatory` |
| `apps/reports/snapshot.py` | `ReportData`, building it from the aggregates, `dump`/`load`, `data_for` |
| `apps/reports/publishing.py` | `blockers`, `publish`, `unpublish` |
| `apps/reports/sections.py` | the section registry, `context_for`, `render_sections`, the annex's method tables |
| `apps/reports/text.py` | generated findings, action criteria, recommendations |
| `apps/reports/content.py` | recommendations matrix, confidentiality notice, glossary, LFT, Objetivo |
| `apps/reports/pdf.py` | `render_report_pdf`, `ReportURLFetcher`, the filename |
| `apps/reports/views.py`, `urls.py`, `forms.py`, `admin.py` | pages, publish/unpublish, the edit form and signatory formset, the Django admin |
| `templates/reports/` | the list, detail and form pages, `_document.html`, `base_report.html`, `report_pdf.html`, `sections/` partials |
| `static/css/report.css`, `report-wide.css`, `report-print.css` | the report's plain CSS |
| `static/fonts/figtree/` | Figtree variable TTF and `OFL.txt` |

`apps/reports` is registered as `apps.reports` (label `reports`, *Reportes* in
the admin) with Spanish model metadata.

## Key decisions

- Decision: Dominios draw in a deeper tier of the risk palette; categorías and
  the final score in the base tier.
  Reason: Readers move between categoría and dominio charts constantly, and the
  tier tells them which one they are reading. The dominio hexes are validated
  (OKLab ΔE ×100): adjacent dominio levels at least 16.5 apart in normal vision
  and 11.4 under protan/deutan simulation, every mark at least 2.5:1 on white.
  Medio is the closest pair across tiers (ΔE 7.8), so the tier is never carried
  by color alone: the legend names it and dominio badges are solid.

- Decision: Risk is stated as the distribution of workers across levels, with no
  company verdict; the report prints no score statistics.
  Reason: The norm assigns levels to workers only. Mean, median and range are
  not shared with the client; they stay on the results dashboard.
- Decision: Criterios de acción appear for every level any worker reached.
  Reason: The norm's analysis is per worker; a minimum share would hide
  individual workers at Muy alto.
- Decision: Recommendations close 6.5 as one list, one entry per dominio at the
  highest of Medio, Alto and Muy alto it reached.
  Reason: Recommendations between the charts break up the comparison the charts
  invite, and the highest level's text already covers the lower ones.
- Decision: Guía I shows two groups, and those referred are counted inside the
  second.
  Reason: The expert reads a result as "has lived an ATS or not"; the referral
  is a subgroup, so it is a count under the second group, not a third share.
- Decision: The item classification precedes the results.
  Reason: The reader learns how items are grouped and scored before meeting the
  figures built on them.
- Decision: Rankings in generated findings use Alto plus Muy alto.
  Reason: The norm calls for a categoría and dominio analysis at both levels.
- Decision: A finding prints the chart's largest-remainder percents and ranks
  on exact fractions.
  Reason: The finding must never disagree with the chart beside it, and
  rounding must not decide which categoría or dominio leads.
- Decision: A finding is one sentence in body prose.
  Reason: The expert reads the report as a formal document, where results are
  stated in running text beside their chart.
- Decision: Figure-bearing text is generated and not editable; the
  Administrador writes separate fields.
  Reason: Hand-edited figures drift from the data beside them.
- Decision: Publishing freezes a data snapshot, and only a closed assignment can
  be published.
  Reason: A delivered report must not change when submissions arrive or scores
  are recomputed.
- Decision: The snapshot stores data, not rendered HTML.
  Reason: The report's structure is expected to be revised; data can be
  re-rendered through new templates.
- Decision: Facts are stored where they stay true — industry and work centre on
  `Company`; headcount, signatories and evaluator on `Report`.
  Reason: Round-specific facts on `Company` would rewrite older reports.
- Decision: Only an Administrador reads reports, through the `can_edit_report`
  permission, which only the Administrador group holds.
  Reason: The report shows every área without small-group suppression, so it
  goes to the company as a PDF the Administrador delivers.
- Decision: The report shows every group, preview included.
  Reason: One frozen version per report, and the Administrador writes against
  the figures the client receives.
- Decision: WeasyPrint renders the PDF server-side from the screen partials.
  Reason: A real download, identical every time, with paged-media headers,
  footers and page numbers, without shipping a browser.
- Decision: The report is styled by plain CSS — `report.css`, `report-wide.css`
  and the PDF-only `report-print.css` — and charts carry hex `fill` attributes;
  the PDF also loads `output.css` for the chart components' layout. The font
  is the Figtree variable TTF, declared with one `@font-face` per weight.
  Reason: WeasyPrint ignores Tailwind's `fill-*` utilities, matches no width
  media query, and rejects a `font-weight` range; bundled fonts keep the PDF
  independent of the server's installed fonts.
- Decision: Draw with the shared SVG chart tags and geometry, not the results
  page's partials.
  Reason: The results page draws its main chart and bars in HTML and CSS for
  the screen, which the PDF renderer cannot reproduce, so the two evolve
  independently.
- Decision: Where the template names the implementing business, the report
  prints the client company's `name`.
  Reason: Decided with the product owner; the platform already shows that name
  everywhere.
- Decision: Recommendations matrix and fixed text are code constants.
  Reason: They are consultancy content shared by every report, revised by
  developers.

## Open questions

- The minimum-sample legend in section 4 prints the placeholder *[sección X de la
  NOM-035]*. It needs the section number before a report is delivered to a client.

## Linked ADRs

- [ADR-0003 — per-instrument survey-processing apps](../adr/adr-0003-per-instrument-survey-processing-apps.md)
  — the report is NOM-035-specific and its aggregates belong to `apps/nom035`.
