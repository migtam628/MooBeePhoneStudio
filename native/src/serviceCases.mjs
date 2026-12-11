// Session-only technician records. No device identifiers, credentials or recovery claims.
export const categories=Object.freeze(['connectivity','diagnostic','official_service']);
const count=n=>n===null||(Number.isSafeInteger(n)&&n>=0&&n<=100000);
function requireAuth(auth){if(auth!==true)throw Error('authorization');}
export function openCase(rows,category,auth){
 requireAuth(auth);if(!categories.includes(category)||rows.some(r=>r.status==='open')||rows.length>=20)throw Error('case');
 return [...rows,{id:(rows.at(-1)?.id??0)+1,category,status:'open',history:[]}];
}
export function closeCase(rows,auth){
 requireAuth(auth);if(rows.at(-1)?.status!=='open')throw Error('case');
 return [...rows.slice(0,-1),{...rows.at(-1),status:'closed'}];
}
export function appendSnapshot(rows,snapshot,auth,now=new Date()){
 requireAuth(auth);const current=rows.at(-1);
 if(current?.status!=='open'||current.history.length>=100||!snapshot||!['live_host','imported_hardware','imported_diagnostic'].includes(snapshot.source)||!count(snapshot.usb)||!count(snapshot.adb)||!count(snapshot.portable)||!count(snapshot.imaging)||!(now instanceof Date)||!Number.isFinite(now.getTime()))throw Error('snapshot');
 if(snapshot.source==='live_host'&&(snapshot.usb===null||snapshot.adb!==null||snapshot.portable!==null||snapshot.imaging!==null))throw Error('scope');
 if(snapshot.source==='imported_hardware'&&snapshot.adb!==null)throw Error('scope');
 if(snapshot.source==='imported_diagnostic'&&(snapshot.portable!==null||snapshot.imaging!==null))throw Error('scope');
 const {source,usb,adb,portable,imaging}=snapshot;
 return [...rows.slice(0,-1),{...current,history:[...current.history,{source,usb,adb,portable,imaging,recorded_utc:now.toISOString()}]}];
}
export function evidenceSnapshot(report){
 if(report?.kind==='hardware')return {source:'imported_hardware',usb:report.data.usb,adb:null,portable:report.data.portable,imaging:report.data.imaging};
 if(report?.kind==='diagnostic')return {source:'imported_diagnostic',usb:report.data.usbStatus==='ok'?report.data.usbCount:null,adb:report.data.adbStatus==='ok'?report.data.adbCount:null,portable:null,imaging:null};
 throw Error('report');
}
export function hostSnapshot(n){if(!count(n)||n===null)throw Error('count');return {source:'live_host',usb:n,adb:null,portable:null,imaging:null};}
export function exportCases(rows,auth){requireAuth(auth);return {schema:'moobee.service.cases.v1',storage:'session_only',authorization_attested:true,cases:rows,device_identity_verified:false,recovery_verified:false,device_modified:false};}
