#!/usr/bin/env python3
"""Fill a language-matched report template from a JSON facts file and validate it."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_PATHS = {
    "en": REPO_ROOT / "templates" / "report.md",
    "zh": REPO_ROOT / "templates" / "report.zh.md",
}

CANONICAL_VERDICTS = {
    "worth a small-scale test",
    "reject",
    "insufficient evidence — stop for now",
}

VERDICT_ALIASES = {
    "worth a small-scale test": "worth a small-scale test",
    "reject": "reject",
    "insufficient evidence — stop for now": "insufficient evidence — stop for now",
    "insufficient evidence – stop for now": "insufficient evidence — stop for now",
    "insufficient evidence - stop for now": "insufficient evidence — stop for now",
    "值得小规模测试": "worth a small-scale test",
    "淘汰": "reject",
    "证据不足先停": "insufficient evidence — stop for now",
}

VERDICT_DISPLAY = {
    "en": {
        "worth a small-scale test": "worth a small-scale test",
        "reject": "reject",
        "insufficient evidence — stop for now": "insufficient evidence — stop for now",
    },
    "zh": {
        "worth a small-scale test": "值得小规模测试",
        "reject": "淘汰",
        "insufficient evidence — stop for now": "证据不足先停",
    },
}

MODE_DISPLAY = {
    "en": {"recommend": "recommend", "reverse": "reverse", "backtest": "backtest"},
    "zh": {"recommend": "推荐选品", "reverse": "反推评估", "backtest": "回测"},
}

REQUIRED_FIELDS = (
    "mode",
    "verdict",
    "rationale",
    "pain",
    "demand",
    "form",
    "logistics",
    "vacuum",
    "competitors",
    "positioning",
    "desk",
    "suppliers",
    "test",
    "gaps",
    "sources",
    "inputs",
    "markets",
)

SECTION_KEYS = (
    "gate0",
    "pain",
    "demand",
    "form",
    "logistics",
    "vacuum",
    "competitors",
    "positioning",
    "desk",
    "suppliers",
    "test",
    "gaps",
    "sources",
)

GATE_NUMBERS = ("0", "1", "2", "3", "4", "5", "6", "7", "8", "8b", "9")
LEGACY_GATE_ALIASES = {"8a": "8"}
STATUSES_COMMON = {"pass", "fail", "unverified", "not_evaluated"}
STATUSES_GATE7 = {"complete", "incomplete", "not_evaluated"}
STATUSES_GATE0 = {"complete", "incomplete", "unverified", "fail", "not_evaluated", "skipped"}
# Gate 5 is a scoring input, not a pass/fail gate (SKILL.md v2.2.1): complete/partial.
# Legacy pass/fail/unverified stay accepted so older facts files still validate.
STATUSES_GATE5 = {"complete", "partial", "pass", "fail", "unverified", "not_evaluated"}
STATUSES_GATE8B = {"pending", "complete", "fail", "not_evaluated", "not_sent"}
STATUSES_GATE9 = {"pass", "fail", "unverified", "not_evaluated", "entered", "not_entered"}

NOT_EVALUATED_PREFIX = "Not evaluated — stopped at gate"


def load_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("facts file must be a JSON object")
    return data


def normalize_verdict(value: object) -> str:
    text = " ".join(str(value or "").strip().split())
    if text in VERDICT_ALIASES:
        return VERDICT_ALIASES[text]
    collapsed = (
        text.replace("–", "-")
        .replace("—", "-")
        .replace("−", "-")
    )
    for raw, canonical in VERDICT_ALIASES.items():
        if raw.replace("–", "-").replace("—", "-").replace("−", "-") == collapsed:
            return canonical
    return text


def as_inline(value) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        parts = [as_inline(item) for item in value if as_inline(item)]
        return "; ".join(parts)
    if isinstance(value, dict):
        parts = []
        for key, item in value.items():
            rendered = as_inline(item)
            if rendered:
                parts.append(f"{_label(key)}: {rendered}")
        return "; ".join(parts)
    return str(value).strip()


def _label(key: str) -> str:
    return str(key).replace("_", " ")


def as_block(value) -> str:
    if value is None:
        return "Unverified."
    if isinstance(value, list):
        items = [item for item in value if as_inline(item) or isinstance(item, (list, dict))]
        if not items:
            return "Unverified."
        lines: list[str] = []
        for item in items:
            if isinstance(item, dict):
                lines.append(f"- {as_inline(item)}")
            elif isinstance(item, list):
                lines.append(f"- {as_inline(item)}")
            else:
                lines.append(f"- {str(item).strip()}")
        return "\n".join(lines)
    if isinstance(value, dict):
        if not value:
            return "Unverified."
        if set(value.keys()) <= {"status", "stopped_at", "note"} and value.get("status") in {
            "not_evaluated",
            "skipped",
            "not_entered",
        }:
            note = str(value.get("note") or "").strip()
            if note:
                return note
            stopped = value.get("stopped_at")
            if stopped is not None:
                return f"{NOT_EVALUATED_PREFIX} {stopped}"
            if value.get("status") == "skipped":
                return "Skipped — a category, audience, or pain was already given."
            if value.get("status") == "not_entered":
                return "Not entered."
            return f"{NOT_EVALUATED_PREFIX} ?"
        lines = []
        for key, item in value.items():
            if isinstance(item, list):
                rendered = as_block(item)
                if "\n" in rendered:
                    lines.append(f"- {_label(key)}:")
                    for row in rendered.splitlines():
                        lines.append(f"  {row}")
                else:
                    lines.append(f"- {_label(key)}: {rendered.removeprefix('- ')}")
            elif isinstance(item, dict):
                lines.append(f"- {_label(key)}:")
                for row in as_block(item).splitlines():
                    lines.append(f"  {row}")
            else:
                text = str(item).strip() if item is not None else ""
                lines.append(f"- {_label(key)}: {text if text else 'Unverified.'}")
        return "\n".join(lines) if lines else "Unverified."
    text = str(value).strip()
    return text if text else "Unverified."


def is_blank(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, list):
        return not any(not is_blank(item) for item in value)
    if isinstance(value, dict):
        return not any(not is_blank(item) for item in value.values())
    return False


def nested_get(data: dict, *keys: str):
    for key in keys:
        if key in data and not is_blank(data[key]):
            return data[key]
    positioning = data.get("positioning")
    if isinstance(positioning, dict):
        for key in keys:
            if key in positioning and not is_blank(positioning[key]):
                return positioning[key]
    return None


def normalize_gate_key(number: object) -> str:
    key = str(number).strip().lower()
    return LEGACY_GATE_ALIASES.get(key, key)


def alias_keys(number: str) -> list[str]:
    number = normalize_gate_key(number)
    keys = [number]
    for alias, canonical in LEGACY_GATE_ALIASES.items():
        if canonical == number and alias not in keys:
            keys.append(alias)
    return keys


def lookup_raw(gates: dict, number: str):
    for key in alias_keys(number):
        if key in gates:
            return gates[key]
        if key.isdigit() and int(key) in gates:
            return gates[int(key)]
    return None


def lookup_status(gates: dict, number: str) -> str:
    raw = lookup_raw(gates, number)
    if raw is None:
        return ""
    if isinstance(raw, dict):
        return str(raw.get("status") or "").strip().lower()
    return str(raw or "").strip().lower()


def allowed_statuses(number: str) -> set[str]:
    number = normalize_gate_key(number)
    if number == "0":
        return STATUSES_GATE0
    if number == "5":
        return STATUSES_GATE5
    if number == "7":
        return STATUSES_GATE7
    if number == "8b":
        return STATUSES_GATE8B
    if number == "9":
        return STATUSES_GATE9
    return STATUSES_COMMON


def section_is_not_evaluated(value) -> bool:
    text = as_block(value)
    return text.startswith("Not evaluated") or text.startswith("未评估")


def _status_text(raw) -> str:
    if isinstance(raw, dict):
        return str(raw.get("status") or "").strip().lower()
    return str(raw or "").strip().lower()


def normalize_facts(data: dict) -> dict:
    """Accept older field names: compliance, 8a, shelf_price_sketch, desk.trademark_search."""
    if "desk" not in data and "compliance" in data:
        data["desk"] = data["compliance"]
    gates = data.get("gates")
    if isinstance(gates, dict):
        if "8" not in gates and "8a" in gates:
            gates["8"] = gates["8a"]
    desk = data.get("desk")
    if isinstance(desk, dict):
        sketch = desk.get("shelf_price_sketch")
        if is_blank(desk.get("competitor_price_benchmark")) and not is_blank(sketch):
            desk["competitor_price_benchmark"] = sketch
            desk.pop("shelf_price_sketch", None)
        elif not is_blank(desk.get("competitor_price_benchmark")) and desk.get(
            "competitor_price_benchmark"
        ) == sketch:
            desk.pop("shelf_price_sketch", None)
        trademark = desk.pop("trademark_search", None)
        if not is_blank(trademark):
            launch = data.get("brand_launch")
            if is_blank(launch):
                data["brand_launch"] = {
                    "trademark_search": trademark,
                    "note": (
                        "Moved from desk notes. Official trademark search is "
                        "optional, happens after a product is picked, and does "
                        "not affect the selection verdict."
                    ),
                }
            elif isinstance(launch, dict) and is_blank(launch.get("trademark_search")):
                launch["trademark_search"] = trademark
            elif isinstance(launch, str):
                data["brand_launch"] = {
                    "note": launch,
                    "trademark_search": trademark,
                }
    return data


TIERS = {"T1", "T2", "T3"}
CONFIDENCE_ALIASES = {
    "high": "high", "medium": "medium", "low": "low",
    "高": "high", "中": "medium", "低": "low",
}
CONFIDENCE_DISPLAY = {
    "en": {"high": "high", "medium": "medium", "low": "low"},
    "zh": {"high": "高", "medium": "中", "low": "低"},
}
# SKILL.md §6 weights
SCORECARD_WEIGHTS = {
    "pain_margin": 0.25,
    "demand_margin": 0.20,
    "differentiation": 0.20,
    "competition": 0.10,
    "economics": 0.25,
}
EVIDENCE_LEVELS = {"S", "A", "B", "C", "X"}


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value == value and abs(value) != float("inf")


def _scorecard_dimensions(scorecard: dict) -> dict:
    dims = scorecard.get("dimensions")
    if isinstance(dims, dict):
        return dims
    return {k: scorecard[k] for k in SCORECARD_WEIGHTS if k in scorecard}


def _dimension_score(value):
    if isinstance(value, dict):
        return value.get("score")
    return value


def validate_new_fields(data: dict, errors: list[str]) -> None:
    """Optional v2.2.1 fields: absent is fine (old facts), present must be well-formed."""
    if "tier" in data and data["tier"] is not None:
        if not isinstance(data["tier"], str) or data["tier"].strip().upper() not in TIERS:
            errors.append("tier must be one of: T1, T2, T3")
    for key in ("threshold_version", "core_keyword", "capability"):
        if key in data and data[key] is not None:
            if not isinstance(data[key], str) or not data[key].strip():
                errors.append(f"{key} must be a non-empty string")
    if "confidence" in data and data["confidence"] is not None:
        value = data["confidence"]
        if not isinstance(value, str) or value.strip().lower() not in CONFIDENCE_ALIASES and value.strip() not in CONFIDENCE_ALIASES:
            errors.append("confidence must be one of: high, medium, low (or 高/中/低)")

    scorecard = data.get("scorecard")
    if scorecard is not None:
        if not isinstance(scorecard, dict):
            errors.append("scorecard must be an object")
        else:
            dims = _scorecard_dimensions(scorecard)
            if "dimensions" in scorecard and not isinstance(scorecard["dimensions"], dict):
                errors.append("scorecard.dimensions must be an object")
            unknown = [k for k in dims if k not in SCORECARD_WEIGHTS]
            if unknown:
                errors.append("unknown scorecard dimensions: " + ", ".join(sorted(unknown)))
            scores = {}
            for key, value in dims.items():
                if key not in SCORECARD_WEIGHTS:
                    continue
                score = _dimension_score(value)
                if not _is_number(score) or not 1 <= score <= 5:
                    errors.append(f"scorecard.{key} score must be a number between 1 and 5")
                else:
                    scores[key] = float(score)
            total = scorecard.get("total")
            if total is not None:
                if not _is_number(total) or not 1 <= total <= 5:
                    errors.append("scorecard.total must be a number between 1 and 5")
                elif len(scores) == len(SCORECARD_WEIGHTS):
                    weighted = sum(scores[k] * w for k, w in SCORECARD_WEIGHTS.items())
                    if abs(float(total) - weighted) > 0.06:
                        errors.append(
                            f"scorecard.total {total} does not match the weighted "
                            f"dimension scores ({weighted:.2f}); weights are pain 25%, "
                            "demand 20%, differentiation 20%, competition 10%, economics 25%"
                        )
            if "band" in scorecard and scorecard["band"] is not None:
                if not isinstance(scorecard["band"], str) or not scorecard["band"].strip():
                    errors.append("scorecard.band must be a non-empty string")

    evidence = data.get("evidence_log")
    if evidence is not None:
        if not isinstance(evidence, list):
            errors.append("evidence_log must be a list of entries")
        else:
            seen_ids = set()
            for index, entry in enumerate(evidence):
                where = f"evidence_log[{index}]"
                if not isinstance(entry, dict):
                    errors.append(f"{where} must be an object")
                    continue
                entry_id = entry.get("id")
                if not isinstance(entry_id, str) or not entry_id.strip().upper().startswith("E-"):
                    errors.append(f"{where}.id must be an evidence id like 'E-1'")
                elif entry_id.strip().upper() in seen_ids:
                    errors.append(f"duplicate evidence id: {entry_id}")
                else:
                    seen_ids.add(entry_id.strip().upper())
                level = entry.get("level")
                if not isinstance(level, str) or level.strip().upper() not in EVIDENCE_LEVELS:
                    errors.append(f"{where}.level must be one of: S, A, B, C, X")
                elif level.strip().upper() == "S":
                    # SKILL.md §3.2: an S entry without a tool-call record is downgraded to X.
                    if is_blank(entry.get("url")):
                        errors.append(f"{where} is S-grade but has no url")
                    if is_blank(entry.get("tool_call")):
                        errors.append(
                            f"{where} is S-grade but has no tool_call record "
                            "(SKILL.md §3.2 downgrades it to X)"
                        )
                url = entry.get("url")
                if url is not None and (not isinstance(url, str) or not url.startswith(("http://", "https://"))):
                    errors.append(f"{where}.url must be an http(s) URL string")
                for key in ("channel", "opened_date", "date", "market", "excerpt", "cluster", "gate"):
                    if key in entry and entry[key] is not None and not isinstance(entry[key], str):
                        errors.append(f"{where}.{key} must be a string")

    economics = data.get("unit_economics")
    if economics is not None:
        if not isinstance(economics, dict):
            errors.append("unit_economics must be an object")
        else:
            positive = ("p", "P", "price_p")
            non_negative = ("r", "R", "reference_r", "fba_fee", "breakeven_cpa", "breakeven_acos", "k", "landed_cost")
            rates = ("commission_rate", "storage_rate", "return_rate", "packaging_rate",
                     "tacos_rate", "margin_rate", "duty_rate", "freight_rate")
            for key in positive:
                if key in economics and economics[key] is not None:
                    if not _is_number(economics[key]) or economics[key] <= 0:
                        errors.append(f"unit_economics.{key} must be a positive number")
            for key in non_negative:
                if key in economics and economics[key] is not None:
                    if not _is_number(economics[key]) or economics[key] < 0:
                        errors.append(f"unit_economics.{key} must be a non-negative number")
            # exw_max may be <= 0: that is exactly the gate 8.3 fail signal.
            if "exw_max" in economics and economics["exw_max"] is not None and not _is_number(economics["exw_max"]):
                errors.append("unit_economics.exw_max must be a number (the assumption ceiling, not a quote)")
            for key in rates:
                if key in economics and economics[key] is not None:
                    if not _is_number(economics[key]) or not 0 <= economics[key] <= 1:
                        errors.append(f"unit_economics.{key} must be a fraction between 0 and 1")
            assumptions = economics.get("assumptions")
            if assumptions is not None:
                if not isinstance(assumptions, dict):
                    errors.append("unit_economics.assumptions must be an object of rates")
                else:
                    for key, value in assumptions.items():
                        if not _is_number(value) or not 0 <= value <= 1:
                            errors.append(f"unit_economics.assumptions.{key} must be a fraction between 0 and 1")
            for key in ("currency", "hts", "note"):
                if key in economics and economics[key] is not None and not isinstance(economics[key], str):
                    errors.append(f"unit_economics.{key} must be a string")


def validate(data: dict) -> list[str]:
    errors: list[str] = []
    normalize_facts(data)
    missing = [key for key in REQUIRED_FIELDS if key not in data]
    if missing:
        errors.append("missing fields: " + ", ".join(missing))

    language = str(data.get("language") or "en").strip().lower()
    if language not in TEMPLATE_PATHS:
        errors.append(
            "language must be 'en' or 'zh' for the shipped templates; "
            "write other languages from the English template by hand"
        )

    mode = str(data.get("mode") or "").strip().lower()
    if not mode:
        errors.append("mode must be 'recommend', 'reverse', or 'backtest' (empty is not allowed)")
    elif mode not in {"recommend", "reverse", "backtest"}:
        errors.append("mode must be 'recommend', 'reverse', or 'backtest'")

    validate_new_fields(data, errors)

    raw_verdict = str(data.get("verdict") or "").strip()
    verdict = normalize_verdict(raw_verdict)
    if not raw_verdict:
        errors.append(
            "verdict must be exactly one of: "
            + " | ".join(sorted(CANONICAL_VERDICTS))
            + " (empty is not allowed)"
        )
    elif verdict not in CANONICAL_VERDICTS:
        errors.append(
            "verdict must be exactly one of: "
            + " | ".join(sorted(CANONICAL_VERDICTS))
            + f" (got {raw_verdict!r})"
        )

    for key in ("inputs", "markets", "rationale"):
        if key in data and is_blank(data.get(key)):
            errors.append(f"{key} must not be empty")

    # claims and aesthetic reference are required unless gate 7 was not reached
    gates = data.get("gates")
    gate7 = ""
    if isinstance(gates, dict):
        gate7 = lookup_status(gates, "7")
        unknown_keys = [
            str(k) for k in gates
            if normalize_gate_key(k) not in GATE_NUMBERS
        ]
        if unknown_keys:
            errors.append("unknown gate keys: " + ", ".join(unknown_keys))
        if "8" in gates and "8a" in gates:
            left, right = _status_text(gates["8"]), _status_text(gates["8a"])
            if left and right and left != right:
                errors.append(
                    "gates.8 and legacy gates.8a disagree "
                    f"({left!r} vs {right!r}); use a single status for the desk check"
                )
        for number in gates:
            status = lookup_status(gates, str(number))
            if not status:
                errors.append(f"gates.{number} is missing a status")
            elif status not in allowed_statuses(str(number)):
                allowed = ", ".join(sorted(allowed_statuses(str(number))))
                errors.append(f"gates.{number} status must be one of: {allowed} (got {status!r})")
    elif gates is not None:
        errors.append("gates must be an object keyed by gate number")

    needs_positioning_details = gate7 not in {"not_evaluated", "skipped"}
    if needs_positioning_details:
        if is_blank(nested_get(data, "aesthetic_reference", "cross_category_aesthetic_reference")):
            errors.append("aesthetic_reference is required unless gate 7 is not_evaluated")
        if is_blank(nested_get(data, "claims", "claim_boundaries")):
            errors.append("claims (claim boundaries) are required unless gate 7 is not_evaluated")

    if isinstance(gates, dict) and verdict in CANONICAL_VERDICTS:
        statuses = {n: lookup_status(gates, n) for n in GATE_NUMBERS if lookup_status(gates, n)}
        # Gate 5 is a scoring input (complete/partial), not a gate: only a legacy
        # gate-5 "fail" still forces reject, for backward compatibility.
        reject_fails = any(
            statuses.get(n) == "fail" for n in ("0", "1", "2", "3", "4", "6", "8", "8b")
        ) or statuses.get("5") == "fail"
        must_have_unverified = [
            n for n in GATE_NUMBERS
            if n not in {"5", "8b"} and statuses.get(n) == "unverified"
        ]
        has_unverified = bool(must_have_unverified) or statuses.get("7") == "incomplete" or statuses.get("0") == "incomplete"
        early_pass = all(statuses.get(n) == "pass" for n in ("1", "2", "3", "4", "6", "8"))
        gate7_complete = statuses.get("7") == "complete"
        gate8b = statuses.get("8b")
        if verdict == "worth a small-scale test":
            if not (early_pass and gate7_complete):
                errors.append(
                    "verdict 'worth a small-scale test' requires gates 1, 2, 3, 4, 6 "
                    "to pass, gate 7 complete, and gate 8 to pass (gate 5 is a scoring "
                    "input, complete or partial); gate 8b may be pending "
                    "and gate 9 may be not entered; trademark search is optional "
                    "and must not affect this verdict"
                )
            elif gate8b not in {"pending", "not_sent", "complete"}:
                errors.append(
                    "verdict 'worth a small-scale test' requires gate 8b to be "
                    "pending, not_sent, or complete (attach the RFQ; do not treat "
                    "a pending quote as unverified)"
                )
        elif verdict == "reject":
            if not reject_fails:
                errors.append(
                    "verdict 'reject' requires at least one fail among gates 0–4, 6, 8, or 8b"
                )
        elif verdict == "insufficient evidence — stop for now":
            if reject_fails:
                errors.append(
                    "a reject-level fail is present; verdict must be 'reject', "
                    "not 'insufficient evidence — stop for now'"
                )
            elif not has_unverified:
                if early_pass and gate7_complete:
                    errors.append(
                        "gates 1, 2, 3, 4, 6, 7, and 8 all passed, so the verdict cannot be "
                        "'insufficient evidence — stop for now' (gate 8b may stay pending; "
                        "a missing trademark search does not count as insufficient evidence)"
                    )
                elif not statuses:
                    errors.append(
                        "verdict 'insufficient evidence — stop for now' needs a gates object "
                        "with at least one unverified or incomplete must-have gate"
                    )

        stopper = None
        for n in ("0", "1", "2", "3", "4"):
            st = statuses.get(n)
            if st in {"fail", "unverified", "incomplete"}:
                stopper = n
                break
        if stopper is None:
            for n in ("6", "7"):
                st = statuses.get(n)
                if st in {"fail", "unverified", "incomplete"}:
                    stopper = n
                    break
        if stopper is None and statuses.get("8") in {"fail", "unverified"}:
            stopper = "8"
        if stopper is not None:
            if stopper in {"6", "7"}:
                blocked = ("8", "8b", "9")
            elif stopper == "8":
                blocked = ("8b", "9")
            else:
                blocked = ("6", "7", "8", "8b", "9")
            for n in blocked:
                st = statuses.get(n)
                if st and st not in {"not_evaluated", "not_entered"}:
                    errors.append(
                        f"gates.{n} must be not_evaluated (or not_entered) because the run "
                        f"stopped at gate {stopper}"
                    )

    return errors


def format_date(data: dict) -> str:
    if data.get("date"):
        return str(data["date"])
    timezone = str(data.get("timezone") or "Asia/Shanghai")
    try:
        now = datetime.now(ZoneInfo(timezone))
        return f"{now.strftime('%Y-%m-%d %H:%M %z')} ({timezone})"
    except Exception:
        now = datetime.now().astimezone()
        return f"{now.strftime('%Y-%m-%d %H:%M %z')} (local)"


def gate_status_block(data: dict, language: str) -> str:
    gates = data.get("gates")
    if not isinstance(gates, dict) or not gates:
        return "Unverified." if language == "en" else "未核实。"
    labels = {
        "en": {n: f"Gate {n}" for n in GATE_NUMBERS},
        "zh": {n: f"第 {n} 关" for n in GATE_NUMBERS},
    }[language]
    status_zh = {
        "pass": "通过",
        "fail": "未通过",
        "unverified": "未核实",
        "complete": "已完成",
        "incomplete": "未完成",
        "not_evaluated": "未评估",
        "skipped": "跳过",
        "entered": "已进入",
        "not_entered": "未进入",
        "pending": "待询价",
        "partial": "部分完成",
        "not_sent": "未发出",
    }
    lines = []
    for n in GATE_NUMBERS:
        status = lookup_status(gates, n)
        if not status:
            continue
        shown = status if language == "en" else status_zh.get(status, status)
        raw = lookup_raw(gates, n)
        extra = ""
        if isinstance(raw, dict) and raw.get("note"):
            extra = f" — {raw['note']}"
        lines.append(f"- {labels[n]}: {shown}{extra}")
    return "\n".join(lines) if lines else ("Unverified." if language == "en" else "未核实。")


def default_gate0(data: dict, language: str) -> str:
    if not is_blank(data.get("gate0")):
        return as_block(data.get("gate0"))
    gates = data.get("gates") if isinstance(data.get("gates"), dict) else {}
    status = lookup_status(gates, "0") if gates else "skipped"
    if status in {"skipped", ""}:
        return (
            "Skipped — a category, audience, or pain was already given."
            if language == "en"
            else "已跳过——用户已给出赛道、人群或痛点。"
        )
    return as_block({"status": status, "note": data.get("gate0")})


def default_channel_coverage(data: dict, language: str) -> str:
    value = data.get("channel_coverage")
    if is_blank(value) and isinstance(data.get("channels"), (dict, list, str)):
        value = data.get("channels")
    if not is_blank(value):
        return as_block(value)
    if language == "zh":
        return (
            "此份事实文件未记录渠道覆盖。正式报告须写明 Reddit、YouTube（痛点证据）、TikTok（只佐证）、"
            "Amazon 美/英/澳、Meta Ad Library 和 Google Ads Transparency Center "
            "哪些实际拿到了数据、哪些失败。"
            "缺必须证据时应改为「证据不足先停」，不要把未核过的关卡写成通过。"
        )
    return (
        "Not recorded in this facts file. For a real run, list which of Reddit and "
        "YouTube (pain evidence), TikTok (corroboration only), Amazon US/UK/AU, Meta Ad Library, and Google Ads "
        "Transparency Center actually returned data and which failed. Missing "
        "must-have evidence means insufficient evidence — stop for now, not a "
        "guessed pass."
    )


def default_review_source(data: dict, language: str) -> str:
    value = data.get("review_source")
    if is_blank(value) and not is_blank(data.get("amazon_review_source")):
        value = data.get("amazon_review_source")
    if not is_blank(value):
        return as_block(value)
    if language == "zh":
        return (
            "此份事实文件未记录评论来源。正式报告须写明用的是公开 “Customers say” "
            "与精选评论、登录后的浏览器 1–3 星筛选、卖家工具（Helium 10 / Jungle Scout / "
            "Sellersprite），还是用户自愿启用的抓取脚本，以及覆盖是否不完整。"
        )
    return (
        "Not recorded in this facts file. For a real run, state which Amazon "
        "review source was used (public Customers say / featured reviews, "
        "manual signed-in browser, a seller tool such as Helium 10, Jungle "
        "Scout, or Sellersprite, or an opt-in scraper) and whether coverage "
        "is partial."
    )


def default_brand_launch(data: dict, language: str) -> str:
    if not is_blank(data.get("brand_launch")):
        return as_block(data.get("brand_launch"))
    if language == "zh":
        return (
            "可选，不影响选品结论。品选定之后，如需启用某个品牌名，再在目标市场的"
            "官方商标库检索（美国 USPTO、英国 UK IPO、澳大利亚 IP Australia；"
            "如包含加拿大、新西兰或爱尔兰/欧盟，再查 CIPO、IPONZ 或 EUIPO）。"
            "检索完成也不等于法律意见。在此之前，候选名都是未检索的想法。"
        )
    return (
        "Optional, and not part of the selection verdict. After you pick a product, "
        "search any name you actually want to use on the official trademark offices "
        "for your markets (USPTO, UK IPO, IP Australia, and CIPO, IPONZ, or EUIPO "
        "when those markets are in the run). Completing a search is not a legal "
        "opinion. Candidate names stay uncleared until then."
    )


def _not_recorded(language: str, en: str, zh: str) -> str:
    return zh if language == "zh" else en


def confidence_block(data: dict, language: str) -> str:
    raw = data.get("confidence")
    if is_blank(raw):
        return _not_recorded(language, "Not recorded in this facts file.", "此份事实文件未记录。")
    canonical = CONFIDENCE_ALIASES.get(str(raw).strip().lower()) or CONFIDENCE_ALIASES.get(str(raw).strip())
    if canonical is None:
        return str(raw)
    return CONFIDENCE_DISPLAY.get(language, CONFIDENCE_DISPLAY["en"])[canonical]


def scorecard_block(data: dict, language: str) -> str:
    scorecard = data.get("scorecard")
    if is_blank(scorecard) or not isinstance(scorecard, dict):
        return _not_recorded(
            language,
            "Not recorded in this facts file. A real report scores pain margin (25%), "
            "demand margin (20%), differentiation (20%), competition (10%), and economics "
            "(25%), each 1–5 with evidence ids and any caps/defaults noted (SKILL.md §6).",
            "此份事实文件未记录评分卡。正式报告须按痛点余量 25%、需求余量 20%、差异强度 20%、"
            "竞争空间 10%、经济余量 25% 打分（各 1–5 分），引 E-编号并注明封顶/缺省（SKILL.md §6）。",
        )
    return as_block(scorecard)


def total_score_block(data: dict, language: str) -> str:
    scorecard = data.get("scorecard")
    if isinstance(scorecard, dict):
        total = scorecard.get("total")
        dims = _scorecard_dimensions(scorecard)
        scores = {k: _dimension_score(v) for k, v in dims.items() if k in SCORECARD_WEIGHTS}
        if not _is_number(total) and len(scores) == len(SCORECARD_WEIGHTS) and all(_is_number(v) for v in scores.values()):
            total = round(sum(float(scores[k]) * w for k, w in SCORECARD_WEIGHTS.items()), 1)
        if _is_number(total):
            band = scorecard.get("band")
            return f"{float(total):.1f}" + (f" ({band})" if not is_blank(band) else "")
        if scores:
            return _not_recorded(language, "Not calculable — scorecard dimensions incomplete.",
                                  "不可算——评分卡维度不全。")
    return _not_recorded(language, "Not recorded in this facts file.", "此份事实文件未记录。")


def evidence_log_block(data: dict, language: str) -> str:
    value = data.get("evidence_log")
    if is_blank(value):
        return _not_recorded(
            language,
            "Not recorded in this facts file. A real report lists every evidence entry as "
            "E-id | level (S/A/B/C/X) | channel | URL | opened date (timezone) | tool call # | "
            "market | excerpt or figure | cluster/gate (SKILL.md §3.2).",
            "此份事实文件未记录证据台账。正式报告须逐条列 E-编号 | 级别（S/A/B/C/X）| 渠道 | URL | "
            "打开日期（时区）| 工具调用# | 市场 | 原文摘录或数值 | 归属簇/关卡（SKILL.md §3.2）。",
        )
    return as_block(value)


def unit_economics_block(data: dict, language: str) -> str:
    value = data.get("unit_economics")
    if is_blank(value):
        return _not_recorded(
            language,
            "Not recorded in this facts file. A real report shows P, R, EXW_max (assumption "
            "ceiling, not a quote), assumed rates, HTS/duty, and break-even ACoS/CPA (SKILL.md §7).",
            "此份事实文件未记录单位经济。正式报告须写 P、R、EXW_max（假设上限，不是报价）、"
            "假设费率、HTS/关税与盈亏平衡 ACoS/CPA（SKILL.md §7）。",
        )
    return as_block(value)


def render(data: dict) -> str:
    normalize_facts(data)
    language = str(data.get("language") or "en").strip().lower() or "en"
    template_path = TEMPLATE_PATHS.get(language, TEMPLATE_PATHS["en"])
    template = template_path.read_text(encoding="utf-8")
    verdict = normalize_verdict(data.get("verdict"))
    display_verdict = VERDICT_DISPLAY.get(language, VERDICT_DISPLAY["en"]).get(verdict, verdict)
    mode = str(data.get("mode") or "").strip().lower()
    display_mode = MODE_DISPLAY.get(language, MODE_DISPLAY["en"]).get(mode, mode)
    markets = as_inline(data.get("markets"))
    inputs = as_inline(data.get("inputs"))
    replacements = {
        "date": format_date(data),
        "language": language,
        "mode": display_mode,
        "markets": markets,
        "inputs": inputs,
        "capability": as_inline(data.get("capability")) or _not_recorded(
            language, "Not recorded in this facts file.", "此份事实文件未记录。"),
        "core_keyword": as_inline(data.get("core_keyword")) or _not_recorded(
            language, "Not recorded in this facts file.", "此份事实文件未记录。"),
        "tier": (str(data["tier"]).strip().upper() if isinstance(data.get("tier"), str) and data["tier"].strip()
                 else _not_recorded(language, "Not recorded in this facts file.", "此份事实文件未记录。")),
        "threshold_version": as_inline(data.get("threshold_version")) or _not_recorded(
            language, "Not recorded in this facts file.", "此份事实文件未记录。"),
        "confidence": confidence_block(data, language),
        "total_score": total_score_block(data, language),
        "scorecard": scorecard_block(data, language),
        "evidence_log": evidence_log_block(data, language),
        "unit_economics": unit_economics_block(data, language),
        "verdict": display_verdict,
        "rationale": as_block(data.get("rationale")),
        "gate0": default_gate0(data, language),
        "pain": as_block(data.get("pain")),
        "demand": as_block(data.get("demand")),
        "form": as_block(data.get("form")),
        "logistics": as_block(data.get("logistics")),
        "vacuum": as_block(data.get("vacuum")),
        "competitors": as_block(data.get("competitors")),
        "positioning": as_block(data.get("positioning")),
        "desk": as_block(data.get("desk")),
        "suppliers": as_block(data.get("suppliers")),
        "brand_launch": default_brand_launch(data, language),
        "test": as_block(data.get("test")),
        "gate_status": gate_status_block(data, language),
        "channel_coverage": default_channel_coverage(data, language),
        "review_source": default_review_source(data, language),
        "gaps": as_block(data.get("gaps")),
        "sources": as_block(data.get("sources")),
    }
    out = template
    for key, value in replacements.items():
        out = out.replace("{{" + key + "}}", value)
    leftover = [part for part in out.split("{{")[1:] if "}}" in part]
    if leftover:
        names = ", ".join(part.split("}}", 1)[0] for part in leftover)
        raise ValueError(f"unfilled template placeholders: {names}")
    return out if out.endswith("\n") else out + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate a facts JSON file and write a conclusion report."
    )
    parser.add_argument("--input", required=True, help="Path to a JSON object of report facts.")
    parser.add_argument("--out", required=True, help="Path to write the Markdown report.")
    parser.add_argument(
        "--lang",
        default=None,
        help="Report language: en or zh. Overrides facts.language. Default: English.",
    )
    args = parser.parse_args(argv)

    path = Path(args.input)
    try:
        data = load_json(path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: cannot read facts: {exc}", file=sys.stderr)
        return 2

    normalize_facts(data)
    if args.lang:
        data["language"] = args.lang.strip().lower()
    else:
        data.setdefault("language", "en")

    errors = validate(data)
    if errors:
        for item in errors:
            print(f"error: {item}", file=sys.stderr)
        return 2

    try:
        text = render(data)
    except (OSError, ValueError) as exc:
        print(f"error: cannot render report: {exc}", file=sys.stderr)
        return 2

    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
