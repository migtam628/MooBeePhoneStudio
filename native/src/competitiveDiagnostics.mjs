// Read-only host metadata and local comparisons; never infer physical identity.
export function parseUsbGroups(rows){
 if(!Array.isArray(rows)||rows.length>4096)throw Error('invalid_inventory');
 const seen=new Set();let total=0;
 return rows.map(row=>{
  if(!Array.isArray(row)||row.length!==4||row.some((x,i)=>!Number.isSafeInteger(x)||x<0||x>[65535,65535,255,4096][i])||row[3]===0)throw Error('invalid_inventory');
  const key=row.slice(0,3).join(':');total+=row[3];
  if(seen.has(key)||total>4096)throw Error('invalid_inventory');seen.add(key);
  return {vid:row[0].toString(16).padStart(4,'0'),pid:row[1].toString(16).padStart(4,'0'),classCode:row[2].toString(16).padStart(2,'0'),count:row[3]};
 });
}
export function storageBreakdown(storage){
 if(!storage)return null;
 const {total_bytes:t,used_bytes:u,available_bytes:a}=storage;
 if(![t,u,a].every(Number.isSafeInteger)||t<=0||u<0||a<0||u>t||a>t-u)throw Error('invalid_storage');
 return {usedPercent:100*u/t,availablePercent:100*a/t,otherBytes:t-u-a};
}
const modelValue=x=>typeof x==='string'&&/^SM-[A-Z0-9]{3,12}$/i.test(x.trim())?x.trim().toUpperCase():null;
export function compareOemModel(device,reference){
 const a=modelValue(device),b=modelValue(reference);
 return !a||!b?'unknown':a===b?'match':'mismatch';
}
export function compareAppReports(current,baseline){
 if(!current||!baseline||!Array.isArray(current.apps)||!Array.isArray(baseline.apps))throw Error('inventory_unavailable');
 if(!current.metadata?.manufacturer||!current.metadata?.model||current.metadata.manufacturer!==baseline.metadata?.manufacturer||current.metadata.model!==baseline.metadata?.model)throw Error('model_mismatch');
 const a=new Set(current.apps),b=new Set(baseline.apps);
 return {added:[...a].filter(x=>!b.has(x)).sort(),removed:[...b].filter(x=>!a.has(x)).sort()};
}

export function parseUsbInterfaces(rows){
 if(!Array.isArray(rows)||rows.length>16384)throw Error('invalid_interfaces');
 const seen=new Set();let total=0;
 return rows.map(row=>{
  if(!Array.isArray(row)||row.length!==6||row.some((x,i)=>!Number.isSafeInteger(x)||x<0||x>[65535,65535,255,255,255,16384][i])||row[5]===0)throw Error('invalid_interfaces');
  const key=row.slice(0,5).join(':');total+=row[5];if(seen.has(key)||total>16384)throw Error('invalid_interfaces');seen.add(key);
  return {key,vid:row[0].toString(16).padStart(4,'0'),pid:row[1].toString(16).padStart(4,'0'),codes:row.slice(2,5).map(x=>x.toString(16).padStart(2,'0')).join('/'),count:row[5]};
 });
}
