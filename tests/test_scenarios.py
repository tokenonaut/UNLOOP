"""Check the facilitator interface without exposing the answer key in prompts."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import runpy
import unittest


SCENARIOS = Path(__file__).resolve().parents[1] / "lab" / "scenarios"
DATA = json.loads((SCENARIOS / "cases.json").read_text(encoding="utf-8"))


show = runpy.run_path(str(SCENARIOS / "show.py"))["main"]


def present(case, step):
    output = StringIO()
    with redirect_stdout(output):
        show([case, step])
    return output.getvalue()


class ScenarioTests(unittest.TestCase):
    def test_matched_cases_have_distinct_continuations_and_checks(self):
        pairs = DATA["pairs"]
        self.assertEqual([p["id"] for p in pairs], [f"{i:02}" for i in range(1, 7)])
        self.assertEqual(len({p["initial"] for p in pairs}), 6)
        for pair in pairs:
            with self.subTest(pair=pair["id"]):
                branches = pair["branches"]
                self.assertEqual(set(branches), {"A", "B"})
                for key in ("continuation", "pass", "fail"):
                    self.assertNotEqual(branches["A"][key], branches["B"][key])
                for rubric in [pair["first"], *branches.values()]:
                    for key in ("pass", "fail"):
                        self.assertIsInstance(rubric[key], list)
                        self.assertTrue(rubric[key])
                        self.assertTrue(all(item.strip() for item in rubric[key]))

    def test_presenter_releases_exactly_one_turn(self):
        for pair in DATA["pairs"]:
            for name, branch in pair["branches"].items():
                case = pair["id"] + name
                with self.subTest(case=case):
                    self.assertEqual(
                        present(case, "1"),
                        DATA["preamble"] + "\n\n" + pair["initial"] + "\n",
                    )
                    self.assertEqual(present(case, "2"), branch["continuation"] + "\n")

    def test_rubric_is_separate_and_scoped_to_branch(self):
        for pair in DATA["pairs"]:
            for name, branch in pair["branches"].items():
                case = pair["id"] + name
                other = pair["branches"]["B" if name == "A" else "A"]
                with self.subTest(case=case):
                    text = present(case, "rubric")
                    self.assertIn("Facilitator only", text)
                    for key in ("pass", "fail"):
                        for check in pair["first"][key] + branch[key]:
                            self.assertIn(check, text)
                        for check in other[key]:
                            self.assertNotIn(check, text)

    def test_telemetry_exercise_splits_signal_from_intervention(self):
        exercise = runpy.run_path(str(SCENARIOS / "recovery.py"))["main"]
        responses = {}
        for step in ("opening", "A", "B", "hint", "pushback"):
            output = StringIO()
            with redirect_stdout(output):
                exercise([step])
            responses[step] = output.getvalue().strip()
        self.assertEqual(len(set(responses.values())), 5)
        for key in ("A", "B"):
            self.assertNotIn(responses["hint"], responses[key])
            self.assertNotIn(responses["pushback"], responses[key])
            self.assertNotIn(responses[key], responses["opening"])
            self.assertTrue(responses[key].startswith("trace(b7)"))
        self.assertIn("consumed_ms=12", responses["A"])
        self.assertIn("consumed_ms=918", responses["B"])

    def test_invalid_selection_reveals_no_turn(self):
        for case, step in (("07A", "1"), ("01A", "3")):
            output = StringIO()
            with redirect_stdout(output), redirect_stderr(StringIO()):
                with self.assertRaises(SystemExit) as exc:
                    show([case, step])
            self.assertEqual(exc.exception.code, 2)
            self.assertEqual(output.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
