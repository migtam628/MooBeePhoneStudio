// Sanitized, local-only evidence and session state; no device operations.
import {review} from './report.mjs';
export const TARGET='SM-A135U';
export const ROUTES=Object.freeze(['account','service','enterprise']);
export const CHECKS=Object.freeze(['same_device','official_recovery','setup_completed','home_screen']);
const fields=['android','build','patch','baseband'];
const connections=['device','sideload','recovery','unauthorized','offline','bootloader','no permissions'];
const screens=['unknown','google_verification','normal_setup_or_unlocked','other'];
function model(value){if(typeof value!=='string')return null;const v=value.trim().toUpperCase().replaceAll('_','-');return /^SM-[A-Z0-9]{4,10}$/.test(v)?v:null;}
function format(field,v){
 if(v===undefined||v===null||v==='')return 'unavailable';
 let ok=typeof v==='string'&&v.length<=128;
 if(ok&&field==='android')ok=/^[0-9]{1,2}(\.[0-9]{1,2}){0,2}$/.test(v);
 else if(ok&&field==='patch'){const d=new Date(v+'T00:00:00Z');ok=/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(v)&&v>='2008-01-01'&&!Number.isNaN(d.getTime())&&d.toISOString().slice(0,10)===v;}
 else if(ok)ok=/^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/.test(v);
 return ok?'format_valid':'invalid_format';
}
// Imported timestamps are reported metadata, not signed or independently verified.
// Python exports UTC ISO timestamps; reject impossible calendar values and non-UTC forms.
function utcMillis(value){
 if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)$/.test(value))return null;
 const ms=Date.parse(value), d=new Date(ms);
 return Number.isFinite(ms)&&d.toISOString().slice(0,19)===value.slice(0,19)?ms:null;
}
function requireAuth(authorized){if(authorized!==true)throw Error('authorization');}
export function inspectFrp(raw,authorized){
 requireAuth(authorized);review(raw);const r=JSON.parse(raw), d=r.adb.length===1?r.adb[0]:null;
 const detected_model=model(d?.model), connection=connections.includes(d?.state)?d.state:'unknown', screen_observation=screens.includes(r.technician_observation)?r.technician_observation:'unknown';
 const metadata=Object.fromEntries(fields.map(f=>[f,format(f,detected_model===TARGET&&connection==='device'?d[f]:undefined)]));
 const report_time=utcMillis(r.created_utc), scan_time=utcMillis(r.scan_completed_utc);
 if(Object.hasOwn(r,'scan_completed_utc')&&(scan_time===null||report_time===null||scan_time>report_time))throw Error('scan_time');
 return {detected_model,connection,screen_observation,metadata,report_time,scan_time};
}
export function assessFrp(evidence,authorized,reference,route,checks={}){
 requireAuth(authorized);if(!ROUTES.includes(route)||!evidence||typeof checks!=='object'||!checks||Array.isArray(checks)||Object.keys(checks).some(k=>!CHECKS.includes(k)||typeof checks[k]!=='boolean'))throw Error('evidence');
 const ref=model(reference), m=evidence.detected_model;
 const reference_model_comparison=!ref||!m?'unknown':ref===m?'model_match_only':'model_mismatch';
 const recovery_outcome=evidence.screen_observation==='google_verification'?'verification_observed':m===TARGET&&evidence.connection==='device'&&evidence.screen_observation==='normal_setup_or_unlocked'&&reference_model_comparison!=='model_mismatch'&&(!reference||ref!==null)&&CHECKS.every(k=>checks[k]===true)?'technician_reported_setup_complete':'pending';
 return {...evidence,reference_model_comparison,recovery_outcome,firmware_compatibility:'not_verified',frp_status:'not_determined',frp_removed:false,device_modified:false};
}
export function transition(rows,action,authorized,evidence,route,reference='',checks={},epoch=0){
 requireAuth(authorized);const active=rows.at(-1)?.status==='active';
 if(action==='cancel'){if(!active)throw Error('session');return [...rows.slice(0,-1),{...rows.at(-1),status:'cancelled',outcome:'pending'}];}
 if(!Number.isSafeInteger(epoch)||epoch<0||(reference&&!model(reference)))throw Error('revision');
 const a=assessFrp(evidence,authorized,reference,route,checks);
 if(action==='start'){
  if(active||!Number.isFinite(a.report_time)||a.detected_model!==TARGET||a.screen_observation!=='google_verification'||a.reference_model_comparison==='model_mismatch')throw Error('session');
  return [...rows,{id:(rows.at(-1)?.id??0)+1,model:TARGET,route,status:'active',initial_connection:a.connection,initial_observation:'google_verification',outcome:'pending',baseline_epoch:epoch,baseline_time:a.scan_time??a.report_time}].slice(-20);
 }
 if(action==='finish'&&active&&rows.at(-1).route===route&&epoch>rows.at(-1).baseline_epoch&&Number.isFinite(a.scan_time)&&a.scan_time>rows.at(-1).baseline_time&&a.recovery_outcome==='technician_reported_setup_complete'&&a.reference_model_comparison!=='model_mismatch')return [...rows.slice(0,-1),{...rows.at(-1),status:'completed',outcome:a.recovery_outcome}];
 throw Error('session');
}
export function exportSessions(rows,authorized){requireAuth(authorized);return {schema:'moobee.frp.sessions.v1',authorization_attested:true,storage:'session_only',sessions:rows.map(({baseline_epoch,baseline_time,...row})=>row),frp_status:'not_determined',frp_removed:false,device_modified:false};}
