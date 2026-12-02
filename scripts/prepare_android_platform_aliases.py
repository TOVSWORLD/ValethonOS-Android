#!/usr/bin/env python3
"""Add exact mt8163 lookup aliases to saved Douglas images; offline files only."""
import argparse,gzip,hashlib,json,os,re,shutil,subprocess
from pathlib import Path
from prepare_android_direct_boot import ramdisk
BASE_RAMDISK='a7582a85a4201e912586dab0e4fe6351896e51ec7558c0e4b089ff15d67c5c01'
BASE_SYSTEM='036e7b77b97eba8c4083e338c1f7d4d4b879b4a269a963f2751c5e75529f7f18'
ALIASES=[('/system/vendor/etc/fstab.douglas','/system/vendor/etc/fstab.mt8163'),('/system/vendor/etc/init/hw/init.douglas.rc','/system/vendor/etc/init/hw/init.mt8163.rc')]
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def with_platform_alias(data):
 raw,report=ramdisk(data)
 if 'fstab.mt8163' in report['entries']:raise ValueError('Already aliased; fresh input required')
 at=0;source=None;maximum=0
 while True:
  start=at;header=bytearray(raw[at:at+110]);fields=[int(header[6+i*8:14+i*8],16) for i in range(13)];maximum=max(maximum,fields[0]);name=raw[at+110:at+110+fields[11]];begin=(at+110+fields[11]+3)&~3;payload=raw[begin:begin+fields[6]];at=(begin+fields[6]+3)&~3
  if name==b'fstab.douglas\0':source=(header,payload)
  if name==b'TRAILER!!!\0':break
 if source is None:raise ValueError('Exact original fstab required')
 header,payload=source;name=b'fstab.mt8163\0';header[6:14]=f'{maximum+1:08x}'.encode();header[94:102]=f'{len(name):08x}'.encode()
 added=header+name;added+=bytes(-len(added)%4);added+=payload;added+=bytes(-len(added)%4)
 changed=raw[:start]+added+raw[start:];changed+=bytes(-len(changed)%512);packed=gzip.compress(changed,mtime=0);_,after=ramdisk(packed)
 if set(after['entries'])!=set(report['entries'])|{'fstab.mt8163'} or any(after['entries'][k]!=v for k,v in report['entries'].items()):raise ValueError('Ramdisk changed beyond one exact alias')
 return packed,{'only_added_entry':'fstab.mt8163','original_entries_unchanged':True,'init_unchanged':after['entries']['init']==report['entries']['init'],'base_sha256':hashlib.sha256(data).hexdigest(),'result_sha256':hashlib.sha256(packed).hexdigest()}
def prepare(system,android_ramdisk,output,debugfs=Path('/usr/sbin/debugfs'),e2fsck=Path('/usr/sbin/e2fsck')):
 if output.exists() or system.is_symlink() or android_ramdisk.is_symlink():raise ValueError('Fresh offline output and regular inputs required')
 if sha(system)!=BASE_SYSTEM or sha(android_ramdisk)!=BASE_RAMDISK:raise ValueError('Exact saved native images required')
 output.mkdir(mode=0o700);target=output/'system-raw.img';shutil.copyfile(system,target);rd,rd_report=with_platform_alias(android_ramdisk.read_bytes());(output/'ramdisk.img').write_bytes(rd)
 def query(command,write=False):
  p=subprocess.run([str(debugfs),*(['-w'] if write else []),'-R',command,str(target)],capture_output=True,text=True,timeout=60);(output/('debugfs-'+str(len(log))+'.log')).write_text(p.stdout+p.stderr);log.append(command)
  if p.returncode:raise ValueError('Offline debugfs operation failed')
  return p.stdout,p.stderr
 log=[];aliases=[]
 for source,destination in ALIASES:
  before,err=query('stat '+source);m=re.search(r'Inode: (\d+)',before);links=re.search(r'Links: (\d+)',before)
  if not m or not links or 'Type: regular' not in before:raise ValueError('Regular existing board configuration required')
  missing,err=query('stat '+destination)
  if 'Inode:' in missing:raise ValueError('Alias already exists')
  query('ln '+source+' '+destination,True);query('set_inode_field '+source+' links_count '+str(int(links.group(1))+1),True)
  after,_=query('stat '+destination)
  if not re.search(r'Inode: '+m.group(1)+r'\b',after) or 'security.selinux' not in before or before.split('Extended attributes:',1)[1]!=after.split('Extended attributes:',1)[1]:raise ValueError('Alias inode/content/SELinux metadata changed')
  aliases.append({'source':source,'alias':destination,'same_inode_verified':True,'selinux_label_preserved':True})
 check=subprocess.run([str(e2fsck),'-fn',str(target)],capture_output=True,text=True,timeout=120);(output/'e2fsck-private.log').write_text(check.stdout+check.stderr)
 if check.returncode!=0:raise ValueError('Aliased offline filesystem must pass read-only check')
 if target.stat().st_size!=1692925952:raise ValueError('System geometry changed')
 result={'scope':'Exact offline platform-name aliases, no new native build','base_system_sha256':BASE_SYSTEM,'base_ramdisk_sha256':BASE_RAMDISK,'system_raw_sha256':sha(target),'ramdisk_sha256':sha(output/'ramdisk.img'),'ramdisk':rd_report,'system_aliases':aliases,'alias_only_delta_verified':True,'selinux_labels_preserved':True,'filesystem_check_passed':True,'kernel_changed':False,'physical_execution_admitted':False};(output/'alias-result.json').write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['system','android-ramdisk','output']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();print(json.dumps(prepare(a.system,a.android_ramdisk,a.output)))
