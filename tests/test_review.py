import contextlib
import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from tools import review


def answer(decision="report", evidence=None, probe="which revision?"):
    return {"decision": decision, "finding": "example", "evidence": ["x:2"] if evidence is None else evidence,
            "limitation": "synthetic", "probe": probe}


def request(prompt):
    return json.loads(prompt.split("\n")[-1])


def cli(args, model):
    stdout, stderr = io.StringIO(), io.StringIO()
    with (patch.object(sys, "argv", ["review.py", *args]),
          patch.object(review, "codex_client", return_value=model) as backend,
          contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr)):
        try:
            code = review.main()
        except SystemExit as error:
            code = error.code
        return code, stdout.getvalue(), stderr.getvalue(), backend.call_count


class ReviewTests(unittest.TestCase):
    def test_isolated_parallel_prompts(self):
        barrier = threading.Barrier(2)
        requests = []

        def model(prompt):
            req = request(prompt)
            requests.append(req)
            if req["role"] != review.VERIFIER:
                barrier.wait(timeout=5)
            return answer()
        result = review.run("inspect", model)
        self.assertEqual([r["untrusted_inputs"] for r in requests[:2]], [None, None])
        self.assertEqual(len(requests[2]["untrusted_inputs"]), 2)
        self.assertEqual(result["calls"], 3)
        self.assertEqual(result["completed"], 3)
        self.assertEqual(result["status"], "review_required")

    def test_repeat_guard(self):
        def model(prompt):
            req = request(prompt)
            if req["role"] != review.VERIFIER:
                return answer()
            if len(req["untrusted_inputs"]) == 2:
                return answer("recheck")
            return answer("recheck", probe=" WHICH  Revision.  ")

        result = review.run("inspect", model)
        self.assertEqual(result["calls"], 5)
        self.assertEqual(result["status"], "unresolved")
        self.assertEqual(result["reason"], "repeated_probe")
        self.assertEqual(result["reports"][3]["role"], review.MAPPER)

    def test_repair_and_budget(self):
        requests = []

        def model(prompt):
            req = request(prompt)
            requests.append(req)
            if req["role"] == review.VERIFIER:
                return answer("recheck", probe=f"probe {len(req['untrusted_inputs'])}")
            return answer()

        result = review.run("inspect", model, max_rechecks=2)
        self.assertEqual(result["status"], "unresolved")
        self.assertEqual(result["calls"], 7)
        self.assertEqual(result["reason"], "budget_exhausted")
        self.assertIn(review.REPAIR, requests[4]["phase"])
        self.assertEqual([requests[n]["role"] for n in (3, 5)], [review.MAPPER, review.CHALLENGER])
        self.assertEqual(requests[5]["untrusted_inputs"], {"question_to_check": "probe 4"})
        self.assertEqual(review.run("inspect", model, max_rechecks=0)["calls"], 3)
        with self.assertRaises(ValueError):
            review.run("inspect", model, max_rechecks=4)

    def test_recovered(self):
        seen = []

        def model(prompt):
            req = request(prompt)
            seen.append(req)
            if req["role"] == review.VERIFIER and len(req["untrusted_inputs"]) == 2:
                return answer("recheck")
            if req["phase"] == review.RECHECK:
                return answer(evidence=["new:3"])
            return answer()
        self.assertEqual(review.run("inspect", model)["status"], "review_required")
        self.assertEqual(seen[3]["untrusted_inputs"], {"question_to_check": "which revision?"})
        self.assertNotIn(review.REPAIR, seen[4]["phase"])

    def test_partial_or_malformed(self):
        for response in (answer(evidence=[]), {}, answer("done"), answer(evidence=[" "]),
                         {**answer("recheck"), "probe": ""}):
            with self.assertRaises(ValueError):
                review.validate(response)
        self.assertEqual(review.run("inspect", lambda _: answer("unresolved", []))["status"], "unresolved")

    def test_stage_failures_preserve_other_reports(self):
        for failed, stage, attempts in ((review.MAPPER, "investigate", 2),
                                        (review.CHALLENGER, "investigate", 2),
                                        (review.VERIFIER, "review_0", 3),
                                        (review.MAPPER, "probe_1", 4),
                                        (review.VERIFIER, "review_1", 5),
                                        (review.CHALLENGER, "probe_2", 6),
                                        (review.VERIFIER, "review_2", 7)):
            def model(prompt):
                req = request(prompt)
                role = req["role"]
                data = req["untrusted_inputs"]
                if role == review.VERIFIER:
                    current = "review_" + str((len(data) - 2) // 2)
                elif data is None:
                    current = "investigate"
                else:
                    current = data["question_to_check"]
                if failed == role and stage == current:
                    raise RuntimeError("private diagnostics")
                if role == review.VERIFIER:
                    return answer("recheck", probe=f"probe_{len(data) // 2}")
                return answer()

            with self.subTest(role=failed, stage=stage):
                result = review.run("inspect", model)
                self.assertEqual(result["status"], "incomplete")
                self.assertEqual(result["calls"], attempts)
                self.assertEqual(result["completed"], attempts - 1)
                self.assertEqual(len(result["reports"]), attempts - 1)
                self.assertEqual(result["errors"], [{"role": failed, "stage": stage, "error": "client_error"}])
                self.assertNotIn("private diagnostics", json.dumps(result))

    def test_simultaneous_error_and_invalid_output(self):
        def model(prompt):
            if request(prompt)["role"] == review.MAPPER:
                raise subprocess.TimeoutExpired("sensitive command", 15)
            return answer(evidence=[])
        result = review.run("inspect", model)
        self.assertEqual(result["completed"], 0)
        self.assertEqual(result["calls"], 2)
        self.assertEqual([e["error"] for e in result["errors"]], ["timeout", "invalid_response"])
        self.assertNotIn("sensitive", json.dumps(result))

    def test_role_setup_does_not_inflate_invocations(self):
        with patch.object(review, "role_text", side_effect=FileNotFoundError("missing")):
            result = review.run("inspect", lambda _: answer())
        self.assertEqual(result["calls"], 0)
        self.assertEqual(result["errors"][0]["error"], "role_setup")

    @unittest.skipUnless(os.name == "posix", "local CLI requires POSIX")
    def test_cli_boundary(self):
        def fake(cmd, **kwargs):
            self.assertIn("read-only", cmd)
            self.assertIn("agents.enabled=false", cmd)
            self.assertNotIn("question", cmd)
            self.assertEqual(kwargs["stdin"].read(), b"question")
            self.assertTrue(kwargs["start_new_session"])
            self.assertNotIn("shell", kwargs)
            schema = json.loads(Path(cmd[cmd.index("--output-schema")+1]).read_text())
            self.assertFalse(schema["additionalProperties"])
            Path(cmd[cmd.index("-o")+1]).write_text(json.dumps(answer()))
            return Mock(wait=Mock(return_value=0))

        with patch("tools.review.subprocess.Popen", side_effect=fake), patch("tools.review._stop_group"):
            self.assertEqual(review.codex_client(Path.cwd(), 10)("question"), answer())

    @unittest.skipUnless(os.name == "posix", "local CLI requires POSIX")
    def test_cli_partial_result(self):
        def model(prompt):
            if request(prompt)["role"] == review.VERIFIER:
                return answer(evidence=[])
            return answer()
        previous = signal.getsignal(signal.SIGTERM)
        code, stdout, _, _ = cli(["--live", "inspect"], model)
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(stdout)["completed"], 2)
        self.assertEqual(json.loads(stdout)["errors"][0]["error"], "invalid_response")
        self.assertEqual(signal.getsignal(signal.SIGTERM), previous)
        self.assertEqual(cli(["--live", "inspect"], lambda _: answer("unresolved", []))[0], 1)
        self.assertEqual(cli(["--live", "inspect"], lambda _: answer())[0], 0)

    def test_invalid_args_and_abbreviations(self):
        for options in (["--project", "does-not-exist/none"], ["--timeout", "0"],
                        ["--max-rechecks", "4"], ["--l"], ["--li"], ["--liv"]):
            code, _, err, calls = cli([*options, "inspect"], lambda _: answer())
            self.assertEqual(code, 2)
            self.assertNotIn("Traceback", err)
            self.assertEqual(calls, 0)

    def test_preview_offline(self):
        code, out, _, calls = cli(["inspect"], lambda _: answer())
        self.assertEqual(code, 0)
        self.assertEqual(calls, 0)
        self.assertEqual(json.loads(out)["calls"], 0)
        self.assertEqual(json.loads(out)["max_calls"], 7)


