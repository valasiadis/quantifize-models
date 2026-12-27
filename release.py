"""Puts a release of the title model together (quantifize's decision D254): python3 release.py 0.2.0 [older versions still offered…]

Takes dist/<version>/, writes dist/release/ with the version's files, catalog.json (which models there are, for which format,
with the size and SHA-256 of every file) and catalog.json.sig, signed with the key in ~/.config/quantifize/title-model-signing.pem.
The apps take nothing that isn't signed with it. Lose the key, and the apps have to be updated before they take a new model.

Then it makes the tag v<version>: main with these files in release/ on top, so main itself stays small. Pushing the tag
(git push origin v<version>) publishes it: .github/workflows/release.yml checks the files and makes the release. The key
never goes to GitHub.
"""
import hashlib, json, os, pathlib, shutil, subprocess, sys, tempfile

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
    tag = f"v{versions[0]}"
    subprocess.run([sys.executable, here / "verify.py", out, tag], check=True)
    commit(out, tag)
    print(f"To publish it: git push origin {tag}")


def commit(out, tag):
    """The tag's commit, without touching main or the files checked out."""
    def git(*args, **env):
        return subprocess.run(["git", "-C", here, *args], check=True, stdout=subprocess.PIPE, text=True, env={**os.environ, **env}).stdout.strip()
    with tempfile.TemporaryDirectory() as t:
        index = {"GIT_INDEX_FILE": f"{t}/index"}
        git("read-tree", "main", **index)
        for f in sorted(out.iterdir()):
            git("update-index", "--add", "--cacheinfo", f"100644,{git('hash-object', '-w', f)},release/{f.name}", **index)
        made = git("commit-tree", "-S", "-p", "main", "-m", f"Title model {tag[1:]}", git("write-tree", **index))
    git("tag", tag, made)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
