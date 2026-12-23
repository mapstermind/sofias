"""Sentences and lists the report generates from its data. Pure functions."""

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from apps.core.charts import largest_remainder
from apps.nom035 import _nom035_scoring as cfg
from apps.nom035 import constants as c
from apps.nom035.results import DistributionRow, Guia1, representative_minimum
from apps.reports.content import RECOMMENDATIONS
from apps.reports.snapshot import ReportData

NBSP = " "
HIGH = (c.NDR_ALTO, c.NDR_MUY_ALTO)
RECOMMENDED = (c.NDR_MEDIO, c.NDR_ALTO, c.NDR_MUY_ALTO)


def row_percents(row: DistributionRow) -> dict[str, int]:
    """Largest-remainder percents for a row, as the charts print them."""
    levels = [lvl for lvl, _n in row.counts]
    return dict(zip(levels, largest_remainder([n for _l, n in row.counts])))


def _high_share(row: DistributionRow) -> Fraction:
    counts = dict(row.counts)
    return Fraction(sum(counts[lvl] for lvl in HIGH), row.n) if row.n else Fraction(0)


def high_share_text(row: DistributionRow) -> str:
    """High-level share as the charts print it: summed largest-remainder percents."""
    pct = row_percents(row)
    return f"{sum(pct[lvl] for lvl in HIGH)}{NBSP}%"


def _guia1_percents(g: Guia1) -> tuple[int, int]:
    """(without an ATS, subjected to one) percents, adding up to 100."""
    none, subjected = largest_remainder([g.none, g.subjected])
    return none, subjected


def guia1_shares(g: Guia1) -> tuple[str, str]:
    """An área's Guía I row: the share without an ATS, the share subjected to one."""
    none, subjected = _guia1_percents(g)
    return f"{none}{NBSP}%", f"{subjected}{NBSP}%"


def guia1_lead(g: Guia1) -> str:
    """Everyone who lived an ATS, requiring referral or not, over all respondents."""
    were = "caso fue positivo" if g.subjected == 1 else "casos fueron positivos"
    return (
        f"Del total de encuestas aplicadas, {g.subjected} {were} para Acontecimiento "
        f"Traumático Severo, lo que representa el {_guia1_percents(g)[1]}{NBSP}%."
    )


def guia1_referral(g: Guia1) -> str:
    """The count of people referred, a subgroup of those subjected to an ATS."""
    if g.positive == 1:
        return "1 persona debe ser canalizada para recibir valoración clínica."
    return (
        f"{g.positive} personas deben ser canalizadas para recibir valoración clínica."
    )


def final_sentence(row: DistributionRow) -> str:
    """The calificación final in one sentence; Alto and Muy alto are summed."""
    pct = row_percents(row)
    who = (
        "De 1 trabajador evaluado"
        if row.n == 1
        else f"De los {row.n} trabajadores evaluados"
    )
    high = sum(pct[lvl] for lvl in HIGH)
    return (
        f"{who}, el {pct[c.NDR_NULO]}{NBSP}% presentó niveles de riesgo Nulo, "
        f"{pct[c.NDR_BAJO]}{NBSP}% Bajo, {pct[c.NDR_MEDIO]}{NBSP}% Medio, "
        f"y el restante {high}{NBSP}% Alto o Muy alto."
    )


def representativeness(data: ReportData) -> str:
    """Whether the respondents reach the minimum representative sample, by the same
    calculation as the dashboard's *Mínimo representativo*. No counts; "" when the
    company has no registered workers."""
    minimum = representative_minimum(data.registered)
    if minimum is None:
        return ""
    reaches = data.responded >= minimum
    return (
        "El número de trabajadores que respondieron "
        + ("cumple" if reaches else "no cumple")
        + " con el tamaño mínimo de la muestra representativa, conforme a "
        "[sección X de la NOM-035]."
    )


