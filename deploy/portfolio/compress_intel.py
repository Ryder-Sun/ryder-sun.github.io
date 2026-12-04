"""Prepare atomic gzip sidecars for large JSON in each published edition."""
import fcntl
import gzip
import os
import shutil
import tempfile
from pathlib import Path

ROOT = Path('/srv/intelligence-external/data')
MIN_SIZE = 64 * 1024


def compress_edition(edition):
    for source in edition.rglob('*.json'):
        if source.is_symlink() or not source.is_file():
            continue
        stat = source.stat()
        if stat.st_size < MIN_SIZE:
            continue
        destination = source.with_suffix('.json.gz')
        if destination.is_file() and destination.stat().st_mtime_ns == stat.st_mtime_ns:
            continue
        with tempfile.NamedTemporaryFile(dir=source.parent, prefix='.gzip-', delete=False) as temporary:
            pending = Path(temporary.name)
            try:
                with source.open('rb') as original, gzip.GzipFile(
                    filename='', mode='wb', fileobj=temporary, compresslevel=3, mtime=0,
                ) as compressed:
                    shutil.copyfileobj(original, compressed, length=128 * 1024)
                temporary.flush()
                os.fchmod(temporary.fileno(), 0o644)
                os.utime(pending, ns=(stat.st_atime_ns, stat.st_mtime_ns))
                pending.replace(destination)
            finally:
                pending.unlink(missing_ok=True)


def main():
    with (ROOT / '.publish.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            return  # Publication is active. The retry timer will reconcile the new edition.
        current = (ROOT / 'current').resolve(strict=True)
        if current.parent != ROOT or not current.name.startswith('edition-'):
            raise ValueError('Unexpected edition directory')
        compress_edition(current)


if __name__ == '__main__':
    main()
