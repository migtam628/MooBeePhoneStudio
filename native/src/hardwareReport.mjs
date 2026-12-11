// Local review of reported host facts, not live identity or recovery proof.
export function reviewHardware(raw) {
  if(typeof raw!=='string'||new TextEncoder().encode(raw).length>1048576) throw Error('size');
  const r=JSON.parse(raw);
  const count=n=>Number.isSafeInteger(n)&&n>=0&&n<=100000;
  const obj=x=>x&&typeof x==='object'&&!Array.isArray(x);
  if(!obj(r)||r.schema!=='moobee.hardware.inventory.v1'||r.authorization_attested!==true||r.device_identity_verified!==false||r.device_modified!==false||r.recovery_verified!==false||r.frp_status!=='not_determined') throw Error('claims');
  if(!obj(r.usb)||!['ok','unavailable','unsupported','missing'].includes(r.usb.status)||(r.usb.status==='ok'?!count(r.usb.count):r.usb.count!==null)) throw Error('usb');
  if(!obj(r.portable)||r.portable.mtp_session_verified!==false||r.portable.device_access_verified!==false||!['label_hints','host_metadata','unavailable','unsupported'].includes(r.portable.status)||(['label_hints','host_metadata'].includes(r.portable.status)?!count(r.portable.count):r.portable.count!==null)) throw Error('portable');
  let imaging=null;
  if(Object.hasOwn(r,'interfaces')){
    const i=r.interfaces;
    if(!obj(i)||i.mtp_capability_verified!==false||i.device_access_verified!==false||!['host_metadata','not_requested','unavailable','unsupported'].includes(i.status)||(i.status==='host_metadata'?!count(i.imaging_class_count):i.imaging_class_count!==null)) throw Error('interfaces');
    if(i.status==='host_metadata'&&(r.observed_screen!=='normal_unlocked'||r.android?.connection!=='authorized_normal_connection'||r.android?.status!=='ok')) throw Error('authorization');
    imaging=i.imaging_class_count;
  }
  return {usb:r.usb.count,portable:r.portable.count,imaging};
}
