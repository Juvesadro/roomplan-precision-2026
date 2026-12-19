"""Pack the optional pair report alongside the six unchanged Roomplan outputs."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo

SOURCE = Path(__file__).resolve().parent
PYTHON = [sys.executable, "-I", "-B", "-S"]
ORIGINAL = ("roomplan.pyz", "studio.csv", "studio.json", "demo.html", "require-E.html", "omit-D.html")
MORNINGS = ("morning-one", "morning-two")
PAIR = ("paircheck.py", "pairlogic.py", "pairview.py", "pairview.css", "pair-demo.csv")


def build():
    out = Path.cwd() / "dist"
    out.mkdir(exist_ok=True)
    target = out / "roomplan-pairs-demo.zip"
    with tempfile.TemporaryDirectory() as temp:
        # Keep the optional build independent of anything already in dist.
        subprocess.check_output([*PYTHON, str(SOURCE / "build.py")], cwd=temp)
        stage = Path(temp) / "dist"
        for name in PAIR:
            shutil.copyfile(SOURCE / name, stage / name)
        report = subprocess.check_output([*PYTHON, "paircheck.py", "--demo", "--format", "html"],
                                         cwd=stage)
        (stage / "pair-demo.html").write_bytes(report)
        examples = []
        for name in MORNINGS:
            filename = name + ".csv"
            shutil.copyfile(SOURCE / "examples" / filename, stage / filename)
            page = subprocess.check_output([*PYTHON, "paircheck.py", filename,
                                            "--pair", "A", "D", "--format", "html"], cwd=stage)
            (stage / (name + ".html")).write_bytes(page)
            examples.extend([filename, name + ".html"])
        with ZipFile(target, "w") as archive:
            for name in ORIGINAL + PAIR + ("pair-demo.html",) + tuple(examples):
                # Same fixed ZIP metadata as the base build, independent of the clock.
                info = ZipInfo(name, date_time=(2026, 12, 19, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, (stage / name).read_bytes())
    print("Built dist/roomplan-pairs-demo.zip. Extract it and open pair-demo.html.")


if __name__ == "__main__":
    build()
