"""Per-user offline installer for the signed/versioned release payload.
No services, networking, elevated permissions or automatic startup.
"""
from pathlib import Path
import argparse,hashlib,json,os,shutil,sys,tempfile,zipfile,subprocess

VERSION='0.1.0-alpha.1'
def safe_member(root,name):
    p=Path(name)
    if p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name:raise ValueError('Unsafe archive path')
    result=(root/p).resolve()
    if root.resolve() not in result.parents:raise ValueError('Unsafe destination')
    return result

def install(payload,dest,expected):
    payload=Path(payload);dest=Path(dest).resolve();dest.parent.mkdir(parents=True,exist_ok=True)
    if hashlib.sha256(payload.read_bytes()).hexdigest()!=expected:raise RuntimeError('Payload checksum mismatch')
    if dest.exists():raise FileExistsError('This version already exists. Choose a new destination or remove it manually.')
    stage=Path(tempfile.mkdtemp(prefix='.emilia-install-',dir=dest.parent))
    try:
        with zipfile.ZipFile(payload) as z:
            for i in z.infolist():
                target=safe_member(stage,i.filename)
                if i.is_dir():target.mkdir(parents=True,exist_ok=True);continue
                if (i.external_attr>>16)&0o170000==0o120000:raise ValueError('Symlink not allowed')
                target.parent.mkdir(parents=True,exist_ok=True)
                with z.open(i) as src,target.open('wb') as out:shutil.copyfileobj(src,out)
        if not (stage/'python'/'python.exe').is_file() or not (stage/'bridge.py').is_file():raise RuntimeError('Unexpected payload')
        stage.rename(dest)
    finally:
        if stage.exists():shutil.rmtree(stage)
    return dest

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dest',type=Path,default=Path(os.environ.get('LOCALAPPDATA',str(Path.home()))) / 'Programs' / 'EmiliaBridge' / VERSION);p.add_argument('--no-pause',action='store_true');args=p.parse_args()
    base=Path(getattr(sys,'_MEIPASS',Path(__file__).parent/'build-payload'))
    expected=(base/'payload.sha256').read_text(encoding='ascii').strip()
    dest=install(base/'payload.zip',args.dest,expected)
    print(f'Installed to {dest}')
    report=subprocess.run([str(dest/'python'/'python.exe'),str(dest/'bridge.py'),'doctor'],cwd=dest,check=False)
    print('Run Start.cmd from the installation directory. Doctor exit:',report.returncode)
    if not args.no_pause:input('Press Enter to close.')
    return report.returncode
if __name__=='__main__':raise SystemExit(main())
