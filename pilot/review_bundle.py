"""Prepare a private offline internal review ZIP from the exact pinned registry batches.
No credentials, local task database, raw source archives, rejected art or test fixtures.
"""
import argparse, hashlib, json, shutil, tempfile, zipfile
from pathlib import Path
from static_review import compose,PROJECT,SOURCES,APPROVAL_SOURCE,LEAD_SOURCE,ART_E_SOURCE,MASTER_SOURCE
from art_registry import Registry
from scene_pack import ScenePack
from art_decisions import check_runtime_pack
from atelier_preview import extract as extract_atelier, ARCHIVE_SHA as ART_F_SHA, ART_G_SHA
ROOT=Path(__file__).resolve().parent
# Explicit allowlist: do not copy arbitrary files from the developer's checkout.
RUNTIME='launch.py engine.py checkpoint.py original_checkpoint.py polling.py coordination.py scene_pack.py environment_preflight.py direction_c.py art_receipt.py art_decisions.py art_registry.py art_intake.py director_handoff.py workflow_briefing.py lead_review.py studio_layout.py studio_spaces.py studio_directory.py studio_identity.py atelier_preview.py protocol11.py scene_navigation.py art_batch01.py index.html office.js scene-pack.js scene-motion.js studio_overview.js seed.json'.split()
RUNTIME+=['assets/crew-atlas.png','assets/manifest.json']

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def write_deterministic_zip(root,output):
    """Stable member names, timestamps, permissions and ordering; same zlib version required for byte identity."""
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(root.rglob('*'),key=lambda p:p.relative_to(root).as_posix()):
            if p.is_file():
                info=zipfile.ZipInfo(p.relative_to(root.parent).as_posix(),date_time=(1980,1,1,0,0,0))
                info.create_system=3;info.external_attr=0o100644<<16
                z.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)

def build(art_store,output,source_revision,art_e=False,art_f_archive=None,art_g_archive=None):
    if art_g_archive is not None and art_f_archive is None:raise ValueError("ART-G comparison requires original ART-F baseline")
    if art_f_archive is not None and not art_e:raise ValueError('ART-F preview requires ART-E headquarters baseline')
    if not isinstance(source_revision,str) or len(source_revision)!=40 or any(c not in '0123456789abcdef' for c in source_revision):raise ValueError('Exact engineering commit SHA required')
    output=Path(output).resolve()
    if output.exists():raise ValueError('Immutable output exists; use a different name')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        root=Path(tmp)/'Monolith-Internal-Review';root.mkdir();pilot=root/'pilot';pilot.mkdir()
        scene=root/'headquarters'
        scene_evidence=compose(Registry(art_store),scene,include_approval=True,include_lead=True,proportions_review=True,include_art_e=art_e,master_scale_diagnostic=art_e)
        pack=ScenePack(scene);check_runtime_pack(pack)
        if pack.project!=PROJECT or pack.public.get('review_mode')!='static-internal' or pack.public['navigation']['nodes']:raise ValueError('Stationary internal review required')
        if art_f_archive is not None:extract_atelier(art_f_archive,root/'atelier',art_g_archive)
        for name in RUNTIME:
            dest=pilot/name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(ROOT/name,dest)
        shutil.copyfile(ROOT/'run_review.py',root/'run_review.py')
        (root/'Launch-Windows.cmd').write_text('@echo off\ncd /d "%~dp0"\nwhere py >nul 2>&1\nif errorlevel 1 goto fallback\npy -3 run_review.py\ngoto end\n:fallback\npython run_review.py\n:end\nif errorlevel 1 pause\n',encoding='utf-8',newline='\n')
        (root/'README.txt').write_text('MONOLITH STUDIO — PRIVATE INTERNAL REVIEW\n\nRequires Python 3.10+ and a local browser; no packages or service subscription. Extract the entire folder. Windows: double-click Launch-Windows.cmd. macOS/Linux: python3 run_review.py. Keep terminal open; Ctrl+C stops the local server. If the browser does not open, use the URL printed by the successfully started terminal. The bare local address also opens Monolith in this review bundle. If port 19001 is occupied, return to your running review or close the other process; no second instance is started. Default offline, no GitHub requests. The source is a curated recorded baseline, not live agent activity.\n\nOriginal headquarters artwork is for personal noncommercial internal review only. No public redistribution. Human sprites provisional: ART-E package uses sharper direct original-master exports (not independent redraws) and localized decorative rain. No character navigation or production creative acceptance. Pilot project uses functional overview/legacy diagnostic presentation, not a finished illustrated studio. No merge authorization.\n\nRun python3 run_review.py --verify-only to check exact file integrity. The Release identity panel shows the manifest-declared source revision and exact manifest SHA-256 after local verification; compare the published ZIP SHA-256 separately. The recorded project baseline is not the running release identity. Local data is created only when starting the review. This package does not contain prior private task databases or secrets.\n',encoding='utf-8',newline='\n')
        if art_f_archive is not None:
            with (root/'README.txt').open('a',encoding='utf-8',newline='\n') as readme:readme.write('\nOptional Atelier proof button opens six exact original ART-F diagnostic layers and the configured Pixel Art Director workstation. The main headquarters stays unchanged; the proof is not an accepted physical extension or navigation. Team overview separates character illustrations, HQ desk inspection points and isolated workstation proofs.\n')
        if art_g_archive is not None:
            with (root/'README.txt').open('a',encoding='utf-8',newline='\n') as readme:readme.write('\nAtelier proof defaults to the original B07-r6. Use the Artwork comparison selector for the two exact B07-r7 floor/trim layers. This is an isolated, unaccepted candidate; the main headquarters, four remaining atelier layers, geometry, roster and motion gates are unchanged.\n')
        files={p.relative_to(root).as_posix():dict(sha256=digest(p),bytes=p.stat().st_size) for p in sorted(root.rglob('*'),key=lambda p:p.relative_to(root).as_posix()) if p.is_file()}
        manifest=dict(version='1.0',source_revision=source_revision,project=PROJECT,creative_status='review-only',production_navigation=False,offline=True,files=files)
        manifest['source_archives']=dict(scene_evidence['source_archives'])
        if art_f_archive is not None:
            manifest['atelier_preview']=True
            manifest['source_archives']['mon-art-003-b07-r6']=ART_F_SHA
        if art_g_archive is not None:
            manifest['atelier_candidate']=True
            manifest['source_archives']['mon-art-003-b07-r7']=ART_G_SHA
        (root/'bundle.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8',newline='\n')
        staged=Path(tmp)/'review.zip'
        write_deterministic_zip(root,staged)
        with zipfile.ZipFile(staged) as z:
            if z.testzip() is not None:raise ValueError('ZIP CRC failure')
        staged.replace(output)
    return dict(path=str(output),sha256=digest(output),bytes=output.stat().st_size,files=len(files)+1,textures=len(pack.files),atelier_textures=(8 if art_g_archive is not None else 6) if art_f_archive is not None else 0,source_revision=source_revision)

