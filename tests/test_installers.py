import subprocess
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
INSTALLER = REPO_ROOT / "install.ps1"


class InstallerTests(unittest.TestCase):
    def _run_check_only(self, target: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(INSTALLER),
                "-Target",
                target,
                "-CheckOnly",
            ],
            cwd=REPO_ROOT,
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=False,
        )

    def test_each_install_target_passes_check_only(self) -> None:
        for target in ("Codex", "Claude", "Both"):
            with self.subTest(target=target):
                result = self._run_check_only(target)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertIn("Preflight check passed", result.stdout)

    def test_auto_target_is_rejected(self) -> None:
        result = self._run_check_only("Auto")

        self.assertNotEqual(0, result.returncode)


if __name__ == "__main__":
    unittest.main()
