import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import prepare_android_startup_contexts as s
from validate_android_bootstrap_vm import run
class StartupContextSafety(unittest.TestCase):
 def test_non_image_input_stops_before_copy_or_tool(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);image=root/'image';image.write_bytes(b'not-an-image')
   with patch.object(s.shutil,'copyfile') as copy,patch.object(s.subprocess,'run') as tool:
    with self.assertRaisesRegex(ValueError,'Exact saved'):s.prepare(image,root/'output')
    copy.assert_not_called();tool.assert_not_called();self.assertFalse((root/'output').exists())
 def test_symlink_and_existing_output_rejected(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);image=root/'image';image.write_bytes(b'input');link=root/'link';link.symlink_to(image)
   for source,output in [(link,root/'output'),(image,root)]:
    with self.assertRaisesRegex(ValueError,'Fresh output'):s.prepare(source,output)
 def test_vm_observation_cannot_be_unbounded(self):
  for limit in [-1,0,1000000]:
   with self.assertRaisesRegex(ValueError,'bounded'):run(None,None,None,None,None,None,None,duration_seconds=limit)
