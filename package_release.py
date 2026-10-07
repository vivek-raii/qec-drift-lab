"""Package only explicit project outputs; exclude environments and other work."""
from pathlib import Path
import hashlib,json,zipfile
ROOT=Path(__file__).resolve().parent

def main():
    web=ROOT/'web'
    with zipfile.ZipFile(ROOT/'qec-drift-web.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(web.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(web))
    files=[p for p in ROOT.iterdir() if p.is_file() and p.suffix in ('.py','.md','.txt','.json','.ps1')]
    for name in ['results','verification','figures','web']:
        files.extend(p for p in (ROOT/name).rglob('*') if p.is_file())
    with zipfile.ZipFile(ROOT/'qec-drift-complete.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(files):z.write(p,p.relative_to(ROOT))
    manifest={}
    for name in ['qec-drift-web.zip','qec-drift-complete.zip']:
        p=ROOT/name
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            assert all(not name.startswith('/') and '..' not in Path(name).parts for name in z.namelist())
        manifest[name]=dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    (ROOT/'release-checksums.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
