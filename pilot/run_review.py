"""Verify an extracted private review package, then start the local offline app."""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path,PurePosixPath

ROOT=Path(__file__).resolve().parent

def verify(root,manifest_bytes=None):
    root=Path(root).resolve();m=json.loads((root/'bundle.json').read_bytes() if manifest_bytes is None else manifest_bytes)
    if not isinstance(m,dict) or not isinstance(m.get('source_revision'),str) or not re.fullmatch(r'[0-9a-f]{40}',m['source_revision']) or m.get('project')!='flyingdurian/Monolith-Studio':raise ValueError('Invalid release revision or project')
    if m.get('version')!='1.0' or m.get('creative_status')!='review-only' or m.get('production_navigation') is not False or m.get('offline') is not True:raise ValueError('Not an offline review-only package')
    files=m['files']
    if not isinstance(files,dict) or not files or not {'pilot/launch.py','headquarters/scene.json','run_review.py'}<=set(files):raise ValueError('Missing review files')
    for name,row in files.items():
        rel=PurePosixPath(name)
        if rel.is_absolute() or '..' in rel.parts or '\\' in name:raise ValueError('Invalid manifest path')
        p=root.joinpath(*rel.parts)
        if not p.resolve().is_relative_to(root) or p.is_symlink() or not p.is_file():raise ValueError('Missing or unsafe file: '+name)
        b=p.read_bytes()
        if len(b)!=row['bytes'] or hashlib.sha256(b).hexdigest()!=row['sha256']:raise ValueError('File integrity mismatch: '+name)
    # New releases bind their declared source ledger to the verified scene evidence.
    # This is a consistency check, not a digital signature; compare the published ZIP SHA separately.
    if 'source_archives' in m:
        ledger=m['source_archives']
        if not isinstance(ledger,dict) or not ledger or not all(isinstance(k,str) and isinstance(v,str) and re.fullmatch(r'[0-9a-f]{64}',v) for k,v in ledger.items()) or 'headquarters/review-evidence.json' not in files:
            raise ValueError('Invalid source archive ledger')
        evidence=json.loads((root/'headquarters/review-evidence.json').read_text(encoding='utf-8'))
        expected=dict(evidence['source_archives'])
        if m.get('atelier_preview') is True:
            expected['mon-art-003-b07-r6']='6972977fb9607d2e9aa7c4b0cf4ee1434fc1d70b5308adfddd30194ec5855bbf'
        if ledger!=expected:raise ValueError('Source archive ledger mismatch')
    # Prevent unlisted executable/module or scene files from silently joining runtime.
    for base in ('pilot','headquarters','atelier'):
        for p in (root/base).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts and p.relative_to(root).as_posix() not in files:raise ValueError('Unexpected runtime file: '+str(p.relative_to(root)))
    return m

def verified_identity(root):
    """Verify exact manifest bytes and all listed files before reporting local identity.
    Manifest-declared revision is not a signature or verification of the original ZIP.
    """
    root=Path(root);raw=(root/'bundle.json').read_bytes();m=verify(root,raw)
    return m,dict(mode='verified-offline-package',source_revision=m['source_revision'],manifest_sha256=hashlib.sha256(raw).hexdigest(),verified_files=len(m['files']),source_archives=len(m.get('source_archives',{})),creative_status='review-only',production_navigation=False)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify-only',action='store_true');p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    try:m,identity=verified_identity(ROOT)
    except (OSError,ValueError,KeyError,TypeError) as e:raise SystemExit('Review package verification failed. Extract a fresh exact archive before launching: '+str(e)) from None
    print('Verified private review package: '+m['source_revision']+' · manifest SHA256 '+identity['manifest_sha256'],flush=True)
    if a.verify_only:return
    cmd=[sys.executable,'-B',str(ROOT/'pilot/launch.py'),'--offline','--review-bundle','--initial-project',m['project'],'--scene-pack',str(ROOT/'headquarters'),'--data-dir',str(ROOT/'local-data')]
    if m.get('atelier_preview') is True:cmd.extend(['--atelier-preview',str(ROOT/'atelier')])
    if a.no_browser:cmd.append('--no-browser')
    raise SystemExit(subprocess.call(cmd,cwd=ROOT/'pilot'))
if __name__=='__main__':main()
