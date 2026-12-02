#!/usr/bin/env python3
"""Package built Android init through the observed graphics LK/RAM path; offline only."""
import argparse,hashlib,json,lzma,os,re,stat,struct,subprocess,zlib
from pathlib import Path
from pack_graphics_boot import assemble,INITRD_ADDRESS
from pack_lab_log_boot import METADATA
from compare_pmic_dtb import snapshot
from prepare_native_jump_bundle import raw
from audit_trial_loader_contract import audit

ROOT=Path(__file__).resolve().parents[1]
IMAGE_SHA='c83baf995268af14e0a4ba3faac683ee2ee4d6d1c4717a675d7eaccea20337b6'
GROUPED_IMAGE_SHA='bca524af3c540c3f1d9dbadba7c4608b657e9b6f606e3c73d3074da316e50972'
GROUPED_BASE_RAMDISK='a7582a85a4201e912586dab0e4fe6351896e51ec7558c0e4b089ff15d67c5c01'
GROUPED_BASE_SYSTEM='036e7b77b97eba8c4083e338c1f7d4d4b879b4a269a963f2751c5e75529f7f18'
GROUPED_SOURCE_COMMIT='b57c6607a4e5123e1c67988307de71a045a7d821'
MAX_CPIO=8*1024*1024
def sha(data):return hashlib.sha256(data).hexdigest()

def ramdisk(data):
    decoder=zlib.decompressobj(31);archive=decoder.decompress(data,MAX_CPIO+1)
    if len(archive)>MAX_CPIO or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:raise ValueError('One bounded complete Android gzip archive required')
    at=0;entries={};duplicates=[]
    while at+110<=len(archive):
        header=archive[at:at+110]
        if header[:6]!=b'070701':raise ValueError('Android newc header required')
        fields=[int(header[6+i*8:14+i*8],16) for i in range(13)]
        size,namesize=fields[6],fields[11]
        if not 1<=namesize<=256 or at+110+namesize>len(archive):raise ValueError('Invalid cpio name')
        namebytes=archive[at+110:at+110+namesize]
        if namebytes[-1:]!=b'\0' or b'\0' in namebytes[:-1]:raise ValueError('Invalid cpio name terminator')
        name=namebytes[:-1].decode('ascii')
        begin=(at+110+namesize+3)&~3;end=begin+size
        if end>len(archive):raise ValueError('Truncated Android cpio payload')
        at=(end+3)&~3
        if name=='TRAILER!!!':
            if size or any(archive[at:]):raise ValueError('Unexpected cpio trailer data')
            break
        if name.startswith('/') or '..' in name.split('/') or not name:raise ValueError('Unsafe Android cpio path')
        row={'mode':fields[1],'uid':fields[2],'gid':fields[3],'bytes':size,'sha256':sha(archive[begin:end])}
        if name in entries:
            if not stat.S_ISDIR(fields[1]) or entries[name]!=row:raise ValueError('Conflicting duplicate cpio entry')
            duplicates.append(name)
        entries[name]=row
        if name=='init':init=archive[begin:end]
        if name=='fstab.douglas':fstab=archive[begin:end]
    else:raise ValueError('Android cpio trailer missing')
    if 'init' not in entries or not stat.S_ISREG(entries['init']['mode']) or not entries['init']['mode']&0o111:raise ValueError('Executable first-stage init required')
    if len(init)<52 or init[:4]!=b'\x7fELF' or init[5]!=1:raise ValueError('Little-endian Android ARM init required')
    if init[4]==1 and struct.unpack_from('<H',init,18)[0]==40:
        architecture='arm';phoff=struct.unpack_from('<I',init,28)[0];entsize,count=struct.unpack_from('<HH',init,42);expected_entsize=32
    elif init[4]==2 and len(init)>=64 and struct.unpack_from('<H',init,18)[0]==183:
        architecture='arm64';phoff=struct.unpack_from('<Q',init,32)[0];entsize,count=struct.unpack_from('<HH',init,54);expected_entsize=56
    else:raise ValueError('ARM32 or AArch64 first-stage init required')
    if entsize!=expected_entsize or not 1<=count<=128 or phoff+count*entsize>len(init):raise ValueError('Invalid init ELF program headers')
    if any(struct.unpack_from('<I',init,phoff+i*entsize)[0]==3 for i in range(count)):raise ValueError('First-stage init must not require a dynamic interpreter')
    if 'fstab.mt8163' in entries and (entries['fstab.mt8163']['sha256']!=entries.get('fstab.douglas',{}).get('sha256') or not stat.S_ISREG(entries['fstab.mt8163']['mode'])):raise ValueError('Platform fstab alias must match exact system-only fstab')
    expected=(ROOT/'projects/firetabs-android/android-integration/device/init/fstab.douglas').read_bytes()
    if sha(data) in [GROUPED_BASE_RAMDISK,'71aa869ffb0805bbd4f986b650f3f8c51e1ff4f4d3776e92f10f622224e36873']:
        expected=expected.replace(b'/dev/block/platform/soc/11230000.mmc/by-name/system',b'/dev/block/mmcblk0p14')
    if 'fstab.douglas' not in entries or fstab!=expected:raise ValueError('Exact system-only first-stage fstab required')
    return archive,{'compressed_sha256':sha(data),'unpacked_bytes':len(archive),'unpacked_sha256':sha(archive),'entries':entries,'identical_directory_duplicates':duplicates,'first_stage_init_architecture':architecture,'first_stage_init_static':True,'first_stage_init_arm32_static':architecture=='arm','first_stage_init_arm64_static':architecture=='arm64','exact_system_only_fstab':True}

