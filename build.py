"""Build only the explicit application files. No package manager or network."""
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZipInfo

SOURCE = Path(__file__).resolve().parent
FILES = (
    "__main__.py", "app/__init__.py", "app/cli.py", "app/intake.py",
    "app/output.py", "app/planning.py", "app/report.py", "app/roomplan.css",
    "app/examples/studio.csv", "app/examples/studio.json",
)


def build():
    out = Path.cwd() / "dist"
    out.mkdir(exist_ok=True)
    app = out / "roomplan.pyz"
    with ZipFile(app, "w") as archive:
        for name in FILES:
            # Normalized metadata makes the bytes independent of the build time.
            info = ZipInfo(name, date_time=(2026, 12, 19, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (SOURCE / name).read_bytes())
    for name in ("studio.csv", "studio.json"):
        (out / name).write_bytes((SOURCE / "app" / "examples" / name).read_bytes())
    for key, name in (("C", "demo.html"), ("E", "require-E.html"), ("D", "omit-D.html")):
        rendered = subprocess.check_output([sys.executable, "-I", "-B", "-S", str(app),
                                            "--demo", "--explain", key, "--format", "html"])
        (out / name).write_bytes(rendered)
    print("Built dist/roomplan.pyz, two examples and three standalone HTML reports.")


if __name__ == "__main__":
    build()
