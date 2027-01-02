"""Build offline B2 previews from the archived GLBs and the original contact print.
Write only to dist; the authoritative high and low meshes are read-only inputs.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[1]
MODELS = SITE / "models" / "b2"
FILM = SITE / "art" / "storyboard" / "REDLINE.html"
OUT = SITE / "dist"
BOARD = OUT / "REDLINE-V4-Storyboard"
VIEWS = OUT / "REDLINE-V4-Low"


def unpack_photos(folder):
    # The archive is also the contact sheet source. Read only its data block.
    from story.build import SHOTS
    text = FILM.read_text("utf-8")
    marker = '<script type="application/json" id="photos">'
    media = json.loads(text.split(marker, 1)[1].split("</script>", 1)[0])
    folder.mkdir(parents=True, exist_ok=True)
    for name in SHOTS:
        (folder / (name + ".webp")).write_bytes(base64.b64decode(media[name], validate=True))
    for clip in ("drive.mp4", "eyes.mp4", "fingers.mp4", "leave.mp4"):
        (folder / clip).write_bytes(base64.b64decode(media[clip], validate=True))
    for label in ("title", "tail"):
        (folder / (label + ".json")).write_text(json.dumps(media["light"][label]), encoding="utf-8")


def run(args, temp):
    release = temp / "release"
    release.mkdir()
    VIEWS.mkdir(parents=True, exist_ok=True)
    BOARD.mkdir(parents=True, exist_ok=True)
    deps = Path(os.environ.get("REDLINE_MODULES", HERE / "node_modules")).resolve()
    os.environ.update(
        REDLINE_MODULES=str(deps),
        NODE_PATH=os.pathsep.join(filter(None, (str(deps), os.environ.get("NODE_PATH")))),
        REDLINE_TRANSFER=str(temp),
        REDLINE_PROOFS=str(temp / "proofs"),
        REDLINE_MODELS=str(VIEWS),
        REDLINE_BOARD=str(BOARD),
        REDLINE_HTML_ONLY="1",
        PYTHONUTF8="1",
    )

    def node(*params):
        subprocess.run(["node", *params], cwd=HERE, check=True)

    def python(name):
        subprocess.run([sys.executable, "-X", "utf8", name], cwd=HERE, check=True)

    manifest = json.loads((MODELS / "manifest.json").read_text("utf-8"))
    for level in ("tour", "detail"):
        name = "Redline-" + level + ".glb" if args.models else level.title() + ".html"
        source = MODELS / name
        with source.open("rb") as fp:
            if hashlib.file_digest(fp, "sha256").hexdigest() != manifest[level]["files"][name]["sha256"]:
                raise ValueError("Archive checksum mismatch for " + name)
        if args.models:
            shutil.copyfile(source, release / name)
            meta = {"drawn": manifest[level]["triangles"]}
            (release / (level + ".json")).write_text(json.dumps(meta), encoding="utf-8")
        else:
            shutil.copyfile(source, VIEWS / name)
    if args.models:
        shutil.copyfile(HERE / "viewer" / "cameras.json", release / "cameras.json")
        python("pack.py")
        node("viewer/inspector.cjs")
    if args.reshoot:
        node("story/shoot.cjs", "0")
        node("story/action.cjs")
    else:
        unpack_photos(temp / "proofs" / "plates")
    python("story/build.py")
    if args.prints:
        node("story/proof.cjs", "1920", "1080", "123456", "final")
        node("story/sheets.cjs", "story")
    if args.check:
        node("story/verify.cjs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", action="store_true", help="Repack the viewers from the registered GLBs")
    parser.add_argument("--reshoot", action="store_true", help="Render the current camera script (implies --models)")
    parser.add_argument("--prints", action="store_true", help="Print the six key frames and the overview")
    parser.add_argument("--check", action="store_true", help="Check the offline interactions and playback in Chrome")
    options = parser.parse_args()
    options.models |= options.reshoot
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT, prefix="b2-rebuild-") as directory:
        run(options, Path(directory))
