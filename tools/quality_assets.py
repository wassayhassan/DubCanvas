"""Fetch and verify the pinned separator assets for quality runtime checks."""
import hashlib
from pathlib import Path
import shutil
import urllib.request
import zipfile

MSST_REVISION = '84b1eac0887756b4f1a9d7a1ff49105939749ed2'
CHECKPOINT_SHA256 = 'abcfccf65446752a057f4a302c941479a54b7560ebf8d7bca039d2ea98e64cfc'
CHECKPOINT_MD5 = 'fea2868787551b0cff36cfcf7c3622a3'

def digest_file(path, algorithm="sha256"):
    h = hashlib.new(algorithm)
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''): h.update(block)
    return h.hexdigest()

def download(url, target, *, md5=None, sha256=None):
    target = Path(target)
    def verified(path):
        return (not md5 or digest_file(path, 'md5') == md5) and (not sha256 or digest_file(path) == sha256)
    if target.exists() and verified(target): return
    partial = target.with_suffix(target.suffix + '.partial')
    print('Downloading ' + target.name)
    try:
        with urllib.request.urlopen(url, timeout=60) as response, partial.open('wb') as output:
            count = 0
            while block := response.read(1024 * 1024):
                output.write(block); count += len(block)
                if count % (16 * 1024 * 1024) < len(block): print(f'{target.name}: {count // (1024 * 1024)} MB downloaded')
        if not verified(partial):
            raise RuntimeError('Official checkpoint checksum mismatch')
        partial.replace(target)
    finally: partial.unlink(missing_ok=True)

def download_checkpoint(target):
    # Mirror bytes were compared with the original authors' published MD5.
    # Pin both the mirror revision and the verified content SHA-256.
    mirror = 'https://huggingface.co/jsoncx/bandit-v2/resolve/fde0ff714b879259f3f436a0eb9046626f82a880/checkpoint-multi.ckpt'
    official = 'https://zenodo.org/records/12701995/files/checkpoint-multi.ckpt?download=1'
    try:
        download(mirror, target, md5=CHECKPOINT_MD5, sha256=CHECKPOINT_SHA256)
    except (OSError, RuntimeError):
        print('Retrying checkpoint download from original source')
        download(official, target, md5=CHECKPOINT_MD5, sha256=CHECKPOINT_SHA256)

def download_msst(assets):
    msst = assets / ('MSST-' + MSST_REVISION)
    if not (msst / 'inference.py').exists():
        archive = assets / 'msst.zip'
        download(f'https://github.com/ZFTurbo/Music-Source-Separation-Training/archive/{MSST_REVISION}.zip', archive)
        unpack = assets / 'msst-unpack'; unpack.mkdir(exist_ok=True)
        with zipfile.ZipFile(archive) as z:
            for item in z.infolist():
                destination = (unpack / item.filename).resolve()
                if not destination.is_relative_to(unpack.resolve()): raise RuntimeError('Invalid separation archive path')
            z.extractall(unpack)
        extracted = unpack / ('Music-Source-Separation-Training-' + MSST_REVISION)
        if msst.exists(): shutil.rmtree(msst)
        extracted.replace(msst); shutil.rmtree(unpack); archive.unlink()
    return msst
