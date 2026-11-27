"""Reuse verified local subtitle models without downloading or replacing existing files."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

from setup_translation import SHA, FILE, TAG


def digest(path):
    with Path(path).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def checked_copy(source, destination):
    source, destination = Path(source), Path(destination)
    expected = digest(source)
    if destination.exists():
        if not destination.is_file() or digest(destination) != expected:
            raise ValueError('Refusing to replace different file: ' + str(destination))
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    with source.open('rb') as incoming, destination.open('xb') as outgoing:
        shutil.copyfileobj(incoming, outgoing)
    if digest(destination) != expected:
        raise ValueError('Copied file checksum mismatch: ' + str(destination))


def import_models(source, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source == destination:
        raise ValueError('Choose a different destination project.')
    whisper = source/'models/faster-whisper-base'
    manifest = json.loads((whisper/'download_manifest.json').read_text(encoding='utf8'))
    required = {'config.json', 'model.bin', 'tokenizer.json', 'vocabulary.txt'}
    entries = manifest['files']
    if {entry['file'] for entry in entries} != required or len(entries) != len(required):
        raise ValueError('Unexpected Whisper manifest.')
    for entry in entries:
        file = whisper/entry['file']
        if file.stat().st_size != entry['bytes'] or digest(file) != entry['sha256']:
            raise ValueError('Whisper model checksum mismatch: ' + file.name)
    qwen = source/'models/qwen3-4b'
    if digest(qwen/FILE) != SHA:
        raise ValueError('Qwen model checksum mismatch.')
    translation = json.loads((qwen/'download_manifest.json').read_text(encoding='utf8'))
    archive = source/'cache/translation'/f'llama-{TAG}-bin-win-cpu-x64.zip'
    if digest(archive) != translation['runtime_archive_sha256']:
        raise ValueError('llama.cpp archive checksum mismatch.')
    # Verify installed binaries against the saved official archive before copying.
    runtime = source/'tools/llama-cpp'
    with zipfile.ZipFile(archive) as zipped:
        for file in runtime.iterdir():
            if file.suffix.lower() not in ('.dll', '.exe'):
                continue
            expected = hashlib.sha256(zipped.read(file.name)).hexdigest()
            if digest(file) != expected:
                raise ValueError('Runtime checksum mismatch: ' + file.name)
    for folder, names in ((whisper, sorted(required | {'LICENSE.txt', 'download_manifest.json'})),
                          (qwen, [FILE, 'LICENSE', 'README.md', 'download_manifest.json'])):
        for name in names:
            checked_copy(folder/name, destination/folder.relative_to(source)/name)
    for file in runtime.iterdir():
        if file.is_file():
            checked_copy(file, destination/'tools/llama-cpp'/file.name)
    return {'models': ['faster-whisper-base', 'Qwen3-4B-Q4_K_M'], 'checksums_verified': True, 'api_calls': 0}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True)
    parser.add_argument('--destination', required=True)
    args = parser.parse_args()
    print(json.dumps(import_models(args.source, args.destination), ensure_ascii=False))
