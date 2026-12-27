"""Puts a release of the title model together (quantifize's decision D254): python3 release.py 0.2.0 [older versions still offered…]

Takes dist/<version>/, writes dist/release/ with the version's files, catalog.json (which models there are, for which format,
with the size and SHA-256 of every file) and catalog.json.sig, signed with the key in ~/.config/quantifize/title-model-signing.pem.
The apps take nothing that isn't signed with it. Lose the key, and the apps have to be updated before they take a new model.

On GitHub: a release tagged v<version>, with everything in dist/release/ attached, marked as the latest.
"""
import hashlib, json, pathlib, shutil, subprocess, sys

FILES = ["model.json", "tokenizer.json", "reader.int8.onnx"]
KEY = pathlib.Path.home() / ".config/quantifize/title-model-signing.pem"
here = pathlib.Path(__file__).parent


def entry(version):
    folder = here / "dist" / version
    info = json.loads((folder / "model.json").read_text())
    assert info["version"] == version, f"model.json says {info['version']}"
    return {"format": info["format"], "version": version, "files": [
        {"name": n, "path": f"download/v{version}/{n}", "size": (folder / n).stat().st_size, "sha256": hashlib.sha256((folder / n).read_bytes()).hexdigest()}
        for n in FILES]}


def main(versions):
    out = here / "dist" / "release"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for n in FILES:
        shutil.copy(here / "dist" / versions[0] / n, out / n)
    catalog = out / "catalog.json"
    catalog.write_text(json.dumps({"models": [entry(v) for v in versions]}, indent=1))
    subprocess.run(["openssl", "dgst", "-sha256", "-sign", KEY, "-out", f"{catalog}.sig", catalog], check=True)
    print(f"{out}: attach all {len(list(out.iterdir()))} files to the release v{versions[0]}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
