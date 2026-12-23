"""Shared importer for the strategic-plan MEAL framework DOCX."""

import re

from django.db import transaction
from django.utils.text import slugify
from docx import Document

from .models import Indicator, IndicatorAnnualTarget, Output, StrategicObjective, StrategicObjectiveIndicator

SO_RE = re.compile(r"^SO\.?\s*(\d+)\s*:\s*(.*)$", re.I | re.S)
OUTPUT_RE = re.compile(r"^(?:key\s+)?(?:output|outreach)\s+(\d+\.\d+)\s*:\s*(.*)$", re.I | re.S)
CODE_RE = re.compile(r"^(\d+(?:\.\d+){1,2})\s*:\s*(.*)$", re.S)


def clean(value):
    return re.sub(r"\s+", " ", (value or "").replace("\xa0", " ")).strip()


def number(value):
    value = clean(value).replace(",", "").replace("%", "")
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def title_from_code(value):
    match = CODE_RE.match(clean(value))
    return (match.group(1), match.group(2).strip()) if match else (None, clean(value))


def extract_years(header_row):
    years = []
    for cell in header_row.cells[4:]:
        value = clean(cell.text)
        if value.lower() == "total":
            break
        if re.fullmatch(r"\d{4}", value):
            years.append(int(value))
    if not years:
        raise ValueError("No annual target year columns were found in the DOCX header.")
    return tuple(years)


def import_strategic_plan(source, *, dry_run=False):
    document = Document(source)
    if not document.tables or len(document.tables[0].rows) < 2:
        raise ValueError("The DOCX does not contain a valid MEAL framework table.")
    rows = document.tables[0].rows
    years = extract_years(rows[1])
    stats = {"strategic_objectives": 0, "so_indicators": 0, "outputs": 0, "indicators": 0, "annual_targets": 0}
    seen = {"strategic_objectives": set(), "so_indicators": set(), "outputs": set(), "indicators": set()}

    with transaction.atomic():
        current_so = None
        current_output = None
        so_next, output_next = {}, {}
        for row_number, row in enumerate(rows):
            cells = [clean(cell.text) for cell in row.cells]
            if row_number < 2 or len(cells) < 5:
                continue
            hierarchy, performance = cells[:2]
            mov, assumptions = cells[2:4]
            if not hierarchy or not performance or hierarchy == performance == mov == assumptions:
                continue
            so_match, output_match = SO_RE.match(hierarchy), OUTPUT_RE.match(hierarchy)
            if so_match:
                so_number, so_title = so_match.groups()
                current_so, _ = StrategicObjective.objects.update_or_create(
                    code=f"SO {so_number}", defaults={"title": clean(so_title), "slug": slugify(f"so-{so_number}")}
                )
                seen["strategic_objectives"].add(current_so.code)
                current_output = None
                so_next.setdefault(current_so.code, 0)
                code, indicator_text = title_from_code(performance)
                if not code:
                    so_next[current_so.code] += 1
                    code = f"{so_number}.{so_next[current_so.code]}"
                else:
                    so_next[current_so.code] = max(so_next[current_so.code], int(code.rsplit(".", 1)[1]))
                so_indicator, _ = StrategicObjectiveIndicator.objects.update_or_create(
                    strategic_objective=current_so, code=code,
                    defaults={"indicator": indicator_text, "means_of_verification": mov, "assumptions": assumptions, "target": number(cells[-1])},
                )
                save_targets(so_indicator, years, cells[4:4 + len(years)], stats)
                seen["so_indicators"].add(code)
                continue
            if output_match:
                output_code, output_title = output_match.groups()
                if current_so is None:
                    raise ValueError(f"Row {row_number + 1}: output appears before a strategic objective.")
                current_output, _ = Output.objects.update_or_create(
                    code=output_code,
                    defaults={"so": current_so, "title": clean(output_title), "slug": slugify(f"output-{output_code}")},
                )
                seen["outputs"].add(output_code)
                output_next.setdefault(output_code, 0)
            if current_output is None:
                continue
            code, indicator_name = title_from_code(performance)
            if code and code.count(".") != 2:
                code = None
            if not code:
                output_next[current_output.code] += 1
                code = f"{current_output.code}.{output_next[current_output.code]}"
            else:
                output_next[current_output.code] = max(output_next[current_output.code], int(code.rsplit(".", 1)[1]))
            indicator, _ = Indicator.objects.update_or_create(
                code=code,
                defaults={"output": current_output, "name": indicator_name, "description": indicator_name, "means_of_verification": mov, "assumptions": assumptions, "target": number(cells[-1]), "slug": slugify(f"indicator-{code}")},
            )
            save_targets(indicator, years, cells[4:4 + len(years)], stats)
            seen["indicators"].add(code)
        if dry_run:
            transaction.set_rollback(True)
    for key, values in seen.items():
        stats[key] = len(values)
    stats["years"] = years
    return stats


def save_targets(owner, years, values, stats):
    lookup = {"strategic_objective_indicator": owner} if isinstance(owner, StrategicObjectiveIndicator) else {"indicator": owner}
    for year, raw in zip(years, values):
        target = number(raw)
        if target is None:
            continue
        IndicatorAnnualTarget.objects.update_or_create(year=year, defaults={"target": target, **lookup}, **lookup)
        stats["annual_targets"] += 1
