import gzip,stat,struct,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build_diagnostic_initramfs import archive
from prepare_android_direct_boot import ramdisk,ROOT,MAX_CPIO
def elf(interpreter=False):
    b=bytearray(84);b[:7]=b'\x7fELF\x01\x01\x01';struct.pack_into('<HH',b,16,2,40);struct.pack_into('<I',b,28,52);struct.pack_into('<HH',b,42,32,1);struct.pack_into('<I',b,52,3 if interpreter else 1)
    return bytes(b)
def entries():
    return [('dev',stat.S_IFDIR|0o755,b'',(0,0)),('init',stat.S_IFREG|0o750,elf(),(0,0)),('fstab.douglas',stat.S_IFREG|0o640,(ROOT/'projects/firetabs-android/android-integration/device/init/fstab.douglas').read_bytes(),(0,0))]
class AndroidRamdisk(unittest.TestCase):
 def test_android_identical_directory_entries_are_valid(self):
    e=entries();e.append(e[0]);raw,report=ramdisk(gzip.compress(archive(e)))
    self.assertEqual(report['identical_directory_duplicates'],['dev']);self.assertTrue(report['first_stage_init_arm32_static'])
 def test_duplicate_executable_rejected(self):
    e=entries();e.append(e[1])
    with self.assertRaisesRegex(ValueError,'duplicate'):ramdisk(gzip.compress(archive(e)))
 def test_unsafe_name_rejected(self):
    e=entries();e.append(('../outside',stat.S_IFREG|0o600,b'x',(0,0)))
    with self.assertRaisesRegex(ValueError,'Unsafe'):ramdisk(gzip.compress(archive(e)))
 def test_first_stage_cannot_require_host_or_system_linker(self):
    e=entries();e[1]=('init',stat.S_IFREG|0o750,elf(True),(0,0))
    with self.assertRaisesRegex(ValueError,'dynamic interpreter'):ramdisk(gzip.compress(archive(e)))
 def test_modified_fstab_cannot_enter_package(self):
    e=entries();e[2]=('fstab.douglas',stat.S_IFREG|0o640,b'/dev/userdata /data ext4 rw format',(0,0))
    with self.assertRaisesRegex(ValueError,'system-only'):ramdisk(gzip.compress(archive(e)))
 def test_concatenated_and_oversized_archives_rejected(self):
    good=gzip.compress(archive(entries()))
    for bad in [good+good,gzip.compress(b'x'*(MAX_CPIO+1))]:
      with self.subTest(size=len(bad)),self.assertRaisesRegex(ValueError,'bounded complete'):ramdisk(bad)

