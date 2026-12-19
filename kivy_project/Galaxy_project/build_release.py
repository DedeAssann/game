"""Build and validate a native, portable one-folder release, then ZIP it."""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gui-test",action="store_true",help="also run isolated graphical self-test")
    args=parser.parse_args()
    if sys.platform not in ("win32","linux"):
        parser.error("This release recipe targets Windows or Linux")
    from journey_release import verify_assets
    verify_assets()
    dist=ROOT/"dist"
    subprocess.run([sys.executable,"-m","PyInstaller","--noconfirm","--clean","--log-level","INFO",
                    "--distpath",str(dist),"--workpath",str(ROOT/"build"),
                    str(ROOT/"GalaxyJourney.spec")],cwd=ROOT,check=True,
                   env={**os.environ,"KIVY_LOG_MODE":"PYTHON"})
    bundle=dist/"GalaxyJourney"
    exe=bundle/("GalaxyJourney.exe" if sys.platform=="win32" else "GalaxyJourney")
    subprocess.run([str(exe),"--verify-bundle"],cwd=dist,check=True,timeout=90)
    if args.gui_test:
        subprocess.run([str(exe),"--self-test"],cwd=dist,check=True,timeout=60)
    # Copy the user-facing instructions next to the executable as well.
    shutil.copyfile(ROOT/"RELEASE_NOTES.md",bundle/"README.md")
    arch={"AMD64":"x64","x86_64":"x64","aarch64":"arm64","ARM64":"arm64"}.get(platform.machine(),platform.machine())
    os_name="windows" if sys.platform=="win32" else "linux"
    archive=Path(shutil.make_archive(str(dist/f"GalaxyJourney-1.0-{os_name}-{arch}"),"zip",dist,bundle.name))
    checksum=hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix(".zip.sha256").write_text(f"{checksum}  {archive.name}\n",encoding="ascii")
    print(f"Built {archive}\nSHA-256: {checksum}")


if __name__=="__main__":
    main()
