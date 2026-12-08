// Local inspection only: no extraction, installation, device access or network.
export async function inspectZip(file) {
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
 const count=tail.getUint16(end+10,true), size=tail.getUint32(end+12,true), offset=tail.getUint32(end+16,true);
 if(tail.getUint16(end+4,true)||tail.getUint16(end+6,true)||tail.getUint16(end+8,true)!==count||count===65535||size===0xffffffff||offset===0xffffffff||count>10000||size>8388608)throw Error('unsupported_archive');
 if(offset+size!==start+end)throw Error('invalid_archive');
 const dir=await read(offset,offset+size);let p=0,compressed=0,expanded=0,encrypted=0,unsafe=0;
 for(let i=0;i<count;i++){
  if(p+46>size||dir.getUint32(p,true)!==0x02014b50)throw Error('invalid_archive');
  const c=dir.getUint32(p+20,true),u=dir.getUint32(p+24,true),n=dir.getUint16(p+28,true),x=dir.getUint16(p+30,true),m=dir.getUint16(p+32,true),next=p+46+n+x+m;
  if(c===0xffffffff||u===0xffffffff||dir.getUint32(p+42,true)===0xffffffff||dir.getUint16(p+34,true))throw Error('unsupported_archive');
  if(!n||next>size||dir.getUint32(p+42,true)>=offset)throw Error('invalid_archive');
  const name=new TextDecoder().decode(new Uint8Array(dir.buffer,p+46,n));
  if(/^[\\/]|^[A-Za-z]:|(?:^|[\\/])\.\.(?:[\\/]|$)|[\x00-\x1f\x7f]/.test(name))unsafe++;
  if(dir.getUint16(p+8,true)&1)encrypted++;
  compressed+=c;expanded+=u;p=next;
 }
 if(p!==size)throw Error('invalid_archive');
 return {entries:count,compressed,expanded,encrypted,unsafe};
}
export function modelHint(device,filename){
 if(typeof device!=='string'||typeof filename!=='string'||!/^SM-[A-Z0-9]{3,12}$/i.test(device))return 'unknown';
 const hints=[...filename.toUpperCase().matchAll(/(?:^|[^A-Z0-9])(SM-[A-Z0-9]{3,12})(?=$|[^A-Z0-9])/g)].map(m=>m[1]);
 if(!hints.length)return 'unknown';
 return hints.every(x=>x===device.toUpperCase())?'match':'mismatch';
}
export function filterApps(apps,query){return (apps??[]).filter(x=>x.toLowerCase().includes(query.trim().toLowerCase()));}
export function exportService(result,source){
 const {status,metadata,battery,storage,apps}=result;
 return {schema:'moobee.android.service.v1',authorization_attested:true,device_modified:false,frp_status:'not_determined',status,metadata,apps,health:battery||storage?{schema:'moobee.android.health.v1',device_modified:false,frp_status:'not_determined',battery_status:battery?'ok':'unavailable',storage_status:storage?'ok':'unavailable',battery,storage}:null,export_origin:source==='live'?'live':'imported'};
}