class GroupedInputAdmission(unittest.TestCase):
 def evidence(self):
  from prepare_android_direct_boot import GROUPED_SOURCE_COMMIT,GROUPED_IMAGE_SHA
  vm={'passed':True,'kernel_sha256':GROUPED_IMAGE_SHA,'android_ramdisk_sha256':'a7582a85a4201e912586dab0e4fe6351896e51ec7558c0e4b089ff15d67c5c01','system_sha256':'b'*64,'kernel_panic':False,'critical_service_abort':False,'init_fatal_reboot':False,'bootstrap_failure_reboot':False,'system_read_only':True,'network_attached':False,'selinux_enforcing_requested':True}
  return {'source_commit':GROUPED_SOURCE_COMMIT,'native_build_passed':True,'installed_output_audit_passed':True,'artifact_download_verified':True,'permanent_results_verified':True,'system_partition_bytes':1692925952,'ramdisk_sha256':'a7582a85a4201e912586dab0e4fe6351896e51ec7558c0e4b089ff15d67c5c01','system_raw_sha256':'b'*64,'vm':{m:dict(vm,virtualization=m) for m in ['on','off']}}
 def test_exact_saved_build_vm_and_kernel_can_be_packaged_offline(self):
  from prepare_android_direct_boot import input_contract,GROUPED_IMAGE_SHA
  self.assertEqual(input_contract(GROUPED_IMAGE_SHA,'a7582a85a4201e912586dab0e4fe6351896e51ec7558c0e4b089ff15d67c5c01',self.evidence())['kernel_sha256'],GROUPED_IMAGE_SHA)
 def test_missing_saved_results_cannot_admit_packaging(self):
  from prepare_android_direct_boot import input_contract,GROUPED_IMAGE_SHA
  for flag in ['native_build_passed','installed_output_audit_passed','artifact_download_verified','permanent_results_verified']:
   q=self.evidence();q[flag]=False
   with self.assertRaises(ValueError):input_contract(GROUPED_IMAGE_SHA,'a7582a85a4201e912586dab0e4fe6351896e51ec7558c0e4b089ff15d67c5c01',q)
 def test_vm_for_different_or_failing_images_cannot_admit_packaging(self):
  from prepare_android_direct_boot import input_contract,GROUPED_IMAGE_SHA
  for key,value in [('system_sha256','c'*64),('critical_service_abort',True),('network_attached',True),('system_read_only',False)]:
   q=self.evidence();q['vm']['on'][key]=value
   with self.assertRaises(ValueError):input_contract(GROUPED_IMAGE_SHA,'a7582a85a4201e912586dab0e4fe6351896e51ec7558c0e4b089ff15d67c5c01',q)
 def test_new_kernel_cannot_bypass_qualification_via_old_path(self):
  from prepare_android_direct_boot import input_contract,GROUPED_IMAGE_SHA
  with self.assertRaises(ValueError):input_contract(GROUPED_IMAGE_SHA,'a7582a85a4201e912586dab0e4fe6351896e51ec7558c0e4b089ff15d67c5c01')

class PlatformAliasRamdisk(unittest.TestCase):
 def test_alias_adds_one_identical_fstab_without_changing_init_or_existing_entries(self):
  from prepare_android_platform_aliases import with_platform_alias
  original=gzip.compress(archive(entries()));fixed,proof=with_platform_alias(original);_,r=ramdisk(fixed)
  self.assertEqual(r['entries']['fstab.mt8163']['sha256'],r['entries']['fstab.douglas']['sha256']);self.assertTrue(proof['init_unchanged'])
  with self.assertRaises(ValueError):with_platform_alias(fixed)
 def test_bad_platform_alias_is_rejected(self):
  e=entries();e.append(('fstab.mt8163',stat.S_IFREG|0o640,b'/dev/userdata /data ext4 rw format',(0,0)))
  with self.assertRaisesRegex(ValueError,'Platform fstab alias'):ramdisk(gzip.compress(archive(e)))

class PlatformAliasPackageAdmission(unittest.TestCase):
 def alias_evidence(self):
  from prepare_android_direct_boot import GROUPED_BASE_RAMDISK,GROUPED_BASE_SYSTEM
  q=GroupedInputAdmission.evidence(self);q['ramdisk_sha256']='c'*64;q['system_raw_sha256']='d'*64
  q['hardware_aliases']={'base_ramdisk_sha256':GROUPED_BASE_RAMDISK,'base_system_sha256':GROUPED_BASE_SYSTEM,'ramdisk_sha256':'c'*64,'system_raw_sha256':'d'*64,'alias_only_delta_verified':True,'selinux_labels_preserved':True,'filesystem_check_passed':True,'kernel_changed':False,'ramdisk':{'only_added_entry':'fstab.mt8163','original_entries_unchanged':True,'init_unchanged':True,'result_sha256':'c'*64},'system_aliases':[{'source':a,'alias':b,'same_inode_verified':True,'selinux_label_preserved':True} for a,b in [('/system/vendor/etc/fstab.douglas','/system/vendor/etc/fstab.mt8163'),('/system/vendor/etc/init/hw/init.douglas.rc','/system/vendor/etc/init/hw/init.mt8163.rc')]]}
  for mode in ['on','off']:q['vm'][mode].update(android_ramdisk_sha256='c'*64,system_sha256='d'*64,hardware_boot_property='mt8163')
  return q
 def test_exact_alias_proof_and_actual_hardware_vm_are_admitted(self):
  from prepare_android_direct_boot import input_contract,GROUPED_IMAGE_SHA
  self.assertEqual(input_contract(GROUPED_IMAGE_SHA,'c'*64,self.alias_evidence())['hardware_boot_property'],'mt8163')
 def test_wrong_hardware_or_changed_selinux_cannot_qualify_alias_fix(self):
  from prepare_android_direct_boot import input_contract,GROUPED_IMAGE_SHA
  q=self.alias_evidence();q['vm']['on']['hardware_boot_property']='douglas'
  with self.assertRaises(ValueError):input_contract(GROUPED_IMAGE_SHA,'c'*64,q)
  q=self.alias_evidence();q['hardware_aliases']['selinux_labels_preserved']=False
  with self.assertRaises(ValueError):input_contract(GROUPED_IMAGE_SHA,'c'*64,q)