def input_contract(image_digest,ramdisk_digest,qualification=None):
    if qualification is None:
        expected=json.loads((ROOT/'evidence/android-integration-source/first-image-build-result.json').read_text())
        if image_digest!=IMAGE_SHA:raise ValueError('Completed Android-support Image required')
        if ramdisk_digest!=expected['artifacts']['ramdisk.img']['sha256']:raise ValueError('Exact compiled/audited Android ramdisk required')
        return {'kernel_sha256':IMAGE_SHA,'qualification':'Original first-image build identity'}
    if qualification.get('source_commit')!=GROUPED_SOURCE_COMMIT or image_digest!=GROUPED_IMAGE_SHA:raise ValueError('Exact grouped source/kernel identity required')
    flags=['native_build_passed','installed_output_audit_passed','artifact_download_verified','permanent_results_verified']
    if any(qualification.get(k) is not True for k in flags):raise ValueError('Saved native output and permanent readback evidence required')
    if qualification.get('system_partition_bytes')!=1692925952 or qualification.get('ramdisk_sha256')!=ramdisk_digest:raise ValueError('Exact grouped image geometry/ramdisk required')
    system=qualification.get('system_raw_sha256')
    if not isinstance(system,str) or not re.fullmatch('[a-f0-9]{64}',system):raise ValueError('Expanded system digest required')
    aliases=qualification.get('hardware_aliases')
    lookup=qualification.get('partition_fstab')
    alias_ramdisk_digest=ramdisk_digest
    if lookup is not None:
        if system!='b53b0fc4c0b3d7c843d4c825ce5e520a87975e7f3cb552e7baaadbb830c446ab':raise ValueError('Unchanged saved alias system required')
        if lookup.get('base_ramdisk_sha256')!='71aa869ffb0805bbd4f986b650f3f8c51e1ff4f4d3776e92f10f622224e36873' or lookup.get('ramdisk_sha256')!=ramdisk_digest or lookup.get('system_raw_sha256')!=system:raise ValueError('Exact saved partition-lookup provenance required')
        if lookup.get('target_block_device')!='/dev/block/platform/soc/11230000.mmc/by-name/system' or lookup.get('partition_name')!='system' or lookup.get('partition_number')!=14 or set(lookup.get('changed_entries',[]))!={'fstab.douglas','fstab.mt8163'}:raise ValueError('Exact named system-only lookup required')
        if any(lookup.get(k) is not True for k in ['fstab_only_delta_verified','init_unchanged','system_image_unchanged','kernel_image_unchanged']):raise ValueError('Boot-only unchanged-system proof required')
        if aliases is None:raise ValueError('Prior platform alias provenance required')
        alias_ramdisk_digest=lookup['base_ramdisk_sha256']
    hardware='douglas'
    if aliases is not None:
        expected_aliases={('/system/vendor/etc/fstab.douglas','/system/vendor/etc/fstab.mt8163'),('/system/vendor/etc/init/hw/init.douglas.rc','/system/vendor/etc/init/hw/init.mt8163.rc')}
        if aliases.get('base_ramdisk_sha256')!=GROUPED_BASE_RAMDISK or aliases.get('base_system_sha256')!=GROUPED_BASE_SYSTEM or aliases.get('ramdisk_sha256')!=alias_ramdisk_digest or aliases.get('system_raw_sha256')!=system:raise ValueError('Exact offline alias provenance required')
        if any(aliases.get(k) is not True for k in ['alias_only_delta_verified','selinux_labels_preserved','filesystem_check_passed']) or aliases.get('kernel_changed') is not False:raise ValueError('Alias-only unchanged-kernel/SELinux proof required')
        rows=aliases.get('system_aliases',[])
        if len(rows)!=2 or {(r.get('source'),r.get('alias')) for r in rows}!=expected_aliases or any(r.get('same_inode_verified') is not True or r.get('selinux_label_preserved') is not True for r in rows):raise ValueError('Exact vendor lookup aliases required')
        rd=aliases.get('ramdisk',{})
        if rd.get('only_added_entry')!='fstab.mt8163' or rd.get('original_entries_unchanged') is not True or rd.get('init_unchanged') is not True or rd.get('result_sha256')!=alias_ramdisk_digest:raise ValueError('Exact first-stage alias with unchanged init required')
        hardware='mt8163'
    elif ramdisk_digest!=GROUPED_BASE_RAMDISK:
        raise ValueError('Unknown grouped ramdisk delta')
    for mode in ['on','off']:
        vm=qualification.get('vm',{}).get(mode,{})
        if vm.get('passed') is not True or vm.get('virtualization')!=mode or vm.get('kernel_sha256')!=image_digest or vm.get('android_ramdisk_sha256')!=ramdisk_digest or vm.get('system_sha256')!=system:raise ValueError('Matching actual Android bootstrap VM evidence required')
        if any(vm.get(k) is not False for k in ['kernel_panic','critical_service_abort','init_fatal_reboot','bootstrap_failure_reboot']):raise ValueError('Unresolved Android bootstrap failure')
        if aliases is not None and vm.get('hardware_boot_property')!='mt8163':raise ValueError('Actual bootloader hardware property must be VM-qualified')
        if lookup is not None and (vm.get('named_partition_model') is not True or vm.get('partition_number')!=14 or vm.get('partition_name')!='system'):raise ValueError('Named GPT partition14 VM evidence required')
        if vm.get('system_read_only') is not True or vm.get('network_attached') is not False or vm.get('selinux_enforcing_requested') is not True:raise ValueError('Read-only enforcing VM contract required')
    return {'kernel_sha256':GROUPED_IMAGE_SHA,'hardware_boot_property':hardware,'qualification':'Grouped saved build and actual Android bootstrap VM','evidence_sha256':sha(json.dumps(qualification,sort_keys=True).encode())}