# Stubs run only inside a temporary directory. Each grandchild ignores SIGTERM
# and holds a lock so cleanup can be checked without guessing a scheduling delay.
HOLDER = """import fcntl, os, signal, sys, time
from pathlib import Path
name = sys.argv[1]
signal.signal(signal.SIGTERM, signal.SIG_IGN)
with open(name + '.lock', 'w') as stream:
    fcntl.flock(stream, fcntl.LOCK_EX)
    Path(name + '.ready').write_text(str(os.getpid()))
    time.sleep(20)
"""
STUB = """import json, subprocess, sys, time
from pathlib import Path
req = json.loads(sys.stdin.read().splitlines()[-1])
subprocess.Popen([sys.executable, '-S', 'holder.py', req['role']])
time.sleep(20)
"""


@unittest.skipUnless(os.name == "posix" and " " not in sys.executable, "POSIX process groups")
class ProcessTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name)
        (self.project / "holder.py").write_text(HOLDER)
        stub = self.project / "codex"
        stub.write_text(f"#!{sys.executable} -S\n" + STUB)
        stub.chmod(0o700)

    def wait_ready(self, name):
        deadline = time.monotonic() + 8
        while not (self.project / f"{name}.ready").exists():
            if time.monotonic() > deadline:
                self.fail(f"{name} did not start")
            time.sleep(0.02)

    def check_released(self, name):
        import fcntl
        deadline = time.monotonic() + 2
        with (self.project / f"{name}.lock").open() as stream:
            while True:
                try:
                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    return
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        self.fail(f"{name} still holds the lock")
                    time.sleep(0.02)

    def test_timeout_removes_descendants(self):
        with patch.dict(os.environ, {"PATH": str(self.project)}):
            with self.assertRaises(subprocess.TimeoutExpired):
                review.codex_client(self.project, 2)(review.RULES + '\n{"role":"slow"}')
        self.wait_ready("slow")
        self.check_released("slow")

    def test_successful_cli_exit_stops_descendants(self):
        stub = self.project / "codex"
        stub.write_text(f"#!{sys.executable} -S\n" + STUB.replace(
            "time.sleep(20)", "while not Path('done.ready').exists(): time.sleep(0.01)\n"
            "Path(sys.argv[sys.argv.index('-o') + 1]).write_text('{}')"))
        with patch.dict(os.environ, {"PATH": str(self.project)}):
            self.assertEqual(review.codex_client(self.project, 5)(review.RULES + '\n{"role":"done"}'), {})
        self.wait_ready("done")
        self.check_released("done")

    def test_nonzero_cli_exit_stops_descendants(self):
        stub = self.project / "codex"
        stub.write_text(f"#!{sys.executable} -S\n" + STUB.replace(
            "time.sleep(20)", "while not Path('failed.ready').exists(): time.sleep(0.01)\nsys.exit(1)"))
        with patch.dict(os.environ, {"PATH": str(self.project)}):
            with self.assertRaises(RuntimeError):
                review.codex_client(self.project, 5)(review.RULES + '\n{"role":"failed"}')
        self.wait_ready("failed")
        self.check_released("failed")

    def test_cancel_both_threads_and_preserve_unrelated_group(self):
        command = [sys.executable, str(review.ROOT / "tools/review.py"), "--project", str(self.project),
                   "--live", "--timeout", "20", "inspect"]
        env = dict(os.environ, PATH=str(self.project))
        with subprocess.Popen([sys.executable, "-S", "holder.py", "unrelated"], cwd=self.project) as sibling:
            try:
                self.wait_ready("unrelated")
                for sig in (signal.SIGTERM, signal.SIGINT):
                    with self.subTest(sig=sig):
                        with subprocess.Popen(command, env=env, stdout=subprocess.PIPE,
                                              stderr=subprocess.PIPE, text=True) as process:
                            for role in (review.MAPPER, review.CHALLENGER):
                                self.wait_ready(role)
                            process.send_signal(sig)
                            out, err = process.communicate(timeout=6)
                            self.assertEqual(process.returncode, 2, err)
                            result = json.loads(out)
                            self.assertEqual(result["reason"], "cancelled")
                            self.assertEqual([e["error"] for e in result["errors"]], ["cancelled"]*2)
                            for role in (review.MAPPER, review.CHALLENGER):
                                self.check_released(role)
                                (self.project / (role + ".ready")).unlink()
                            self.assertIsNone(sibling.poll())
            finally:
                sibling.kill()