class PartitionLookupAdmission(unittest.TestCase):
 def evidence(self):
  q=PlatformAliasPackageAdmission.alias_evidence(self)
  old='71aa869ffb0805bbd4f986b650f3f8c51e1ff4f4d3776e92f10f622224e36873';system='b53b0fc4c0b3d7c843d4c825ce5e520a87975e7f3cb552e7baaadbb830c446ab'
  q['hardware_aliases'].update(ramdisk_sha256=old,system_raw_sha256=system);q['hardware_aliases']['ramdisk']['result_sha256']=old
  q['ramdisk_sha256']='e'*64;q['system_raw_sha256']=system
  q['partition_fstab']={'base_ramdisk_sha256':old,'ramdisk_sha256':'e'*64,'system_raw_sha256':system,'target_block_device':'/dev/block/platform/soc/11230000.mmc/by-name/system','partition_name':'system','partition_number':14,'changed_entries':['fstab.douglas','fstab.mt8163'],'fstab_only_delta_verified':True,'init_unchanged':True,'system_image_unchanged':True,'kernel_image_unchanged':True}
  for vm in q['vm'].values():vm.update(android_ramdisk_sha256='e'*64,system_sha256=system,named_partition_model=True,partition_number=14,partition_name='system')
  return q
 def test_named_partition_proof_admitted_but_old_whole_disk_vm_rejected(self):
  from prepare_android_direct_boot import input_contract,GROUPED_IMAGE_SHA
  q=self.evidence();input_contract(GROUPED_IMAGE_SHA,'e'*64,q)
  q['vm']['off']['named_partition_model']=False
  with self.assertRaisesRegex(ValueError,'GPT'):input_contract(GROUPED_IMAGE_SHA,'e'*64,q)
 def test_changed_system_cannot_claim_boot_only_correction(self):
  from prepare_android_direct_boot import input_contract,GROUPED_IMAGE_SHA
  q=self.evidence();q['partition_fstab']['system_image_unchanged']=False
  with self.assertRaisesRegex(ValueError,'unchanged-system'):input_contract(GROUPED_IMAGE_SHA,'e'*64,q)


class Arm64Ramdisk(unittest.TestCase):
 def test_static_aarch64_init_admitted_but_dynamic_rejected(self):
  for dynamic in [False,True]:
   blob=bytearray(120);blob[:7]=b'\x7fELF\x02\x01\x01';struct.pack_into('<HH',blob,16,2,183);struct.pack_into('<Q',blob,32,64);struct.pack_into('<HH',blob,54,56,1);struct.pack_into('<I',blob,64,3 if dynamic else 1)
   e=entries();e[1]=('init',stat.S_IFREG|0o750,bytes(blob),(0,0));data=gzip.compress(archive(e))
   if dynamic:
    with self.assertRaisesRegex(ValueError,'dynamic interpreter'):ramdisk(data)
   else:
    _,r=ramdisk(data);self.assertTrue(r['first_stage_init_arm64_static']);self.assertFalse(r['first_stage_init_arm32_static'])