def prepare(kernel,template,android_ramdisk,installed_lk,package_lk,output,fdtget,fdtput,qualification=None):
    if output.exists():raise ValueError('Fresh output directory required')
    runtime=json.loads((ROOT/'evidence/graphics-source/graphics-interaction-runtime-result.json').read_text())
    previous=json.loads((template/'report.json').read_text());source=template/'dt/graphics-preview-private.dtb'
    if sha((template/'boot-full.img').read_bytes())!=runtime['candidate_sha256'] or runtime.get('interaction_qualified') is not True or runtime.get('return_to_twrp_verified') is not True:raise ValueError('Observed graphics/return template required')
    if sha(source.read_bytes())!=previous['dt_sha256']:raise ValueError('Observed DT hash mismatch')
    image=(kernel/'Image').read_bytes();compressed=(kernel/'Image.gz').read_bytes()
    rd_bytes=android_ramdisk.read_bytes()
    identity=input_contract(sha(image),sha(rd_bytes),json.loads(qualification.read_text()) if qualification else None)
    archive,rd_report=ramdisk(rd_bytes)
    rd=lzma.compress(archive,format=lzma.FORMAT_XZ,check=lzma.CHECK_CRC32,filters=[{'id':lzma.FILTER_LZMA2,'dict_size':8*1024*1024,'preset':6}])
    if lzma.decompress(rd)!=archive:raise ValueError('Lossless Android ramdisk re-encoding failed')
    nonce=os.urandom(32);output.mkdir(mode=0o700);dt=output/'android-private.dtb';dt.write_bytes(source.read_bytes())
    before=snapshot(fdtget,source);old=raw(before['/chosen']['valethon,direct-trial']).rstrip(b'\0').decode()
    args=raw(before['/chosen']['bootargs']).rstrip(b'\0').decode().split()
    if sum(x=='valethon.direct_trial='+old for x in args)!=1:raise ValueError('Exact prior trial identity required')
    args=[x for x in args if not x.startswith(('valethon.direct_trial=','loglevel='))]
    if any(x.startswith(('androidboot.hardware=','androidboot.selinux=','androidboot.valethon_trial=')) for x in args):raise ValueError('Unexpected prior Android boot arguments')
    args+=['loglevel=3','androidboot.hardware='+identity.get('hardware_boot_property','douglas'),'androidboot.selinux=enforcing','androidboot.valethon_trial='+nonce.hex()]
    cmdline=' '.join(args)
    if len(cmdline.encode())>=512:raise ValueError('Original header command-line field exceeded')
    for key,value in [('linux,initrd-start',INITRD_ADDRESS),('linux,initrd-end',INITRD_ADDRESS+len(rd))]:
        subprocess.run([str(fdtput),'-t','x',str(dt),'/chosen',key,'0',format(value,'x')],check=True,capture_output=True)
    for key,value in [('bootargs',cmdline),('valethon,direct-trial',nonce.hex())]:
        subprocess.run([str(fdtput),'-t','s',str(dt),'/chosen',key,value],check=True,capture_output=True)
    data=bytearray(dt.read_bytes());data.extend(bytes((-len(data))%4));struct.pack_into('>I',data,4,len(data));dt.write_bytes(data)
    after=snapshot(fdtget,dt)
    if {k:v for k,v in before.items() if k!='/chosen'}!={k:v for k,v in after.items() if k!='/chosen'}:raise ValueError('Hardware/resource/firmware DT changed')
    if set(before['/chosen'])!=set(after['/chosen']):raise ValueError('Unexpected chosen property set')
    candidate,report=assemble(image,compressed,bytes(data),rd,json.loads(METADATA.read_text()))
    candidate=bytearray(candidate);candidate[64:576]=cmdline.encode()+bytes(512-len(cmdline.encode()));candidate=bytes(candidate)
    loader=audit(installed_lk.read_bytes(),package_lk.read_bytes(),candidate,expected_candidate_sha=sha(candidate))
    loader['next_decision']='Static loader/container checks only; use the grouped Android T1 session for physical acceptance. No new instrumentation gate.'
    if loader['candidate']['decoded_sha256']!=identity['kernel_sha256'] or loader['candidate']['dt_sha256']!=sha(data):raise ValueError('Independent original-loader roundtrip failed')
    report.update(scope='Offline integrated Android direct boot package; not physical authorization',input_identity=identity,partition_sha256=sha(candidate),source_sha256=sha(Path(__file__).read_bytes()),original_pack_source_sha256=sha((ROOT/'scripts/pack_graphics_boot.py').read_bytes()),observed_graphics_template_sha256=runtime['candidate_sha256'],hardware_dt_nodes_unchanged=True,android_ramdisk=rd_report,ramdisk_bytes=len(rd),ramdisk_sha256=sha(rd),dt_sha256=sha(data),nonce_sha256=sha(nonce),loader_static_audit=loader,androidboot_hardware=identity.get('hardware_boot_property','douglas'),androidboot_selinux='enforcing',system_partition_bytes=1692925952,system_backup_required=True,physical_execution_admitted=False,recovery_writes_allowed=False,userdata_writes_allowed=False)
    for name,blob in [('boot-full.img',candidate),('initramfs.cpio.xz',rd),('trial-nonce-private.bin',nonce),('report.json',(json.dumps(report,indent=2)+'\n').encode())]:
        p=output/name;p.write_bytes(blob);p.chmod(0o600)
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['kernel','template','android-ramdisk','installed-lk','package-lk','output','fdtget','fdtput']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--qualification',type=Path)
    a=p.parse_args();r=prepare(**vars(a));print(json.dumps({'offline_package_sha256':r['partition_sha256'],'payload_bytes':r['payload_bytes'],'ramdisk_unpacked_bytes':r['android_ramdisk']['unpacked_bytes'],'hardware_dt_nodes_unchanged':True,'physical_execution_admitted':False}))
