from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = ROOT.parent


class WindowsReleaseContractTests(unittest.TestCase):
    def test_legacy_script_launchers_are_removed(self):
        self.assertFalse((ROOT / "PC Checkup.vbs").exists())
        self.assertFalse((ROOT / "bootstrap.pyw").exists())

    def test_installer_is_per_user_without_admin_elevation(self):
        installer = (ROOT / "packaging" / "PC-Checkup.iss").read_text(encoding="utf-8")
        self.assertIn("PrivilegesRequired=lowest", installer)
        self.assertIn(r"{localappdata}\Programs\PC Checkup", installer)
        self.assertNotIn("PrivilegesRequired=admin", installer)

    def test_gui_build_is_windowed_and_not_upx_packed(self):
        spec = (ROOT / "packaging" / "pc_checkup.spec").read_text(encoding="utf-8")
        self.assertIn("console=False", spec)
        self.assertIn("upx=False", spec)
        self.assertIn("pc-checkup.manifest", spec)

    def test_manifest_does_not_request_elevation(self):
        manifest = (ROOT / "packaging" / "pc-checkup.manifest").read_text(encoding="utf-8")
        self.assertIn('level="asInvoker"', manifest)
        self.assertIn('uiAccess="false"', manifest)

    def test_runtime_does_not_launch_shells_or_network_clients(self):
        runtime_files = [ROOT / "main.py", ROOT / "pc_diagnostics" / "gui.py", ROOT / "pc_diagnostics" / "core.py"]
        for path in runtime_files:
            source = path.read_text(encoding="utf-8")
            self.assertNotIn("subprocess", source, path.name)
            self.assertNotIn("os.system", source, path.name)
            self.assertNotIn("requests", source, path.name)
            self.assertNotIn("urllib", source, path.name)

    def test_release_workflow_is_at_repository_root_and_audits_dependencies(self):
        workflow = (REPOSITORY_ROOT / ".github" / "workflows" / "windows-package.yml").read_text(encoding="utf-8")
        self.assertIn("pip-audit --strict", workflow)
        self.assertIn("Get-FileHash", workflow)
        self.assertIn("SignTool", workflow)


if __name__ == "__main__":
    unittest.main()
