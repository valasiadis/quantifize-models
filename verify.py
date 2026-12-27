"""Checks a release before it's published: python3 verify.py <folder> <tag>. Signed with our key, whole, and the version the tag says."""
import hashlib, json, pathlib, subprocess, sys

folder, tag = pathlib.Path(sys.argv[1]), sys.argv[2]
key = pathlib.Path(__file__).parent / "signing-key.pub"
subprocess.run(["openssl", "dgst", "-sha256", "-verify", key, "-signature", folder / "catalog.json.sig", folder / "catalog.json"], check=True)
models = json.loads((folder / "catalog.json").read_text())["models"]
mine = [m for m in models if f"v{m['version']}" == tag]
if len(mine) != 1:
    sys.exit(f"the catalog doesn't have {tag}")
expected = {"catalog.json", "catalog.json.sig"}
for f in mine[0]["files"]:
    data = (folder / f["name"]).read_bytes()
    if f["path"] != f"download/{tag}/{f['name']}" or len(data) != f["size"] or hashlib.sha256(data).hexdigest() != f["sha256"]:
        sys.exit(f"{f['name']} isn't what the catalog says")
    expected.add(f["name"])
if {p.name for p in folder.iterdir()} != expected:
    sys.exit("files the catalog doesn't know")
print(f"{tag}: signed and whole")