def build_from_archives(archive_dir,output,source_revision,art_e=False,art_f_archive=None,art_g_archive=None):
    """Replay exact original archive intake in a fresh disposable registry, then build."""
    if art_f_archive is not None and not art_e:raise ValueError('ART-F preview requires ART-E headquarters baseline')
    if art_g_archive is not None and art_f_archive is None:raise ValueError("ART-G comparison requires original ART-F baseline")
    expected={**SOURCES,**APPROVAL_SOURCE,**LEAD_SOURCE}
    if art_e:expected.update(ART_E_SOURCE);expected.update(MASTER_SOURCE)
    archive_dir=Path(archive_dir)
    with tempfile.TemporaryDirectory(prefix='monolith-rebuild-') as tmp:
        registry=Registry(tmp)
        for ident,sha in expected.items():registry.receive(archive_dir/(ident+'.zip'),sha)
        if art_f_archive is not None:registry.receive(art_f_archive,ART_F_SHA)
        if art_g_archive is not None:registry.receive(art_g_archive,ART_G_SHA)
        return build(tmp,output,source_revision,art_e,art_f_archive,art_g_archive)

def main():
    p=argparse.ArgumentParser(description=__doc__);inputs=p.add_mutually_exclusive_group(required=True);inputs.add_argument('--art-store',type=Path);inputs.add_argument('--source-archives',type=Path,help='Rebuild a fresh registry from exact pinned original archives');p.add_argument('--output',type=Path,required=True);p.add_argument('--source-revision',required=True);p.add_argument('--art-e',action='store_true');p.add_argument('--art-f-archive',type=Path);p.add_argument('--art-g-archive',type=Path);a=p.parse_args();print(json.dumps((build_from_archives if a.source_archives else build)(a.source_archives or a.art_store,a.output,a.source_revision,a.art_e,a.art_f_archive,a.art_g_archive),indent=2))
if __name__=='__main__':main()
