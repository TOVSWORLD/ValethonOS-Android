#!/usr/bin/env python3
"""Correct only the first-stage system lookup in the saved mt8163 ramdisk."""
import argparse,gzip,hashlib,json
from pathlib import Path
from prepare_android_direct_boot import ramdisk
BASE_RAMDISK='71aa869ffb0805bbd4f986b650f3f8c51e1ff4f4d3776e92f10f622224e36873'
SYSTEM_SHA='b53b0fc4c0b3d7c843d4c825ce5e520a87975e7f3cb552e7baaadbb830c446ab'
SYSTEM_DEVICE='/dev/block/platform/soc/11230000.mmc/by-name/system'
def change(data):
 if hashlib.sha256(data).hexdigest()!=BASE_RAMDISK:raise ValueError('Exact saved platform-alias ramdisk required')
 raw,before=ramdisk(data);at=0;out=bytearray();changed=[]
 while True:
  header=bytearray(raw[at:at+110]);fields=[int(header[6+i*8:14+i*8],16) for i in range(13)];name=raw[at+110:at+110+fields[11]];begin=(at+110+fields[11]+3)&~3;payload=raw[begin:begin+fields[6]];at=(begin+fields[6]+3)&~3
  if name in [b'fstab.douglas\0',b'fstab.mt8163\0']:
   if payload.count(b'/dev/block/mmcblk0p14')!=1:raise ValueError('Exact previous raw system lookup required')
   payload=payload.replace(b'/dev/block/mmcblk0p14',SYSTEM_DEVICE.encode());header[54:62]=f'{len(payload):08x}'.encode();changed.append(name[:-1].decode())
  out+=header+name;out+=bytes(-len(out)%4);out+=payload;out+=bytes(-len(out)%4)
  if name==b'TRAILER!!!\0':break
 if set(changed)!={'fstab.douglas','fstab.mt8163'}:raise ValueError('Both documented platform fstab files required')
 out+=bytes(-len(out)%512);packed=gzip.compress(out,mtime=0);_,after=ramdisk(packed)
 if set(after['entries'])!=set(before['entries']) or any(after['entries'][k]!=v for k,v in before['entries'].items() if k not in changed):raise ValueError('Unexpected ramdisk change')
 result={'scope':'Boot-only first-stage named-partition lookup correction','base_ramdisk_sha256':hashlib.sha256(data).hexdigest(),'ramdisk_sha256':hashlib.sha256(packed).hexdigest(),'system_raw_sha256':SYSTEM_SHA,'target_block_device':SYSTEM_DEVICE,'partition_name':'system','partition_number':14,'changed_entries':sorted(changed),'fstab_only_delta_verified':True,'init_unchanged':True,'system_image_unchanged':True,'kernel_image_unchanged':True,'physical_execution_admitted':False};return packed,result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--android-ramdisk',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if a.output.exists():raise ValueError('Fresh output required')
 rd,result=change(a.android_ramdisk.read_bytes());a.output.mkdir(mode=0o700,parents=True);(a.output/'ramdisk.img').write_bytes(rd);(a.output/'lookup-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
