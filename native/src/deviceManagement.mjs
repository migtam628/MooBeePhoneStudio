// Compare independently entered reference fields, never infer install compatibility.
const model = v => typeof v==='string'&&/^SM-[A-Z0-9]{3,12}$/i.test(v.trim())?v.trim().toUpperCase():null;
const region = v => typeof v==='string'&&/^[A-Z0-9]{3}$/i.test(v.trim())?v.trim().toUpperCase():null;
const build = v => typeof v==='string'&&/^[A-Z0-9._-]{1,64}$/i.test(v.trim())?v.trim().toUpperCase():null;
export function compareFirmwareReferences(observed, reference){
 const result={};
 for(const [key,normalize] of [['model',model],['region',region],['build',build]]){
  const a=normalize(observed?.[key]),b=normalize(reference?.[key]);
  result[key]=!a||!b?'unknown':a===b?'match':'different';
 }
 // A different build might be a legitimate update; never infer version ordering.
 return {fields:result,status:result.model==='different'||result.region==='different'?'stop_mismatch':Object.values(result).every(x=>x==='match')?'reference_match_only':'review_required',installationAuthorized:false};
}
export function compareOrdinaryAppDetails(current,baseline){
 if(!current?.metadata?.manufacturer||!current.metadata.model||current.metadata.manufacturer!==baseline?.metadata?.manufacturer||current.metadata.model!==baseline?.metadata?.model||!Array.isArray(current.apps)||!Array.isArray(baseline.apps))throw Error('inventory_mismatch');
 const common=[...new Set(current.apps)].filter(x=>baseline.apps.includes(x)).sort();
 const versionsKnown=current.appVersions&&baseline.appVersions;
 const disabledKnown=Array.isArray(current.disabledApps)&&Array.isArray(baseline.disabledApps);
 return {versionChanges:versionsKnown?common.filter(x=>Number.isSafeInteger(current.appVersions[x])&&Number.isSafeInteger(baseline.appVersions[x])&&current.appVersions[x]!==baseline.appVersions[x]).map(x=>({package:x,before:baseline.appVersions[x],after:current.appVersions[x]})):null,
 disabledChanges:disabledKnown?common.filter(x=>current.disabledApps.includes(x)!==baseline.disabledApps.includes(x)).map(x=>({package:x,reportedDisabled:current.disabledApps.includes(x)})):null};
}
