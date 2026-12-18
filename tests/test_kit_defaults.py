"""Cost and routing defaults in the kit templates.

Run from the repository root: python3 -m unittest discover -s tests
The kit files are only read.
"""
import fnmatch
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORCH = os.path.join(ROOT, "kit", ".orchestration")


def load(name):
    with open(os.path.join(ORCH, name), encoding="utf-8") as fh:
        return json.load(fh)


class KitDefaults(unittest.TestCase):
    def test_unit_cost_ceiling_matches_the_plan_template_default(self):
        ceiling = load("config.yaml")["budget"]["max_cost_usd_per_unit"]
        plan_default = load("plan-json.json")["unit_defaults"]["budget"]["maximum_cost_usd"]
        self.assertLessEqual(ceiling, plan_default)

    def test_total_ceiling_still_covers_a_unit(self):
        budget = load("config.yaml")["budget"]
        self.assertGreaterEqual(budget["max_cost_usd_total"], budget["max_cost_usd_per_unit"])

    def test_gemini_standard_is_not_the_lite_model(self):
        prefs = load("config.yaml")["model_preferences"]["gemini"]
        self.assertNotEqual(prefs["standard"], prefs["economical"])
        for pattern in prefs["standard"]:
            self.assertNotIn("lite", pattern)
        # a pattern for the plain model must not also match its lite sibling
        for pattern in prefs["standard"]:
            self.assertFalse(fnmatch.fnmatchcase("gemini-3.5-flash-lite", pattern), pattern)
            self.assertFalse(fnmatch.fnmatchcase("gemini-3.5-flash-lite-001", pattern), pattern)
        self.assertTrue(any(fnmatch.fnmatchcase("gemini-3.5-flash", p) for p in prefs["standard"]))

    def test_only_high_risk_maps_to_the_advanced_tier(self):
        with open(os.path.join(ORCH, "PLAN-TEMPLATE.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertRegex(text, re.compile(r"`Risk`: `low`, `medium` or `high`; it sets the routing tier \(0, 1, 2\)"))

    def test_reviewer_panels_are_rotation_pools(self):
        # Panels name providers to rotate through, one provider per review
        # turn, so the third member is only tried when an earlier one errors.
        # Nothing here runs three reviewers at once; keep the lists unique.
        roles = load("team.json")["roles"]
        for name, spec in roles.items():
            panels = list(spec.get("panels", {}).values()) + ([spec["panel"]] if "panel" in spec else [])
            for panel in panels:
                with self.subTest(role=name):
                    self.assertEqual(len(panel), len(set(panel)))


if __name__ == "__main__":
    unittest.main()
