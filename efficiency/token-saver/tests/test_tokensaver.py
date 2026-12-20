"""Unit tests for efficiency/token-saver/scripts/tokensaver.py."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "tokensaver.py"


def run_ts(*args, env_overrides=None, stdin_text=None):
    env = {k: v for k, v in os.environ.items() if k not in ("TOKEN_SAVER_STATE", "XDG_STATE_HOME")}
    if env_overrides:
        for k, v in env_overrides.items():
            if v is None:
                env.pop(k, None)
            else:
                env[k] = str(v)
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT), *args],
        input=stdin_text,
        text=True,
        capture_output=True,
        env=env,
        check=False,
    )


class TokenSaverStatePathTests(unittest.TestCase):
    def test_default_uses_xdg_fallback_local_state(self):
        with tempfile.TemporaryDirectory() as home:
            res = run_ts("accept", "My Job", "-", env_overrides={"HOME": home}, stdin_text="v1\n")
            self.assertEqual(res.returncode, 0, res.stderr)
            expected = Path(home) / ".local" / "state" / "token-saver" / "my-job" / "accepted.md"
            self.assertEqual(Path(res.stdout.strip()), expected)
            self.assertEqual(expected.read_text(), "v1\n")

            cur = run_ts("current", "My Job", env_overrides={"HOME": home})
            self.assertEqual(cur.returncode, 0, cur.stderr)
            self.assertEqual(cur.stdout, "v1\n")

    def test_xdg_state_home_is_respected(self):
        with tempfile.TemporaryDirectory() as tmp:
            xdg = Path(tmp) / "xdg-state"
            res = run_ts(
                "accept",
                "demo",
                "-",
                env_overrides={"HOME": tmp, "XDG_STATE_HOME": xdg},
                stdin_text="xdg-content",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            expected = xdg / "token-saver" / "demo" / "accepted.md"
            self.assertEqual(Path(res.stdout.strip()), expected)
            self.assertEqual(expected.read_text(), "xdg-content")

            cur = run_ts("current", "demo", env_overrides={"HOME": tmp, "XDG_STATE_HOME": xdg})
            self.assertEqual(cur.returncode, 0, cur.stderr)
            self.assertEqual(cur.stdout, "xdg-content")

    def test_token_saver_state_overrides_xdg(self):
        with tempfile.TemporaryDirectory() as tmp:
            xdg = Path(tmp) / "xdg-state"
            custom = Path(tmp) / "custom-state"
            res = run_ts(
                "accept",
                "demo",
                "-",
                env_overrides={"HOME": tmp, "XDG_STATE_HOME": xdg, "TOKEN_SAVER_STATE": custom},
                stdin_text="custom-content",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            expected = custom / "demo" / "accepted.md"
            self.assertEqual(Path(res.stdout.strip()), expected)
            self.assertEqual(expected.read_text(), "custom-content")

    def test_current_falls_back_to_legacy_claude_state_dir(self):
        with tempfile.TemporaryDirectory() as home:
            legacy = Path(home) / ".claude" / "state" / "token-saver" / "old-job"
            legacy.mkdir(parents=True)
            (legacy / "accepted.md").write_text("legacy-v1\n")

            cur = run_ts("current", "old-job", env_overrides={"HOME": home})
            self.assertEqual(cur.returncode, 0, cur.stderr)
            self.assertEqual(cur.stdout, "legacy-v1\n")

            # Once accepted under the new XDG path, primary takes precedence over legacy.
            acc = run_ts("accept", "old-job", "-", env_overrides={"HOME": home}, stdin_text="new-v2\n")
            self.assertEqual(acc.returncode, 0, acc.stderr)
            cur2 = run_ts("current", "old-job", env_overrides={"HOME": home})
            self.assertEqual(cur2.returncode, 0, cur2.stderr)
            self.assertEqual(cur2.stdout, "new-v2\n")

    def test_token_saver_state_does_not_leak_legacy_dir(self):
        with tempfile.TemporaryDirectory() as home:
            legacy = Path(home) / ".claude" / "state" / "token-saver" / "old-job"
            legacy.mkdir(parents=True)
            (legacy / "accepted.md").write_text("legacy-v1\n")
            custom = Path(home) / "isolated"

            cur = run_ts(
                "current",
                "old-job",
                env_overrides={"HOME": home, "TOKEN_SAVER_STATE": custom},
            )
            self.assertEqual(cur.returncode, 1)


if __name__ == "__main__":
    unittest.main()
