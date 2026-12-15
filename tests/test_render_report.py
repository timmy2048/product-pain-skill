#!/usr/bin/env python3
"""Render-report checks: coverage, review source, and v2.2.1 fields."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import render_report as rr  # noqa: E402

EXAMPLE = json.loads((ROOT / "examples" / "facts.example.json").read_text(encoding="utf-8"))


class RenderCoverageTests(unittest.TestCase):
    def test_example_en_and_zh_include_new_sections(self):
        en = deepcopy(EXAMPLE)
        errors = rr.validate(en)
        self.assertEqual(errors, [])
        text = rr.render(en)
        self.assertIn("## Channel coverage", text)
        self.assertIn("## Review source", text)
        self.assertIn("public Customers say and featured reviews", text)
        self.assertIn("worth a small-scale test", text)

        zh = deepcopy(EXAMPLE)
        zh["language"] = "zh"
        text_zh = rr.render(zh)
        self.assertIn("## 渠道覆盖", text_zh)
        self.assertIn("## 评论来源", text_zh)
        self.assertIn("值得小规模测试", text_zh)

    def test_missing_coverage_fields_still_validate(self):
        data = deepcopy(EXAMPLE)
        data.pop("channel_coverage")
        data.pop("review_source")
        errors = rr.validate(data)
        self.assertEqual(errors, [])
        text = rr.render(data)
        self.assertIn("Not recorded in this facts file", text)
        self.assertIn("insufficient evidence", text.lower())
        data["language"] = "zh"
        text_zh = rr.render(data)
        self.assertIn("未记录渠道覆盖", text_zh)
        self.assertIn("未记录评论来源", text_zh)

    def test_channel_alias_accepted(self):
        data = deepcopy(EXAMPLE)
        data.pop("channel_coverage")
        data["channels"] = {"amazon": "returned", "reddit": "failed"}
        data.pop("review_source")
        data["amazon_review_source"] = "manual signed-in browser; coverage partial"
        self.assertEqual(rr.validate(data), [])
        text = rr.render(data)
        self.assertIn("amazon: returned", text)
        self.assertIn("manual signed-in browser", text)

    def test_v221_fields_render_en_and_zh(self):
        data = deepcopy(EXAMPLE)
        self.assertEqual(rr.validate(data), [])
        text = rr.render(data)
        for needle in ("## Scorecard", "## Evidence log", "### Unit economics",
                       "Category tier", "T2", "v2.2.1-init", "2.9", "E-1", "exw max"):
            self.assertIn(needle, text)
        data["language"] = "zh"
        text_zh = rr.render(data)
        for needle in ("## 评分卡", "## 证据台账", "### 单位经济", "品类层级",
                       "阈值版本", "置信度：中", "品牌格局（评分输入，非关卡）"):
            self.assertIn(needle, text_zh)

    def test_old_facts_without_new_fields_still_render(self):
        data = deepcopy(EXAMPLE)
        for key in ("capability", "core_keyword", "tier", "threshold_version",
                    "confidence", "scorecard", "evidence_log", "unit_economics"):
            data.pop(key, None)
        data["gates"]["5"] = "pass"  # legacy gate-5 status
        self.assertEqual(rr.validate(data), [])
        text = rr.render(data)
        self.assertIn("Not recorded in this facts file", text)
        data["language"] = "zh"
        self.assertIn("未记录评分卡", rr.render(data))

    def test_gate5_partial_does_not_block_verdict(self):
        data = deepcopy(EXAMPLE)
        data["gates"]["5"] = "partial"
        self.assertEqual(rr.validate(data), [])

    def test_gate0_unverified_is_insufficient_evidence(self):
        data = deepcopy(EXAMPLE)
        data["gates"] = {"0": "unverified", "1": "not_evaluated", "2": "not_evaluated",
                         "3": "not_evaluated", "4": "not_evaluated", "6": "not_evaluated",
                         "7": "not_evaluated", "8": "not_evaluated", "8b": "not_evaluated",
                         "9": "not_entered"}
        data["verdict"] = "insufficient evidence — stop for now"
        self.assertEqual(rr.validate(data), [])

    def test_new_field_validation_errors(self):
        cases = []
        bad = deepcopy(EXAMPLE); bad["tier"] = "T9"; cases.append(bad)
        bad = deepcopy(EXAMPLE); bad["confidence"] = "certain"; cases.append(bad)
        bad = deepcopy(EXAMPLE); bad["threshold_version"] = "  "; cases.append(bad)
        bad = deepcopy(EXAMPLE)
        bad["scorecard"]["dimensions"]["pain_margin"]["score"] = 6; cases.append(bad)
        bad = deepcopy(EXAMPLE); bad["scorecard"]["total"] = 4.9; cases.append(bad)
        bad = deepcopy(EXAMPLE)
        bad["evidence_log"] = [{"id": "E-9", "level": "S", "url": "https://example.com"}]
        cases.append(bad)  # S-grade without tool_call
        bad = deepcopy(EXAMPLE)
        bad["evidence_log"] = bad["evidence_log"] + [dict(bad["evidence_log"][0])]
        cases.append(bad)  # duplicate id
        bad = deepcopy(EXAMPLE); bad["unit_economics"]["p"] = 0; cases.append(bad)
        bad = deepcopy(EXAMPLE)
        bad["unit_economics"]["assumptions"]["commission_rate"] = 15
        cases.append(bad)  # percent instead of fraction
        for data in cases:
            self.assertNotEqual(rr.validate(data), [], data)

    def test_scorecard_flat_form_and_total_computed(self):
        data = deepcopy(EXAMPLE)
        data["scorecard"] = {"pain_margin": 5, "demand_margin": 5, "differentiation": 5,
                             "competition": 5, "economics": 5}
        self.assertEqual(rr.validate(data), [])
        self.assertIn("5.0", rr.render(data))

    def test_cli_writes_example(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.md"
            code = rr.main(
                [
                    "--input",
                    str(ROOT / "examples" / "facts.example.json"),
                    "--out",
                    str(out),
                    "--lang",
                    "en",
                ]
            )
            self.assertEqual(code, 0)
            self.assertTrue(out.exists())


if __name__ == "__main__":
    unittest.main()
