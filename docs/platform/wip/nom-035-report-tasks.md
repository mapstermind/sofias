# nom-035-report — SME revisions, round 1

## What changes

The subject-matter expert's first review of the report
(`sme-report-notes.md`, alongside this file) changes these sections, on screen and in the PDF:

- **2. Objetivo**:
  - the fixed objective text replaces the placeholder;
  - paragraphs 2–4 are indented.
- **4. Selección de la población**:
  - *Trabajadores registrados* counts every colaborador profile of the company, not only activated accounts;
  - registered, responded and percent each sit on their own line.
- **5.1**: retitled *Características de quienes respondieron*.
- **5.2 Participación por área**: only how many responded per área, as a table. No results ahead of time, no legend,
  no footnote.
- **5.6 Resultados por área**:
  - takes over 5.2's rows: the bar of the calificación final, the level percents, and the Alto o Muy alto share;
  - lists only áreas where at least one respondent reached Medio, Alto or Muy alto;
  - has no respondent counts;
  - carries the dashboard's caption *Calificación final, en Alto o Muy alto a la derecha.* and the level legend;
  - the per-área categoría charts go, and `AreaResults.categorias` goes with them. This is a snapshot shape change:
    republish.
- **5.7 Guía I**:
  - the new outcome labels (*No se identificó la presencia de un ATS* / *Han sido sujetos a un ATS* / *Requieren apoyo
    psicológico*);
  - a lead sentence with the ATS count and percent;
  - an intro line above the table;
  - per-área table: % without ATS, % subjected to ATS, count requiring support.
- **Platform-wide**: *valoración clínica* becomes *apoyo psicológico* in every user-facing string. The `Guia1.slices`
  labels are shared, so the dashboard's Guía I card and the employee detail alert change too. This is deliberate; it is
  recorded in `docs/internal/reporte-nom035-notas-tablero.md`.

Out of this round: 5.3 (the finding's font and the four-way split) waits on the SME.

**Live doc sections made wrong:** `nom-035-report.md`, *Sections* 2, 4, 5.1, 5.2, 5.6 and 5.7; the chart table; the
snapshot paragraph on per-área figures; the Objetivo open question.

**Wording in other docs:**
- `nom-035-results-dashboard.md`, `nom-035-analytics.md` and `nom-035-valoracion-supuestos.md` (Guía I wording);
- the `localization.md` glossary;
- `reporte-nom035-estructura.md`.

**ADRs:** none touched.

## Tasks

- [x] SME notes document `docs/internal/reporte-nom035-notas-tablero.md`
- [x] Objetivo: `content.OBJECTIVE`, section indent (test_content, test_sections)
- [x] Población: `report_results.registered` counts all profiles (test_report_results); copy and line breaks
  (test_sections)
- [x] 5.1 title
- [x] 5.2 table of área / respondieron (test_results_sections)
- [x] 5.6 filtered rows, caption, legend; drop `AreaResults.categorias` (test_results_sections, test_report_results,
  test_snapshot)
- [x] Guía I labels in `Guia1.slices`; *apoyo psicológico* in dashboard card and employee detail (apps/core tests)
- [x] 5.7 lead, intro, table (test_text, test_results_sections)
- [x] `ruff`, full `pytest`, render the PDF
- [ ] Check the screen at 360px (human, in the browser)
- [x] Docs: rewrite `nom-035-report.md` in present tense; update `apps/reports/CLAUDE.md`, `reporte-nom035-estructura.md`
  and the Guía I wording in the other platform docs and the glossary

## What changes — round 2

- **2. Objetivo:** paragraphs 2–4 are indented as a whole, not just their first line.
- **PDF:** *Principales actividades* starts a new page, so Datos and Objetivo share a page.
- **5.3:** the finding splits Nulo and Bajo, giving four rows: Nulo, Bajo, Medio, Alto o Muy alto. No other place in
  the platform joins Nulo and Bajo.
- **5.6:** an opening sentence says only áreas with someone at Medio, Alto or Muy alto are listed.
- **Dashboard Participación** counts the whole roster (`Results.registered`), labelled *Registrados*, like the report's
  section 4. People who have not activated have no área, sexo or date of birth, so they count only in the unfiltered
  total. Per-área *N* is unchanged in practice.
- **SME notes:** questions 1 and 2 are answered yes; question 6 (5.3) is removed.

**Live doc sections made wrong:**
- `nom-035-results-dashboard.md`: Participación, *Por área* counting, queries.
- `nom-035-report.md`: Objetivo, findings, PDF page breaks, 5.6.

## Tasks — round 2

- [x] Tests: finding rows, 5.6 sentence, indent rule, page breaks, `Results.registered`, participation card and copy
- [x] Implement; `ruff`, full `pytest`; render the PDF
- [ ] Check the dashboard's Participación card and the report at 360px (human, in the browser)
- [x] Docs: dashboard and report feature docs, `reporte-nom035-estructura.md`, SME notes

## What changes — round 4 (client feedback, 22 Dec)

1. **4. Selección de la población:** a legend says whether the respondents reach the minimum representative sample,
   by `representative_minimum` (moved to `apps/nom035/results.py`; the dashboard card calls it too). Placeholder
   *[sección X de la NOM-035]*.
2. **6.3–6.5:** a line pointing at the method's subsection, with the *Anexo*'s number from the registry
   (`numbers_for`).
3. **6.5:** recommendations leave the dominio charts and close the section as one list, one entry per dominio at its
   highest recommended level.
4. **6.6:** every área with respondents; a line names the categorías where someone reached Medio or above
   (`ParticipationRow.elevated_categorias`, a snapshot shape change: unpublish and republish).
5. **New section 5, *Clasificación de ítems*:** the taxonomy and answer-scoring tables leave *Anexo › Método utilizado*;
   later sections shift by one.
6. **Guía I wording, platform-wide:** *No han sido sujetos a un ATS* / *Han sido sujetos a un ATS* /
   *Deben ser canalizados para recibir valoración clínica*; replaces the *apoyo psicológico* wording.
7. **Guía I grouping:** two groups (`Guia1.slices`), the referred counted inside the second, plus a referral count
   line. Dashboard card and report.

**Live doc sections made wrong:** `nom-035-report.md` (contents, findings, charts, PDF, decisions),
`nom-035-results-dashboard.md` (Guía I card), `nom-035-analytics.md`, `localization.md` (glossary).

## Tasks — round 4

- [x] Tests and implementation for items 1–7; `ruff`, full `pytest`; render the PDF
- [x] UI pass: categoría chips, footnote pointers, `split_bar` for Guía I, † referral note
- [ ] Check the report and the dashboard's Guía I card at 360px (human, in the browser)
- [x] Docs: report and dashboard feature docs, glossary, `reporte-nom035-estructura.md`, SME notes
