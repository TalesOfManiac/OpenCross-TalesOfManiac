import hashlib, json, lzma, subprocess, sys
from pathlib import Path
here=Path(__file__).resolve().parent
r7=here.parent/"rc7"
subprocess.run([sys.executable,str(r7/"unpack_rc7.py")],check=True)
raw=(here/"rc8-launch.xz").read_bytes()
assert hashlib.sha256(raw).hexdigest()=="c90b82bfd419a7ff389e52fd628e19b36f3d440a7f6bc1f137b85e5cb1ea62b0"
data=json.loads(lzma.decompress(raw,memlimit=128*1024*1024))
for n in ("Core.ps1","Transaction.ps1","Restore.ps1"):
    (here/n).write_bytes((r7/n).read_bytes())
for n,v in data["overlay"].items():
    assert n in ("Install.ps1","UI.ps1","Extras.ps1")
    a=(r7/n).read_bytes()
    assert hashlib.sha256(a).hexdigest()==v["base_sha"]
    lines=a.decode("utf-8").splitlines(keepends=True)
    for i,j,s in reversed(v["ops"]):
        lines[i:j]=[s]
    b="".join(lines).encode("utf-8")
    assert hashlib.sha256(b).hexdigest()==v["sha"]
    (here/n).write_bytes(b)
    print("Verified RC8",n)
for n,v in data["new"].items():
    assert n in ("Start_RC8.ps1","test_start.ps1")
    b=v["text"].encode("ascii")
    assert hashlib.sha256(b).hexdigest()==v["sha"]
    (here/n).write_bytes(b)
    print("Verified",n)
