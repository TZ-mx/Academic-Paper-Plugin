import json
import os
import subprocess
import tempfile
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

    def test_codex_install_repairs_missing_marketplace_source(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_root = Path(temporary_directory)
            codex_home = temporary_root / ".codex"
            codex_home.mkdir()
            config_path = codex_home / "config.toml"
            config_path.write_text(
                "\n".join(
                    [
                        "[marketplaces.academic-paper-tools]",
                        'last_updated = "2026-07-31T00:00:00Z"',
                        'source_type = "local"',
                        r"source = '\\?\Z:\missing\Academic-Paper-Agent'",
                        "",
                        "[projects.'example']",
                        'trust_level = "trusted"',
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            fake_codex = temporary_root / "fake-codex.ps1"
            manifest_path = (
                REPO_ROOT / "plugins" / "academic-paper-plugin" / ".codex-plugin" / "plugin.json"
            )
            plugin_version = json.loads(manifest_path.read_text(encoding="utf-8"))["version"]
            plugin_payload = json.dumps(
                {
                    "installed": [
                        {
                            "pluginId": "academic-paper-plugin@academic-paper-tools",
                            "version": plugin_version,
                            "enabled": True,
                        }
                    ]
                }
            )
            marketplace_payload = json.dumps(
                {
                    "marketplaces": [
                        {
                            "name": "academic-paper-tools",
                            "root": str(REPO_ROOT),
                        }
                    ]
                }
            )
            fake_codex.write_text(
                "\n".join(
                    [
                        'if ($args -contains "--version") {',
                        '    Write-Output "codex-cli 0.146.0"',
                        "    exit 0",
                        "}",
                        '$command = $args -join " "',
                        'if ($command -eq "plugin marketplace list --json") {',
                        f"    Write-Output '{marketplace_payload}'",
                        "    exit 0",
                        "}",
                        'if ($command -eq "plugin list --json") {',
                        f"    Write-Output '{plugin_payload}'",
                        "    exit 0",
                        "}",
                        'Write-Output "{}"',
                        "exit 0",
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            environment = os.environ.copy()
            environment["CODEX_HOME"] = str(codex_home)

            result = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(INSTALLER),
                    "-Target",
                    "Codex",
                    "-CodexExecutable",
                    str(fake_codex),
                ],
                cwd=REPO_ROOT,
                env=environment,
                text=True,
                encoding="utf-8",
                capture_output=True,
                check=False,
            )

            self.assertEqual(0, result.returncode, result.stderr)
            repaired_config = config_path.read_text(encoding="utf-8")
            self.assertIn(str(REPO_ROOT), repaired_config)
            self.assertNotIn(r"Z:\missing\Academic-Paper-Agent", repaired_config)
            self.assertIn("\n[projects.'example']", repaired_config)


if __name__ == "__main__":
    unittest.main()
