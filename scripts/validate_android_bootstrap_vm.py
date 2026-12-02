#!/usr/bin/env python3
"""Boot the actual Android first/second stage and system read-only in a networkless VM."""
import argparse,gzip,hashlib,json,os,re,selectors,stat,struct,subprocess,time,zlib
from pathlib import Path
from prepare_android_direct_boot import ramdisk

def sha_file(path):
 with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

PHYSICAL_SYSTEM='/dev/block/platform/soc/11230000.mmc/by-name/system'
VM_SYSTEM='/dev/block/platform/a000000.virtio_mmio/by-name/system'
def verify_partition_disk(path,system_sha):
 if path.is_symlink() or not stat.S_ISREG(path.stat().st_mode):raise ValueError('Regular GPT model file required')
 with path.open('rb') as f:
  f.seek(512);header=f.read(512)
  if header[:8]!=b'EFI PART':raise ValueError('GPT header required')
  size=struct.unpack_from('<I',header,12)[0]
  if not 92<=size<=512:raise ValueError('Invalid GPT header size')
  copy=bytearray(header[:size]);crc=struct.unpack_from('<I',copy,16)[0];copy[16:20]=bytes(4)
  if zlib.crc32(copy)!=crc:raise ValueError('GPT header checksum mismatch')
  lba,count,width,crc=struct.unpack_from('<QIII',header,72)
  if not 14<=count<=128 or width!=128:raise ValueError('Bounded GPT entry geometry required')
  f.seek(lba*512);table=f.read(count*width)
  if len(table)!=count*width or zlib.crc32(table)!=crc:raise ValueError('GPT entry checksum mismatch')
  entry=table[13*width:14*width];start,end=struct.unpack_from('<QQ',entry,32)
  if entry[:16]==bytes(16) or entry[56:128].decode('utf-16le').rstrip('\0')!='system' or end<start or (end-start+1)*512!=1692925952 or (end+1)*512>path.stat().st_size:raise ValueError('Exact GPT system partition14 required')
  f.seek(start*512);remaining=1692925952;h=hashlib.sha256()
  while remaining:
   data=f.read(min(1024*1024,remaining))
   if not data:raise ValueError('Truncated system payload')
   h.update(data);remaining-=len(data)
  if h.hexdigest()!=system_sha:raise ValueError('GPT payload differs from saved system')
 return {'named_partition_model':True,'partition_number':14,'partition_name':'system','partition_disk_sha256':sha_file(path)}

def vm_ramdisk(data,device='/dev/block/vda'):
 if device not in ['/dev/block/vda',VM_SYSTEM]:raise ValueError('Explicit VM disk mapping required')
 raw,report=ramdisk(data)
 if PHYSICAL_SYSTEM.encode() in raw and device!=VM_SYSTEM:raise ValueError('Named tablet lookup requires named GPT model')
 at=0;out=bytearray();changes=0
 while True:
  header=bytearray(raw[at:at+110]);fields=[int(header[6+i*8:14+i*8],16) for i in range(13)]
  name=raw[at+110:at+110+fields[11]];begin=(at+110+fields[11]+3)&~3;payload=raw[begin:begin+fields[6]];at=(begin+fields[6]+3)&~3
  if name in [b'fstab.douglas\0',b'fstab.mt8163\0']:
   old=PHYSICAL_SYSTEM.encode() if PHYSICAL_SYSTEM.encode() in payload else b'/dev/block/mmcblk0p14'
   if payload.count(old)!=1:raise ValueError('Exact tablet system-only fstab required')
   payload=payload.replace(old,device.encode());header[54:62]=f'{len(payload):08x}'.encode();changes+=1
  out+=header+name;out+=bytes(-len(out)%4);out+=payload;out+=bytes(-len(out)%4)
  if name==b'TRAILER!!!\0':break
 expected_changes=1+int('fstab.mt8163' in report['entries'])
 if changes!=expected_changes:raise ValueError('Exactly the admitted fstab aliases require VM storage replacement')
 out+=bytes(-len(out)%512)
 return gzip.compress(out,mtime=0),{'changed_entry':'fstab.douglas','change':'tablet system lookup -> '+device,'original_android_init_sha256':report['entries']['init']['sha256'],'original_android_init_unchanged':True}

def assess_startup(data):
 def started(name):return bool(re.search(rb"\.\.\. started service '"+name+rb"' has pid",data))
 keymint_error=b"Could not start service 'vendor.keymint-default'" in data
 sharedsecret_error=any(b'name=android.hardware.security.sharedsecret.ISharedSecret/gatekeeper' in line and b'default_android_service' in line for line in data.splitlines())
 boot=b'processing action (boot)' in data;zygote=started(b'zygote')
 failed=any(x in data for x in [b'Kernel panic',b'critical process',b'InitFatalReboot',b'bootstrap-apexd-failed',b'bpfloader-failed',b'reboot: Restarting system'])
 return {'keymint_service_started':started(b'vendor.keymint-default'),'keymint_service_label_failure':keymint_error,'gatekeeper_sharedsecret_context_denial':sharedsecret_error,'keystore_module_hash_ready':any(b'keystore.module_hash.sent' in line and b'already set' in line for line in data.splitlines()),'art_boot_completed':bool(re.search(rb"Service 'art_boot'.*exited with status 0",data)),'boot_action_reached':boot,'zygote_service_started':zygote,'surfaceflinger_service_started':started(b'surfaceflinger'),'boot_animation_service_started':started(b'bootanim'),'framework_startup_reached':boot and zygote and not failed and not keymint_error and not sharedsecret_error}

