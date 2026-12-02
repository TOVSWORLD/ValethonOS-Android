import gzip,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from validate_android_bootstrap_vm import vm_ramdisk,assess,VM_SYSTEM
from build_diagnostic_initramfs import archive
from test_android_direct_boot import entries
class AndroidBootstrapVM(unittest.TestCase):
 def test_vm_archive_changes_only_storage_entry_and_keeps_init(self):
  original=archive(entries());data,delta=vm_ramdisk(gzip.compress(original),VM_SYSTEM);decoded=gzip.decompress(data)
  self.assertIn(VM_SYSTEM.encode()+b' /system ext4 ro,barrier=1 wait,first_stage_mount',decoded)
  self.assertNotIn(b'/dev/block/mmcblk0p14',decoded);self.assertTrue(delta['original_android_init_unchanged'])
  for name,mode,payload,dev in entries():
   if name=='init':self.assertIn(payload,decoded)
 def test_second_stage_alone_is_not_bootstrap_pass(self):
  d=b'init first stage started!\ninit second stage started!\n'
  self.assertFalse(assess(d)['passed'])
  self.assertFalse(assess(d+b'bootstrap-apexd-failed')['passed'])
 def test_actual_apex_exit_zero_required_and_prior_failure_rejected(self):
  d=b"init first stage started!\ninit second stage started!\nService 'apexd-bootstrap' (pid 3) exited with status 0\n"
  self.assertTrue(assess(d)['passed'])
  for error in [b'Kernel panic',b'Failed to setup cpuset cgroup',b'bootstrap-apexd-failed',b'bpfloader-failed',b'reboot: Restarting system',b'critical process',b'InitFatalReboot']:
   self.assertFalse(assess(d+error)['passed'])

class PlatformFstabVm(unittest.TestCase):
 def test_both_identical_hardware_fstab_names_use_the_vm_disk(self):
  from prepare_android_platform_aliases import with_platform_alias
  original=gzip.compress(archive(entries()));fixed,_=with_platform_alias(original);data,proof=vm_ramdisk(fixed,VM_SYSTEM);decoded=gzip.decompress(data)
  self.assertNotIn(b'/dev/block/mmcblk0p14',decoded);self.assertEqual(decoded.count(VM_SYSTEM.encode()),2);self.assertTrue(proof['original_android_init_unchanged'])

 def test_named_lookup_cannot_be_hidden_by_unpartitioned_disk_model(self):
  with self.assertRaisesRegex(ValueError,'named GPT'):vm_ramdisk(gzip.compress(archive(entries())))


class LaterStartupAssessment(unittest.TestCase):
 def test_first_stage_pass_does_not_claim_framework_startup(self):
  from validate_android_bootstrap_vm import assess_startup
  self.assertFalse(assess_startup(b"init first stage started!\ninit second stage started!")['framework_startup_reached'])
 def test_framework_requires_positive_start_and_no_fatal_or_context_block(self):
  from validate_android_bootstrap_vm import assess_startup
  data=b"init: processing action (boot) from init.rc\ninit: ... started service 'zygote' has pid 42\n"
  self.assertTrue(assess_startup(data)['framework_startup_reached'])
  for error in [b'Kernel panic',b'critical process',b'InitFatalReboot',b"Could not start service 'vendor.keymint-default'"]:
   self.assertFalse(assess_startup(data+error)['framework_startup_reached'])
