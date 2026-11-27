"""Personal offline-ready preview from verified runtime/media caches, not a publication.

Never copy business directories or secrets. Public redistribution needs a separate
third-party/source-availability review, especially for the selected GPL FFmpeg.
"""
import argparse
import base64
import csv
import hashlib
import json
from pathlib import Path,PurePosixPath
import shutil
import zipfile
import build_windows as build
import release_check
import setup_core


def vision_files(root):
    chosen=set()
    for record in root.glob('*.dist-info/RECORD'):
        for row in csv.reader(record.read_text(encoding='utf8').splitlines()):
            if not row:continue
            if len(row)!=3:raise ValueError('Invalid package RECORD')
            name,checksum,size=row
            rel=PurePosixPath(name)
            if '\\' in name or ':' in name:raise ValueError('Unsafe package path')
            if rel.is_absolute() or '..' in rel.parts:continue  # pip entry points are not needed.
            file=root/Path(rel)
            if root.resolve() not in file.resolve().parents:raise ValueError('Package path escapes root')
            if file.suffix=='.pyc' or '__pycache__' in file.parts:continue
            if not file.is_file() or file.is_symlink():raise ValueError('Missing vision package entry: '+name)
            if checksum:
                algorithm,expected=checksum.split('=',1)
                if algorithm!='sha256' or base64.urlsafe_b64encode(hashlib.sha256(file.read_bytes()).digest()).decode().rstrip('=')!=expected:
                    raise ValueError('Vision package checksum mismatch: '+name)
            elif file!=record:raise ValueError('Unhashed vision package entry: '+name)
            chosen.add(file)
    if not chosen:raise ValueError('No installed vision package records')
    return sorted(chosen)


def build_ready(previous,media_cache,destination):
    if destination.exists():raise ValueError('Use a new destination')
    files,issues=release_check.audit()
    if issues:raise ValueError('\n'.join(issues))
    manifest=json.loads((previous/'bundle-manifest.json').read_text(encoding='utf8'))
    runtime=[r for r in manifest['files'] if r['path'].startswith(('tools/python/','tools/node/'))]
    if not runtime:raise ValueError('Runtime manifest missing')
    for row in runtime:
        rel=PurePosixPath(row['path'])
        if rel.is_absolute() or '..' in rel.parts or '\\' in row['path'] or ':' in row['path'] or build.digest(previous/row['path'])!=row['sha256']:raise ValueError('Runtime checksum mismatch')
    vision=vision_files(previous/'tools/vision_packages')
    root=destination/'PiankeStudio';root.mkdir(parents=True)
    for file in release_check.runtime_files(files,root=build.ROOT):
        target=root/file.relative_to(build.ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file,target)
    fonts=build.bundle_fonts(root)
    for row in runtime:
        target=root/row['path'];target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(previous/row['path'],target)
    for file in vision:
        target=root/'tools/vision_packages'/file.relative_to(previous/'tools/vision_packages')
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file,target)
    archive=media_cache/'ffmpeg.zip'
    sha=build.digest(archive)
    if sha not in (media_cache/'sha256.txt').read_text(encoding='utf-8-sig'):raise ValueError('Cached FFmpeg publisher checksum mismatch')
    setup_core.unpack_verified(archive,sha,root/'tools/ffmpeg/bin')
    if not list((root/'tools/ffmpeg').glob('*LICENSE*')):raise ValueError('FFmpeg license missing')
    build.compile_launcher(root);build.assert_clean(root)
    proof={'version':'local-ready-preview','note':'Personal ready-to-run preview; not cleared for public redistribution. No business data, media or API keys. Optional CLIP/ASR/translation models not included.',
           'fonts':fonts,'ffmpeg_archive_sha256':sha,'files':build.inventory(root)}
    (root/'bundle-manifest.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf8')
    output=destination/'PiankeStudio-local-ready-portable.zip'
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED) as zipped:
        for file in sorted(root.rglob('*')):
            if file.is_file():zipped.write(file,'PiankeStudio/'+file.relative_to(root).as_posix())
    output.with_suffix('.zip.sha256').write_text(build.digest(output)+'  '+output.name+'\n',encoding='utf8')
    print('Ready local preview: '+str(output),flush=True)
    return output


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--previous',required=True,type=Path);p.add_argument('--media-cache',required=True,type=Path);p.add_argument('--destination',required=True,type=Path)
    a=p.parse_args();build_ready(a.previous.resolve(),a.media_cache.resolve(),a.destination.resolve())