def assess(data):
 first=b'init first stage started!' in data;second=b'init second stage started!' in data
 apex=bool(re.search(rb"Service 'apexd-bootstrap'.*exited with status 0",data))
 reboot=any(s in data for s in [b'bootstrap-apexd-failed',b'bpfloader-failed',b'reboot: Restarting system',b'Got shutdown_command'])
 failed=reboot or any(s in data for s in [b'Kernel panic',b'Failed to setup cpuset cgroup',b'critical process',b'InitFatalReboot'])
 return {**assess_startup(data),'first_stage_started':first,'second_stage_started':second,'system_mounted':b'target=/system,type=ext4)=0: Success' in data,'selinux_policy_load_reached':b'Loading SELinux policy' in data,'legacy_cpuset_setup_failed':b'Failed to setup cpuset cgroup' in data,'apex_bootstrap_exited_zero':apex,'bootstrap_failure_reboot':reboot,'kernel_panic':b'Kernel panic' in data,'critical_service_abort':b'critical process' in data,'init_fatal_reboot':b'InitFatalReboot' in data,'post_fs_data_reached':b'processing action (post-fs-data)' in data,'passed':first and second and apex and not failed}

def run(kernel,kernel_sha,android_ramdisk,ramdisk_sha,system,system_sha,output,virtualization='on',hardware='mt8163',partition_disk=None,duration_seconds=120):
 if duration_seconds not in [120,300,600]:raise ValueError('Explicit bounded VM observation required')
 if hardware not in ['douglas','mt8163']:raise ValueError('Explicit documented hardware property required')
 for path,digest in [(kernel,kernel_sha),(android_ramdisk,ramdisk_sha),(system,system_sha)]:
  if not re.fullmatch('[a-f0-9]{64}',digest) or sha_file(path)!=digest:raise ValueError('Exact built input digest required')
 if virtualization not in ['on','off']:raise ValueError('Explicit bounded VM mode required')
 if system.stat().st_size!=1692925952:raise ValueError('Exact expanded system geometry required')
 model=verify_partition_disk(partition_disk,system_sha) if partition_disk is not None else {'named_partition_model':False}
 output.mkdir(mode=0o700);rd,delta=vm_ramdisk(android_ramdisk.read_bytes(),VM_SYSTEM if partition_disk is not None else '/dev/block/vda');initrd=output/'VM-ONLY-ramdisk.cpio.gz';initrd.write_bytes(rd)
 args=['qemu-system-aarch64','-machine','virt,gic-version=2,virtualization='+virtualization,'-cpu','cortex-a53','-smp','1','-m','1536','-accel','tcg','-nodefaults','-display','none','-serial','stdio','-monitor','none','-nic','none','-no-reboot','-kernel',str(kernel),'-initrd',str(initrd),'-drive','file='+str(partition_disk if partition_disk is not None else system)+',format=raw,if=none,id=system,readonly=on','-device','virtio-blk-device,drive=system,bus=virtio-mmio-bus.0','-append','console=ttyAMA0,115200 rdinit=/init nr_cpus=1 maxcpus=0 androidboot.hardware='+hardware+' androidboot.selinux=enforcing androidboot.console=ttyAMA0 loglevel=8 ignore_loglevel printk.devkmsg=on panic=-1']
 p=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);data=bytearray();began=time.monotonic()
 try:
  with selectors.DefaultSelector() as s:
   s.register(p.stdout,selectors.EVENT_READ)
   while time.monotonic()-began<duration_seconds and len(data)<8*1024*1024:
    for key,_ in s.select(.1):data.extend(os.read(key.fd,65536))
    if b'Kernel panic' in data or p.poll() is not None:break
 finally:
  if p.poll() is None:p.terminate()
  try:p.wait(timeout=5)
  except subprocess.TimeoutExpired:p.kill();p.wait(timeout=5)
 (output/'boot-private.log').write_bytes(data)
 result={'scope':'Actual compiled Android init/system VM bootstrap; not tablet Linux/Android qualification',**assess(data),**model,'kernel_sha256':kernel_sha,'android_ramdisk_sha256':ramdisk_sha,'system_sha256':system_sha,'vm_ramdisk_sha256':hashlib.sha256(rd).hexdigest(),'vm_only_modification':delta,'system_read_only':True,'selinux_enforcing_requested':True,'network_attached':False,'virtualization':virtualization,'hardware_boot_property':hardware,'duration_limit_seconds':duration_seconds,'elapsed_seconds':round(time.monotonic()-began,3),'log_sha256':hashlib.sha256(data).hexdigest()}
 (output/'result.json').write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['kernel','android-ramdisk','system','output']:p.add_argument('--'+n,type=Path,required=True)
 for n in ['kernel-sha','ramdisk-sha','system-sha']:p.add_argument('--'+n,required=True)
 p.add_argument('--virtualization',choices=['on','off'],default='on');p.add_argument('--hardware',choices=['douglas','mt8163'],default='mt8163');p.add_argument('--partition-disk',type=Path);p.add_argument('--duration-seconds',type=int,choices=[120,300,600],default=120);a=p.parse_args();r=run(a.kernel,a.kernel_sha,a.android_ramdisk,a.ramdisk_sha,a.system,a.system_sha,a.output,a.virtualization,a.hardware,a.partition_disk,a.duration_seconds);print(json.dumps(r));raise SystemExit(0 if r['passed'] else 1)