def elevated_categorias(row) -> list[tuple[str, str, str]]:
    """The chips under an área: (categoría, level, level label) for each categoría
    where someone reached Medio, Alto or Muy alto; empty when there are none."""
    return [(name, lvl, c.NDR_LABELS[lvl]) for name, lvl in row.elevated_categorias]


def method_reference(subsection: str, number: str) -> str:
    """Points a result at the criteria that explain it: a subsection of the method."""
    return (
        "Los rangos que determinan cada nivel de riesgo se detallan en "
        f"«{subsection}», sección {number} (Método utilizado)."
    )


def _leaders(subject: tuple[str, str], rows: Sequence[DistributionRow]) -> str:
    """`subject` is (singular, plural): "La categoría", "Las categorías"."""
    singular, plural = subject
    who = singular if len(rows) == 1 else plural
    verb = "es" if len(rows) == 1 else "son"
    names = [f"{r.label} ({high_share_text(r)})" for r in rows]
    listed = names[-1]
    if names[:-1]:
        # Spanish "y" turns into "e" before an i sound ("e Interferencia").
        joiner = "e" if listed.startswith(("I", "Hi")) else "y"
        listed = f"{', '.join(names[:-1])} {joiner} {listed}"
    colon = ":" if names[:-1] else ""
    return (
        f"{who} con mayor proporción de trabajadores en niveles Alto o Muy alto "
        f"{verb}{colon} {listed}."
    )


def categoria_finding(rows: Sequence[DistributionRow]) -> str:
    """Every categoría tied for the largest exact Alto + Muy alto share."""
    ranked = [r for r in rows if _high_share(r) > 0]
    if not ranked:
        return "Ninguna categoría tiene trabajadores en niveles Alto o Muy alto."
    top = max(_high_share(r) for r in ranked)
    leaders = [r for r in ranked if _high_share(r) == top]
    return _leaders(("La categoría", "Las categorías"), leaders)


def dominio_finding(rows: Sequence[DistributionRow]) -> str:
    """Up to three dominios by Alto + Muy alto share, ties at the cut-off included."""
    ranked = sorted(
        (r for r in rows if _high_share(r) > 0), key=lambda r: -_high_share(r)
    )
    if not ranked:
        return "Ningún dominio tiene trabajadores en niveles Alto o Muy alto."
    cutoff = _high_share(ranked[min(2, len(ranked) - 1)])
    chosen = [r for r in ranked if _high_share(r) >= cutoff]
    return _leaders(("El dominio", "Los dominios"), chosen)


def _dominio_rows(data: ReportData) -> list[DistributionRow]:
    return [d for cat in data.categoria_distribution for d in cat.children]


def levels_present(data: ReportData) -> list[str]:
    rows = [
        *filter(None, [data.final_distribution]),
        *data.categoria_distribution,
        *_dominio_rows(data),
    ]
    reached = {lvl for r in rows for lvl, n in r.counts if n}
    return [lvl for lvl in c.NDR_ORDER if lvl in reached]


def action_criteria(data: ReportData) -> list[tuple[str, str, str]]:
    return [
        (lvl, c.NDR_LABELS[lvl], cfg.action_text(lvl)) for lvl in levels_present(data)
    ]


@dataclass(frozen=True)
class Recommendation:
    level: str
    level_label: str
    text: str


def recommendation(dominio: DistributionRow) -> Recommendation | None:
    """The matrix text for the highest recommended level at least one worker reached."""
    reached = [lvl for lvl, n in dominio.counts if lvl in RECOMMENDED and n]
    if not reached:
        return None
    top = max(reached, key=RECOMMENDED.index)
    return Recommendation(
        level=top,
        level_label=c.NDR_LABELS[top],
        text=RECOMMENDATIONS[dominio.key][top],
    )


def recommendation_list(
    dominios: Sequence[DistributionRow],
) -> list[tuple[str, Recommendation]]:
    """(dominio label, recommendation) for each dominio that reached a recommended
    level: one entry per dominio, in report order."""
    return [(d.label, r) for d in dominios if (r := recommendation(d))]
