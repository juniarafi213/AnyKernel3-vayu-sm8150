#!/usr/bin/env python3
"""Package existing vayu build outputs without recompiling or flashing."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import struct
import subprocess
import tarfile
import tempfile
import zipfile

INSTALLER_COMMIT = 'd1e8a3cec7c6e8cdcc868fe679ec77043cfb1ead'
DTBS = ['sm8150-xiaomi.dtb', 'sm8150-v2-xiaomi.dtb',
        'sm8150p-xiaomi.dtb', 'sm8150p-v2-xiaomi.dtb']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--boot-dir', required=True, type=Path)
    parser.add_argument('--kernel-dir', required=True, type=Path)
    parser.add_argument('--installer-repo', required=True, type=Path)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--kernel-commit', required=True)
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--run-url', default='')
    args = parser.parse_args()
    if not re.fullmatch(r'[0-9a-f]{40}', args.kernel_commit):
        parser.error('kernel-commit must be a full Git SHA')
    if not re.fullmatch(r'[0-9]+(?:-[0-9]+)?', args.run_id):
        parser.error('run-id must contain digits and optionally an attempt number')
    boot = args.boot_dir.resolve()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    package = args.output_dir / f'SM8150-vayu-E404-{args.kernel_commit[:12]}-test-{args.run_id}.zip'
    archive = subprocess.check_output(['git', '-C', str(args.installer_repo), 'archive', INSTALLER_COMMIT])
    with tempfile.TemporaryDirectory(prefix='anykernel-vayu-') as tmp:
        stage = Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            for member in tar.getmembers():
                relative = Path(member.name)
                if not member.isfile() or relative.is_absolute() or '..' in relative.parts:
                    continue
                if member.name not in ('anykernel.sh', 'LICENSE') and not member.name.startswith(('META-INF/', 'tools/')):
                    continue
                target = stage / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(tar.extractfile(member).read())
                target.chmod(member.mode & 0o777)
        image = (boot / 'Image').read_bytes()
        if image[56:60] != b'ARM\x64':
            raise ValueError('Invalid ARM64 Image header')
        (stage / 'Image').write_bytes(image)
        dtb = b''
        for name in DTBS:
            data = (boot / 'dts/qcom' / name).read_bytes()
            magic, size = struct.unpack_from('>2I', data)
            if magic != 0xd00dfeed or size != len(data):
                raise ValueError(f'Invalid DTB: {name}')
            dtb += data
        (stage / 'dtb').write_bytes(dtb)
        overlay = boot / 'dts/qcom/vayu-sm8150-overlay.dtbo'
        subprocess.run(['python3', str(args.kernel_dir / 'scripts/dtc/libfdt/mkdtboimg.py'),
                        'create', str(stage / 'dtbo.img'), '--page_size=4096', str(overlay)], check=True)
        data = (stage / 'dtbo.img').read_bytes()
        magic, total, _, entry_size, count, offset, page, _ = struct.unpack_from('>8I', data)
        if (magic, total, count, page) != (0xd7b7ab1e, len(data), 1, 4096) or entry_size < 32:
            raise ValueError('Expected one vayu DTBO entry with 4096-byte pages')
        size, start = struct.unpack_from('>2I', data, offset)
        if data[start:start + size] != overlay.read_bytes():
            raise ValueError('Packaged overlay differs from vayu build output')
        script = stage / 'anykernel.sh'
        text = script.read_text()
        for required in ('do.devicecheck=1', 'device.name1=vayu', 'device.name2=bhima', 'do.modules=0'):
            if required not in text:
                raise ValueError(f'Installer setting missing: {required}')
        text = re.sub(r'^kernel\.string=.*$',
                      f'kernel.string=E404 scheduler test {args.kernel_commit[:12]} for POCO X3 Pro (vayu/bhima)',
                      text, flags=re.MULTILINE)
        script.write_text(text)
        (stage / 'BUILD-INFO.txt').write_text(
            f'Kernel commit: {args.kernel_commit}\nAnyKernel3 commit: {INSTALLER_COMMIT}\n'
            f'Actions: {args.run_url}\nDevice: vayu/bhima\n'
            'Payload: Image, four base DTBs, vayu-only DTBO\n'
            'Compile test passed; boot and gaming tests pending.\n'
            'Modules not included (do.modules=0).\n')
        for name in ('anykernel.sh', 'tools/ak3-core.sh', 'META-INF/com/google/android/update-binary'):
            subprocess.run(['bash', '-n', str(stage / name)], check=True)
        checksums = {str(p.relative_to(stage)): hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in sorted(stage.rglob('*')) if p.is_file()}
        (stage / 'SHA256SUMS').write_text(''.join(f'{sha}  {name}\n' for name, sha in checksums.items()))
        with zipfile.ZipFile(package, 'x', zipfile.ZIP_DEFLATED, compresslevel=6) as zipped:
            for path in sorted(stage.rglob('*')):
                if path.is_file():
                    zipped.write(path, str(path.relative_to(stage)))
        with zipfile.ZipFile(package) as zipped:
            if zipped.testzip() is not None:
                raise ValueError('ZIP CRC verification failed')
            for name, sha in checksums.items():
                if hashlib.sha256(zipped.read(name)).hexdigest() != sha:
                    raise ValueError(f'ZIP payload mismatch: {name}')
            for name in ('tools/magiskboot', 'tools/busybox', 'META-INF/com/google/android/update-binary'):
                if not stat.S_IMODE(zipped.getinfo(name).external_attr >> 16) & 0o111:
                    raise ValueError(f'Executable permission missing: {name}')
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    package.with_suffix('.zip.sha256').write_text(f'{digest}  {package.name}\n')
    print(json.dumps({'package': str(package), 'bytes': package.stat().st_size, 'sha256': digest}))


if __name__ == '__main__':
    main()
