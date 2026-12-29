"""Pull a public Docker Hub image and unpack its layers into a plain directory (no root,
no container runtime). Handles OCI whiteouts. Usage: python3 pull_image.py repo tag dest"""
import json, os, sys, tarfile, urllib.request, shutil, io

repo, tag, dest = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(dest, exist_ok=True)


def get(url, token=None, accept=None):
    req = urllib.request.Request(url)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    if accept:
        req.add_header("Accept", accept)
    return urllib.request.urlopen(req, timeout=120)


tok = json.load(get(f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{repo}:pull"))["token"]
acc = ",".join([
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
])
m = json.load(get(f"https://registry-1.docker.io/v2/{repo}/manifests/{tag}", tok, acc))
if "manifests" in m:
    d = [x for x in m["manifests"] if x.get("platform", {}).get("architecture") == "amd64"][0]["digest"]
    m = json.load(get(f"https://registry-1.docker.io/v2/{repo}/manifests/{d}", tok, acc))
layers = m["layers"]
print("layers:", len(layers), "total MB:", round(sum(l["size"] for l in layers) / 1e6))
cache = os.path.join(os.path.dirname(dest), "layers")
os.makedirs(cache, exist_ok=True)
for i, l in enumerate(layers):
    fn = os.path.join(cache, l["digest"].replace(":", "_"))
    if not os.path.exists(fn) or os.path.getsize(fn) != l["size"]:
        with get(f"https://registry-1.docker.io/v2/{repo}/blobs/{l['digest']}", tok) as r, open(fn + ".part", "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        os.replace(fn + ".part", fn)
    print(f"layer {i + 1}/{len(layers)} downloaded", flush=True)
    with tarfile.open(fn, "r:*") as t:
        members = []
        for mem in t:
            name = mem.name.lstrip("./")
            base = os.path.basename(name)
            parent = os.path.dirname(name)
            if base == ".wh..wh..opq":
                p = os.path.join(dest, parent)
                if os.path.isdir(p):
                    for e in os.listdir(p):
                        q = os.path.join(p, e)
                        shutil.rmtree(q) if os.path.isdir(q) and not os.path.islink(q) else os.remove(q)
                continue
            if base.startswith(".wh."):
                q = os.path.join(dest, parent, base[4:])
                if os.path.lexists(q):
                    shutil.rmtree(q) if os.path.isdir(q) and not os.path.islink(q) else os.remove(q)
                continue
            if mem.isdev() or mem.isfifo():
                continue
            q = os.path.join(dest, name)
            if os.path.lexists(q) and not (os.path.isdir(q) and mem.isdir()):
                shutil.rmtree(q) if os.path.isdir(q) and not os.path.islink(q) else os.remove(q)
            mem.mode = (mem.mode | 0o200) & 0o7777
            mem.uid = mem.gid = os.getuid()
            members.append(mem)
        t.extractall(dest, members=members, filter="fully_trusted") if sys.version_info >= (3, 12) else t.extractall(dest, members=members)
    print(f"layer {i + 1}/{len(layers)} unpacked", flush=True)
print("done")
