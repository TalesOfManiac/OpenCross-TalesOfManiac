"""Reconstruct exact RC7 source overlay from verified RC6. No private art or game data."""
import hashlib
import json
import lzma
import shutil
import subprocess
import sys
from pathlib import Path
here = Path(__file__).resolve().parent
r6 = here.parent / "r6"
subprocess.run([sys.executable, str(r6 / "unpack_full_qa.py")], check=True)
bundle = b"".join((here / f"overlay.{i}.xzpart").read_bytes() for i in range(4))
if hashlib.sha256(bundle).hexdigest() != "3d88b332e9bd72c19f9976d0cb9ba7c85c8943d3491bfe727dfb12c46f39108f":
    raise SystemExit("Incorrect RC7 overlay")
data = json.loads(lzma.decompress(bundle, memlimit=128*1024*1024))
base = (r6 / "Install.ps1").read_bytes()
if hashlib.sha256(base).hexdigest() != data["rc6_sha"]:
    raise SystemExit("Wrong RC6 base")
lines = base.decode("utf-8").splitlines(keepends=True)
for start,end,replacement in reversed(data["ops"]):
    lines[start:end] = [replacement]
result = "".join(lines).encode("utf-8")
if hashlib.sha256(result).hexdigest() != "082b100bdf7dcafbefa26236b89c3fc56459b2a3cb68beecce428722bc18da77":
    raise SystemExit("Wrong RC7 source")
(here / "Install.ps1").write_bytes(result)
expected = {
"UI.ps1":"5ab79c947453c6292dea0e8d7969980e2dcdeb8ea59ae5778ce1dbb2d1eb6da6",
"test_rc7.ps1":"bf927c55cb37d93dbb1e14e015591878b8cb33a053a97786dfca6fcf68804073",
"qa_rc7.ps1":"799b2cee146249ed0a8e780fc0a96bf6207bdb771f3a7ff46b69a2b78ccb8e6d",
"make_icon_resource.py":"65428b596f21ab0319b36688231053ebe0ed60ae6463f5b7fc132ab225eb0673",
"build_installer.py":"9b4eea864a1d2481efaf95cde67255f35910b6c0285ab7a7640f5da0c50fc02b",
"bootstrap/go.mod":"72c401d4d31e27fc06d41577f6a0cb9cd3ff0503d004dd23c5b01b1c875a835e",
"bootstrap/main.go":"566c1d9037696aeef6a307b4307fcb05938ac01d6d790202794954a75d22c7e0",
"bootstrap/main_test.go":"ed1e2e6b481ecbb5bfa8da3729d3a757cdeec36328c8a361879ca143e61d6c1d",
"bootstrap/run_windows.go":"584989f51dc0efe64179f14682beeb35cd6357e540bf89da217a47acbeff40c9",
"bootstrap/run_other.go":"ee281ad23c437d8c30aacb19580fe7b448933a2fd22b251f656f2293e9a9c1ca"}
if set(data["files"]) != set(expected):
    raise SystemExit("Unexpected file list")
for name,digest in expected.items():
    raw=data["files"][name].encode("utf-8")
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise SystemExit("Source hash mismatch: "+name)
    path=here / name
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(raw)
    print("Verified",name)
for name in ("Core.ps1","Extras.ps1","Transaction.ps1","Restore.ps1","test_core.ps1","test_installer.ps1","test_full_install.ps1"):
    shutil.copyfile(r6/name,here/name)
print("RC7 QA source reconstructed")
