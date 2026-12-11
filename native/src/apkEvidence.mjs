// Imported SDK evidence is not a trusted attestation. No APK execution or installation.
export const MAX_APK=512*1024*1024;
const hex=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
const integer=(x,min,max)=>Number.isSafeInteger(x)&&x>=min&&x<=max;
export function parseApkEvidence(raw){
 if(typeof raw!=='string'||raw.length>1048576)throw Error('report_size');
 const r=JSON.parse(raw);
 if(!r||r.schema!=='moobee.apk.sdk.v1'||r.device_modified!==false||r.publisher_authenticated!==false||!hex(r.sha256)||!integer(r.bytes,1,MAX_APK)||!['verified_by_sdk','not_verified'].includes(r.signature)||!Array.isArray(r.signer_sha256)||r.signer_sha256.length>32||r.signer_sha256.some(x=>!hex(x))||new Set(r.signer_sha256).size!==r.signer_sha256.length||![true,false,null].includes(r.reference_match))throw Error('invalid_report');
 if(r.signature==='verified_by_sdk'?!r.signer_sha256.length:r.signer_sha256.length!==0||r.reference_match!==null)throw Error('invalid_signature');
 if(r.reference_match===true&&r.signer_sha256.length!==1)throw Error('invalid_signer');
 let manifest=null;
 if(r.manifest!==null){
  const m=r.manifest;
  if(!m||typeof m.application_id!=='string'||m.application_id.length>255||!/^[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+$/.test(m.application_id)||!integer(m.version_code,0,Number.MAX_SAFE_INTEGER)||typeof m.version_name!=='string'||m.version_name.length>256||/[\x00-\x1f\x7f]/.test(m.version_name))throw Error('invalid_manifest');
  manifest={application_id:m.application_id,version_code:m.version_code,version_name:m.version_name};
  for(const key of ['min_sdk','target_sdk'])if(Object.hasOwn(m,key)){if(!integer(m[key],1,10000))throw Error('invalid_sdk');manifest[key]=m[key];}
 }
 return {sha256:r.sha256,bytes:r.bytes,signature:r.signature,signers:[...r.signer_sha256],manifest};
}
export function assessApkEvidence(local,report,expected=''){
 if(!local||!hex(local.sha256)||!integer(local.bytes,1,MAX_APK))throw Error('invalid_local');
 expected=expected.trim().toLowerCase();
 if(expected&&!hex(expected))throw Error('invalid_reference');
 const sameBytes=Boolean(report&&report.sha256===local.sha256&&report.bytes===local.bytes);
 const signerMatch=sameBytes&&expected&&report.signature==='verified_by_sdk'?report.signers.length===1&&report.signers[0]===expected:null;
 return {sameBytes,signerMatch,reportedSignature:sameBytes?report.signature:null,publisherAuthenticated:false,installationAuthorized:false};
}
