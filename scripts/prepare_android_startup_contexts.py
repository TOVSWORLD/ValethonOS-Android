#!/usr/bin/env python3
"""Repair engineering service contexts in an exact saved ext4 copy; no device writes."""
import argparse,hashlib,json,re,shutil,stat,subprocess
from pathlib import Path
BASE_SYSTEM='b53b0fc4c0b3d7c843d4c825ce5e520a87975e7f3cb552e7baaadbb830c446ab'
KEYMINT='/system/vendor/bin/hw/android.hardware.security.keymint-service.nonsecure'
KEYMINT_LABEL=b'u:object_r:hal_keymint_default_exec:s0\0'
FILE_CONTEXT_LINE=rb'/(vendor|system/vendor)/bin/hw/android\.hardware\.security\.keymint-service\.nonsecure u:object_r:hal_keymint_default_exec:s0'+b'\n'
SERVICE_CONTEXT_LINE=b'android.hardware.security.sharedsecret.ISharedSecret/gatekeeper u:object_r:hal_sharedsecret_service:s0\n'
CONTEXTS=[('/system/vendor/etc/selinux/vendor_file_contexts',FILE_CONTEXT_LINE),('/system/vendor/etc/selinux/vendor_service_contexts',SERVICE_CONTEXT_LINE)]
POLICIES=['/system/vendor/etc/selinux/precompiled_sepolicy','/system/vendor/etc/selinux/vendor_sepolicy.cil','/system/etc/selinux/plat_sepolicy.cil']
def sha(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def prepare(system,output,debugfs=Path('/usr/sbin/debugfs'),e2fsck=Path('/usr/sbin/e2fsck')):
 if output.exists() or system.is_symlink() or not stat.S_ISREG(system.stat().st_mode):raise ValueError('Fresh output and regular offline image required')
 if system.stat().st_size!=1692925952 or sha(system)!=BASE_SYSTEM:raise ValueError('Exact saved alias-corrected system required')
 output.mkdir(mode=0o700);target=output/'system-raw.img';shutil.copyfile(system,target);operations=[]
 def query(command,write=False,image=target):
  r=subprocess.run([str(debugfs),*(['-w'] if write else []),'-R',command,str(image)],capture_output=True,timeout=60)
  operations.append({'command':command,'write':write,'output_sha256':hashlib.sha256(r.stdout).hexdigest(),'stderr':r.stderr.decode(errors='replace')})
  (output/'operations.json').write_text(json.dumps(operations,indent=2)+'\n')
  if r.returncode or any(s in r.stderr for s in [b'File not found',b'Usage:',b'Command not found']):raise ValueError('Offline filesystem operation failed')
  return r.stdout
 def read_label(path,name):
  p=output/name;query('ea_get -f '+str(p)+' '+path+' security.selinux');return p.read_bytes()
 policies={p:hashlib.sha256(query('cat '+p)).hexdigest() for p in POLICIES}
 executable=hashlib.sha256(query('cat '+KEYMINT)).hexdigest()
 if read_label(KEYMINT,'keymint-label-before')!=b'u:object_r:vendor_file:s0\0':raise ValueError('Exact prior KeyMint label required')
 label=output/'keymint-label';label.write_bytes(KEYMINT_LABEL);query('ea_set -f '+str(label)+' '+KEYMINT+' security.selinux',True)
 if read_label(KEYMINT,'keymint-label-after')!=KEYMINT_LABEL or hashlib.sha256(query('cat '+KEYMINT)).hexdigest()!=executable:raise ValueError('KeyMint label-only repair failed')
 changes=[]
 for i,(path,line) in enumerate(CONTEXTS):
  before=query('cat '+path);metadata=query('stat '+path).decode();context=output/('context-'+str(i));prior=read_label(path,context.name)
  if line in before or 'Type: regular' not in metadata or 'Mode:  0644' not in metadata or not prior.endswith(b'\0'):raise ValueError('Exact unmodified context file required')
  payload=before+line;source=output/('replacement-'+str(i));source.write_bytes(payload);query('rm '+path,True);query('write '+str(source)+' '+path,True)
  for field,value in [('mode','0100644'),('uid','0'),('gid','0')]:query('set_inode_field '+path+' '+field+' '+value,True)
  for field in ['ctime','atime','mtime','crtime']:
   m=re.search(r'\b'+field+r': (0x[0-9a-f]+):([0-9a-f]+)',metadata)
   if not m or int(m.group(2),16):raise ValueError('Exact saved context timestamp required')
   query('set_inode_field '+path+' '+field+' '+m.group(1),True)
  query('ea_set -f '+str(context)+' '+path+' security.selinux',True)
  if read_label(path,'context-after-'+str(i))!=prior or query('cat '+path)!=payload:raise ValueError('Context append or label preservation failed')
  changes.append({'path':path,'old_sha256':hashlib.sha256(before).hexdigest(),'new_sha256':hashlib.sha256(payload).hexdigest(),'selinux_file_label_preserved':True,'appended_line':line.decode().strip()})
 if any(hashlib.sha256(query('cat '+p)).hexdigest()!=h for p,h in policies.items()):raise ValueError('Compiled policy changed')
 check=subprocess.run([str(e2fsck),'-fn',str(target)],capture_output=True,text=True,timeout=120);(output/'e2fsck.log').write_text(check.stdout+check.stderr)
 if check.returncode or target.stat().st_size!=1692925952:raise ValueError('Repaired ext4 must pass read-only integrity check')
 result={'scope':'Offline engineering service context repair; physical acceptance pending','base_system_sha256':BASE_SYSTEM,'system_raw_sha256':sha(target),'keymint_executable_unchanged':True,'keymint_executable_sha256':executable,'keymint_label':KEYMINT_LABEL[:-1].decode(),'context_changes':changes,'compiled_policy_unchanged':True,'policy_sha256':policies,'filesystem_check_passed':True,'kernel_changed':False,'init_changed':False,'physical_execution_admitted':False}
 (output/'repair-result.json').write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--system',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.system,a.output)))
