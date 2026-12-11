const statuses = ['ok','missing','unavailable','unsupported'];
const states = ['device','unauthorized','offline','recovery','sideload','bootloader','no permissions'];
export function review(raw) {
  if(typeof raw !== 'string' || new TextEncoder().encode(raw).length > 1048576) throw Error('size');
  const r = JSON.parse(raw);
  if(!r || r.authorization_attested !== true || r.frp_status !== 'not_determined' || r.frp_removed !== false || r.device_modified !== false) throw Error('claims');
  for(const key of ['usb','adb']) {
    if(!statuses.includes(r[key+'_status']) || !Array.isArray(r[key]) || r[key].some(x=>!x || typeof x!=='object' || Array.isArray(x)) || (r[key+'_status']!=='ok' && r[key].length)) throw Error('schema');
  }
  let monitoring;
  if (Object.hasOwn(r,'monitoring')) {
    const m=r.monitoring;
    if (!m || typeof m!=='object' || Array.isArray(m) || typeof m.native_available!=='boolean' || ![m.event_batches,m.poll_requests].every(n=>Number.isSafeInteger(n)&&n>=0)) throw Error('monitoring');
    monitoring={nativeAvailable:m.native_available,eventBatches:m.event_batches,pollRequests:m.poll_requests};
  }
  return {usbCount:r.usb.length, adbCount:r.adb.length, usbStatus:r.usb_status, adbStatus:r.adb_status, states:[...new Set(r.adb.map(x=>x.state).filter(x=>states.includes(x)))],...(monitoring?{monitoring}:{})};
}

export function reviewEventProbe(raw) {
  if(typeof raw !== 'string' || new TextEncoder().encode(raw).length > 1048576) throw Error('size');
  const r=JSON.parse(raw);
  if(!r || typeof r!=='object' || Array.isArray(r) || typeof r.registration!=='boolean') throw Error('probe');
  if(r.registration===false) {
    if(Object.keys(r).length!==1) throw Error('probe');
    return {registration:false,disconnectEvent:false,reconnectEvent:false,deviceIdentityVerified:false};
  }
  if(r.device_identity_verified!==false || r.inventory_polling!==false || typeof r.disconnect_event!=='boolean' || typeof r.reconnect_event!=='boolean') throw Error('probe');
  if(Object.keys(r).some(k=>!['registration','device_identity_verified','inventory_polling','disconnect_event','reconnect_event'].includes(k))) throw Error('probe');
  return {registration:true,disconnectEvent:r.disconnect_event,reconnectEvent:r.reconnect_event,deviceIdentityVerified:false};
}

// Offline review of package_review.py output, not a new hash or trust decision.
export function reviewPackage(raw) {
  if(typeof raw!=='string'||new TextEncoder().encode(raw).length>1048576) throw Error('size');
  const p=JSON.parse(raw);
  if(!p||typeof p!=='object'||Array.isArray(p)||Object.keys(p).sort().join(',')!=='bytes,installed,oem_identity_verified,reference_match,sha256'||typeof p.sha256!=='string'||!/^[0-9a-f]{64}$/.test(p.sha256)||!Number.isSafeInteger(p.bytes)||p.bytes<0||p.bytes>8*1024**3||typeof p.reference_match!=='boolean'||p.installed!==false||p.oem_identity_verified!==false) throw Error('package');
  return {sha256:p.sha256,bytes:p.bytes,referenceMatch:p.reference_match};
}

// Imported Authenticode evidence is not a fresh signature inspection.
export function reviewSignature(raw, expected) {
  if(typeof raw!=='string'||new TextEncoder().encode(raw).length>1048576) throw Error('size');
  if(typeof expected!=='string'||!/^[a-fA-F0-9]{64}$/.test(expected.trim())) throw Error('reference');
  const p=JSON.parse(raw);
  if(!p||typeof p!=='object'||Array.isArray(p)||Object.keys(p).sort().join(',')!=='certificate_sha256,installed,oem_identity_verified,reference_match,signer,status'||p.installed!==false||p.oem_identity_verified!==false) throw Error('signature');
  const statuses=['Valid','UnknownError','NotSigned','HashMismatch','NotTrusted','NotSupportedFileFormat','Incompatible','Unverified'];
  if(!statuses.includes(p.status)||!(p.signer===null||typeof p.signer==='string'&&p.signer.length<=512)||!(p.reference_match===null||typeof p.reference_match==='boolean')) throw Error('signature');
  if(!(p.certificate_sha256===null||typeof p.certificate_sha256==='string'&&/^[a-f0-9]{64}$/.test(p.certificate_sha256)&&p.status==='Valid')) throw Error('signature');
  return {status:p.status,referenceMatch:p.status==='Valid'&&p.certificate_sha256===expected.trim().toLowerCase()};
}
