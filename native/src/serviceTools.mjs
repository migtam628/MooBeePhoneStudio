// Local inspection only: no extraction, installation, device access or network.
export async function inspectZip(file, apkReview=false) {
 if (!file || !Number.isSafeInteger(file.size) || file.size < 22) throw Error('invalid_archive');
 const read = async (start,end) => {
  const bytes = await file.slice(start,end).arrayBuffer();
  if (bytes.byteLength !== end-start) throw Error('invalid_archive');
  return new DataView(bytes);
 };
 const start=Math.max(0,file.size-65557), tail=await read(start,file.size);
 let end=-1;
 for(let i=tail.byteLength-22;i>=0;i--) if(tail.getUint32(i,true)===0x06054b50&&i+22+tail.getUint16(i+20,true)===tail.byteLength){end=i;break;}
 if(end<0) throw Error('invalid_archive');
 let count=tail.getUint16(end+10,true), size=tail.getUint32(end+12,true), offset=tail.getUint32(end+16,true), directoryEnd=start+end;
 const safe64=(view,pos)=>{const n=view.getBigUint64(pos,true);if(n>BigInt(Number.MAX_SAFE_INTEGER))throw Error('unsupported_archive');return Number(n);};
 const diskCount=tail.getUint16(end+8,true);
 if(tail.getUint16(end+4,true)||tail.getUint16(end+6,true)||diskCount!==count)throw Error('unsupported_archive');
 if(count===65535||size===0xffffffff||offset===0xffffffff){
  if(directoryEnd<20)throw Error('invalid_archive');
  const locator=await read(directoryEnd-20,directoryEnd);
  if(locator.getUint32(0,true)!==0x07064b50||locator.getUint32(4,true)!==0||locator.getUint32(16,true)!==1)throw Error('unsupported_archive');
  const zoff=safe64(locator,8);
  if(zoff+56>directoryEnd-20)throw Error('invalid_archive');
  const z=await read(zoff,zoff+56);
  if(z.getUint32(0,true)!==0x06064b50||safe64(z,4)<44||zoff+12+safe64(z,4)!==directoryEnd-20||z.getUint32(16,true)||z.getUint32(20,true))throw Error('invalid_archive');
  const zcount=safe64(z,32),zsize=safe64(z,40),zdir=safe64(z,48);
  if(safe64(z,24)!==zcount||(count!==65535&&count!==zcount)||(size!==0xffffffff&&size!==zsize)||(offset!==0xffffffff&&offset!==zdir))throw Error('invalid_archive');
  count=zcount;size=zsize;offset=zdir;directoryEnd=zoff;
 }
 if(count>10000||size>8388608)throw Error('unsupported_archive');
 if(offset+size!==directoryEnd)throw Error('invalid_archive');
 const dir=await read(offset,offset+size);let p=0,compressed=0,expanded=0,encrypted=0,unsafe=0;
 const apk={manifest:0,dex:0,nativeAbis:new Set(),v1Metadata:0},names=new Set();
 for(let i=0;i<count;i++){
  if(p+46>size||dir.getUint32(p,true)!==0x02014b50)throw Error('invalid_archive');
  let c=dir.getUint32(p+20,true),u=dir.getUint32(p+24,true),local=dir.getUint32(p+42,true);
  const n=dir.getUint16(p+28,true),x=dir.getUint16(p+30,true),m=dir.getUint16(p+32,true),next=p+46+n+x+m;
  if(dir.getUint16(p+34,true))throw Error('unsupported_archive');
  if(!n||next>size)throw Error('invalid_archive');
  if(c===0xffffffff||u===0xffffffff||local===0xffffffff){
   let q=p+46+n,stop=q+x,found=false;
   while(q+4<=stop){const tag=dir.getUint16(q,true),len=dir.getUint16(q+2,true);q+=4;if(q+len>stop)throw Error('invalid_archive');if(tag===1){let at=q;const value=()=>{if(at+8>q+len)throw Error('invalid_archive');const v=safe64(dir,at);at+=8;return v;};if(u===0xffffffff)u=value();if(c===0xffffffff)c=value();if(local===0xffffffff)local=value();found=true;break;}q+=len;}
   if(!found)throw Error('invalid_archive');
  }
  if(local>=offset||!Number.isSafeInteger(compressed+c)||!Number.isSafeInteger(expanded+u))throw Error('invalid_archive');
  const name=new TextDecoder().decode(new Uint8Array(dir.buffer,p+46,n));
  if(/^[\\/]|^[A-Za-z]:|(?:^|[\\/])\.\.(?:[\\/]|$)|[\x00-\x1f\x7f]/.test(name))unsafe++;
  if(apkReview){
   if(names.has(name))throw Error('duplicate_entry');names.add(name);
   if(name==='AndroidManifest.xml')apk.manifest++;
   if(/^classes(?:[2-9]|[1-9][0-9]+)?\.dex$/.test(name))apk.dex++;
   const abi=/^lib\/(arm64-v8a|armeabi-v7a|armeabi|x86|x86_64|riscv64)\/[^/]+\.so$/.exec(name);if(abi)apk.nativeAbis.add(abi[1]);
   if(/^META-INF\/[^/]+\.(?:RSA|DSA|EC|SF)$/i.test(name))apk.v1Metadata++;
  }
  if(dir.getUint16(p+8,true)&1)encrypted++;
  compressed+=c;expanded+=u;p=next;
 }
 if(p!==size)throw Error('invalid_archive');
 const summary={entries:count,compressed,expanded,encrypted,unsafe};
 if(!apkReview)return summary;
 if(apk.manifest!==1||encrypted||unsafe)throw Error('invalid_apk');
 return {...summary,manifestPresent:true,dexEntries:apk.dex,nativeAbis:[...apk.nativeAbis].sort(),v1SignatureMetadata:apk.v1Metadata,signatureStatus:'not_verified'};
}
export function modelHint(device,filename){
 if(typeof device!=='string'||typeof filename!=='string'||!/^SM-[A-Z0-9]{3,12}$/i.test(device))return 'unknown';
 const hints=[...filename.toUpperCase().matchAll(/(?:^|[^A-Z0-9])(SM-[A-Z0-9]{3,12})(?=$|[^A-Z0-9])/g)].map(m=>m[1]);
 if(!hints.length)return 'unknown';
 return hints.every(x=>x===device.toUpperCase())?'match':'mismatch';
}
export function filterApps(apps,query){return (apps??[]).filter(x=>x.toLowerCase().includes(query.trim().toLowerCase()));}
export function exportService(result,source){
 const {status,metadata,battery,storage,apps,batteryDetail,performance,appVersions,thermalStatus,networkCounters,disabledApps,samsungProfile}=result;
 return {schema:'moobee.android.service.v1',authorization_attested:true,device_modified:false,frp_status:'not_determined',status,metadata,apps,...(thermalStatus!==undefined?{thermal_status:thermalStatus}:{}),...(networkCounters?{network_counters:networkCounters}:{}),...(disabledApps?{reported_disabled_apps:disabledApps}:{}),...(samsungProfile?{samsung_profile:samsungProfile}:{}),...(appVersions?{app_versions:appVersions}:{}),...(performance?{performance}:{}),...(batteryDetail?{battery_detail:batteryDetail}:{}),health:battery||storage?{schema:'moobee.android.health.v1',device_modified:false,frp_status:'not_determined',battery_status:battery?'ok':'unavailable',storage_status:storage?'ok':'unavailable',battery,storage}:null,export_origin:source==='live'?'live':'imported'};
}
