#!/usr/bin/env python3
"""Audit actual built Douglas packages; source declarations alone cannot pass."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import struct, tempfile, zipfile, shutil

REQUIRED = ('webview', 'Browser2', 'LatinIME', 'Settings', 'DocumentsUI',
            'DownloadProvider', 'DownloadProviderUi', 'PackageInstaller',
            'CertInstaller', 'Launcher3QuickStep', 'Provision', 'com.android.adbd',
            'ValethonReadiness', 'android.hardware.security.keymint-service.nonsecure',
            'com.android.hardware.gatekeeper.rust.nonsecure')
LIMIT = 1692925952


def arm64_elf(path):
    with path.open('rb') as stream:data=stream.read(64)
    if len(data)<64 or data[:6]!=b'\x7fELF\x02\x01' or struct.unpack_from('<H',data,18)[0]!=183:raise ValueError('Native AArch64 ELF required: '+path.name)
    return {'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'class':'ELF64','machine':'AArch64'}

def graphics_contexts(product):
    context_file=product/'system/vendor/etc/selinux/vendor_file_contexts'
    if not context_file.is_file():raise ValueError('Built vendor file contexts required')
    rules=[line.split() for line in context_file.read_text().splitlines() if line.strip() and not line.lstrip().startswith('#')]
    names=['libEGL_valethon.so','libGLESv1_CM_valethon.so','libGLESv2_valethon.so','libgallium_dri.so']
    for name in names:
        path='/system/vendor/lib64/'+('' if name=='libgallium_dri.so' else 'egl/')+name
        if not any(len(rule)>=2 and rule[-1]=='u:object_r:same_process_hal_file:s0' and re.fullmatch(rule[0],path) for rule in rules):raise ValueError('Missing ARM64 graphics execution label: '+name)
    return True

def arm64_outputs(product):
    paths=['system/bin/app_process64','system/bin/servicemanager','system/bin/surfaceflinger','system/vendor/bin/hw/android.hardware.security.keymint-service.nonsecure']
    paths+=['system/vendor/lib64/'+('' if name=='libgallium_dri.so' else 'egl/')+name for name in ['libEGL_valethon.so','libGLESv1_CM_valethon.so','libGLESv2_valethon.so','libgallium_dri.so']]
    evidence={}
    for name in paths:
        path=product/name
        if path.is_symlink() or not path.is_file():raise ValueError('Required built arm64 file missing: '+name)
        evidence[name]=arm64_elf(path)
    for apex_name,files in [('com.android.tethering',['bin/netbpfload']),('com.android.runtime',['bin/linker64','lib64/bionic/libc.so'])]:
        apex=product/('system/apex/'+apex_name+'.apex')
        with tempfile.TemporaryDirectory(prefix='firetabs-arm64-apex-') as folder:
            payload=Path(folder)/'payload.img'
            with zipfile.ZipFile(apex) as bundle:
                info=bundle.getinfo('apex_payload.img')
                if info.file_size>512*2**20:raise ValueError('Bounded APEX payload required')
                with bundle.open(info) as source,payload.open('wb') as dest:shutil.copyfileobj(source,dest,1024*1024)
            for index,name in enumerate(files):
                extracted=Path(folder)/('elf-'+str(index))
                subprocess.run(['debugfs','-R','dump /'+name+' '+str(extracted),str(payload)],check=True,capture_output=True,timeout=60)
                evidence[apex_name+'.apex/'+name]=arm64_elf(extracted)

    return evidence

def audit(aosp_root, product_out, module_info, aapt2, architecture=None):
    root = aosp_root.resolve()
    product = product_out.resolve()
    if not product.is_relative_to(root):
        raise ValueError('Product output must be inside the Android checkout')
    board=root/'device/valethon/douglas/BoardConfig.mk'
    if board.is_file():
        declared=re.search(r'^TARGET_ARCH\s*:=\s*(arm64|arm)\s*$',board.read_text(),re.M)
        if not declared or (architecture is not None and architecture!=declared.group(1)):raise ValueError('Built/source architecture mismatch')
        architecture=declared.group(1)
    if architecture not in [None,'arm','arm64']:raise ValueError('Explicit ARM architecture required')
    modules = json.loads(module_info.read_text())
    packages = {}
    for name in REQUIRED:
        installed = modules.get(name, {}).get('installed', [])
        if not installed:
            raise ValueError('Required module has no installed output: ' + name)
        files = []
        for entry in installed:
            installed_path = Path(os.path.abspath(root / entry))
            if not installed_path.is_relative_to(product):
                raise ValueError('Missing or out-of-product installed output: ' + name)
            path = installed_path
            link = None
            if path.is_symlink():
                link = os.readlink(path)
                target = Path(link)
                # Android image-root symlinks are not paths on the build host.
                if target.is_absolute():
                    if not target.is_relative_to('/system'):
                        raise ValueError('Out-of-product installed symlink: ' + name)
                    path = product / target.relative_to('/')
            path = path.resolve()
            if not path.is_relative_to(product) or not path.is_file():
                raise ValueError('Missing or out-of-product installed output: ' + name)
            row = {'path': str(installed_path.relative_to(product)),
                   'bytes': path.stat().st_size,
                   'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
            if link is not None:
                row.update(symlink_target=link, resolved_path=str(path.relative_to(product)))
            files.append(row)
        packages[name] = files
    provider_apks = [product / row['path'] for row in packages['webview']
                     if row['path'].endswith('.apk')]
    if len(provider_apks) != 1:
        raise ValueError('Expected exactly one installed WebView provider APK')
    badging = subprocess.run([str(aapt2), 'dump', 'badging', str(provider_apks[0])],
                             check=True, capture_output=True, text=True).stdout
    package = re.search(r"package: name='([^']+)'", badging)
    if not package or package.group(1) != 'com.android.webview':
        raise ValueError('Provider does not match framework com.android.webview selection')
    version = re.search(r"versionName='([^']+)'", badging)
    animation = product / 'system/media/bootanimation.zip'
    image = product / 'system.img'
    ramdisk = product / 'ramdisk.img'
    for artifact in (animation, image, ramdisk):
        if not artifact.is_file():
            raise ValueError('Missing built artifact: ' + artifact.name)
    if list((product / 'system/apex').glob('*.capex')):
        raise ValueError('Compressed APEX payload would consume volatile data RAM')
    # Sparse ext4 images must be measured by expanded blocks, not compressed length.
    with image.open('rb') as stream:
        header = stream.read(28)
    import struct
    if len(header) >= 28 and struct.unpack_from('<I', header)[0] == 0xed26ff3a:
        expanded_size = struct.unpack_from('<I', header, 12)[0] * struct.unpack_from('<I', header, 16)[0]
    else:
        expanded_size = image.stat().st_size
    if expanded_size > LIMIT:
        raise ValueError('System image exceeds existing partition')
    abi=arm64_outputs(product) if architecture=='arm64' else {}
    if architecture=='arm64':
        graphics_contexts(product)
        properties=(product/'system/vendor/build.prop').read_text()
        if not re.search(r'^ro.zygote=zygote64$',properties,re.M):raise ValueError('Built native64 zygote property required')
        from prepare_android_direct_boot import ramdisk as inspect_ramdisk
        _,init=inspect_ramdisk(ramdisk.read_bytes())
        if init['first_stage_init_architecture']!='arm64':raise ValueError('Built static arm64 first-stage init required')
    return {'native_architecture':architecture,'native_abi_outputs':abi,'vendor_graphics_contexts_verified':architecture=='arm64','scope': 'Actual built-output package/size audit, not tablet runtime',
            'packages': packages, 'webview_package': package.group(1),
            'webview_version': version.group(1) if version else None,
            'expanded_system_bytes': expanded_size, 'system_limit_bytes': LIMIT,
            'configured_filesystem_reserve_bytes': 16777216,
            'storage_profile': 'volatile-data', 'tablet_runtime_verified': False,
            'remaining': ['provider signature/loading/API and GLES2 runtime',
                          'SELinux/HAL/VINTF closure', 'boot-container/RAM fit',
                          'persistent storage and security release qualification']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--aosp-root', type=Path, required=True)
    parser.add_argument('--product-out', type=Path, required=True)
    parser.add_argument('--module-info', type=Path, required=True)
    parser.add_argument('--aapt2', type=Path, required=True)
    parser.add_argument('--architecture',choices=['arm','arm64'])
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.aosp_root, args.product_out, args.module_info, args.aapt2,args.architecture)
    args.report.write_text(json.dumps(result, indent=2) + '\n')
    print('Built-output package/size audit passed; tablet runtime remains unqualified.')
