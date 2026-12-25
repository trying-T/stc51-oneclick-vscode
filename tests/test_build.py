import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class BuildTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name) / "中文 工程"
        for folder in ("User", "App", "Public", "Headers"):
            (self.root / folder).mkdir(parents=True)
        self.entry = self.root / "User/main.c"
        self.entry.write_text('#include "api.h"\nvoid main(void){ a(); b(); }')
        (self.root / "Headers/api.h").write_text("void a(void); void b(void);\n")
        (self.root / "App/io.c").write_text("void a(void){volatile int x=VALUE; (void)x;}")
        (self.root / "Public/io.c").write_text("void b(void){}")
        (self.root / "App/unused.c").write_text("#error excluded")
        (self.root / "App/other.c").write_text("#error unlisted")
        self.project = self.root / "demo.uvproj"
        self.target = r"""<Target><TargetOption><Target51><C51><VariousControls>
          <IncludePath>.\Headers</IncludePath><Define>VALUE=3</Define>
          </VariousControls></C51></Target51></TargetOption><Groups><Group><Files>
          <File><FilePath>User\main.c</FilePath></File>
          <File><FilePath>App\io.c</FilePath></File>
          <File><FilePath>Public\io.c</FilePath></File>
          <File><FilePath>App\unused.c</FilePath><FileOption><CommonProperty>
          <IncludeInBuild>0</IncludeInBuild></CommonProperty></FileOption></File>
          </Files></Group></Groups></Target>"""

    def build(self, source, success=True):
        out = self.root / "test.hex"
        result = subprocess.run([sys.executable, "-I", "-B", ROOT / "backend/stc51.py",
                                 "build", source, out], capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        self.assertEqual(out.exists(), success)
        return result.stdout + result.stderr

    def test_project(self):
        self.project.write_text(f"<Project><Targets>{self.target}</Targets></Project>")
        self.assertIn("[3/3]", self.build(self.entry))
        self.assertFalse(list(self.root.rglob("*.rel")))

    def test_multiple_targets(self):
        self.project.write_text(f"<Project><Targets>{self.target * 2}</Targets></Project>")
        self.assertIn("多个 Keil 目标", self.build(self.entry, False))

    def test_missing_header(self):
        log = self.build(self.entry, False)
        self.assertIn("api.h", log)
        self.assertNotIn("returned non-zero", log)

    def test_standalone(self):
        for ext in ("asm", "c51"):
            self.build(ROOT / "examples/hello51" / ("hello51." + ext))
