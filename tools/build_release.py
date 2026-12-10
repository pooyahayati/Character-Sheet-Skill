"""Build the portable skill ZIP from a committed Git tree and its MIT license."""
import argparse
import io
from pathlib import Path
import re
import subprocess
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SKILL = "character-sheet-skill"


def build(ref, output):
    commit = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", ref + "^{commit}"],
        cwd=ROOT, text=True).strip()
    tree = subprocess.check_output(
        ["git", "archive", "--format=zip", commit, "--", SKILL, "LICENSE"], cwd=ROOT)
    with zipfile.ZipFile(io.BytesIO(tree)) as source:
        files = {name: source.read(name) for name in source.namelist() if not name.endswith("/")}
    files[SKILL + "/LICENSE"] = files.pop("LICENSE")
    frontmatter = files[SKILL + "/SKILL.md"].decode("utf-8").split("---", 2)[1]
    match = re.search(r'^  version: "(\d+\.\d+\.\d+)"$', frontmatter, flags=re.MULTILINE)
    if not match:
        raise ValueError("The committed skill metadata needs a three-part version")
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as archive:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
    output.mkdir(parents=True, exist_ok=True)
    destination = output / f"{SKILL}-{match[1]}.zip"
    with destination.open("xb") as stream:
        try:
            stream.write(payload.getvalue())
        except OSError:
            stream.close()
            destination.unlink()
            raise
    return destination


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--ref", default="HEAD", help="Commit, branch or tag to package")
    cli.add_argument("--out", type=Path, required=True, help="Destination directory")
    args = cli.parse_args()
    print(build(args.ref, args.out))
