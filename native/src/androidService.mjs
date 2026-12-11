const fields = ['manufacturer','model','android_version','security_patch','build_id','baseband'];
const statuses = ['ok','partial','diagnostic_failed','device_changed_or_failed','normal_unlocked_authorization_required','adb_not_installed','authorized_usb_connection_required'];
const validInt = (x,min,max) => Number.isSafeInteger(x)&&x>=min&&x<=max;
export function parseService(raw){
 if(typeof raw!=='string'||raw.length>1048576)throw Error('size');
 const r=JSON.parse(raw);
 if(!r||r.schema!=='moobee.android.service.v1'||r.authorization_attested!==true||r.device_modified!==false||r.frp_status!=='not_determined'||!statuses.includes(r.status))throw Error('report');
 if(!r.metadata||typeof r.metadata!=='object'||Array.isArray(r.metadata))throw Error('metadata');
 const metadata={};for(const k of fields){const v=r.metadata[k];if(v!==undefined){if(typeof v!=='string'||v.length>256||/[\x00-\x1f\x7f]/.test(v))throw Error('metadata');metadata[k]=v;}}
 const apps=r.apps;if(apps!==null&&(!Array.isArray(apps)||apps.length>2000||apps.some(x=>typeof x!=='string'||x.length>255||!/^[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+$/.test(x))))throw Error('apps');
 let battery=null,storage=null;
 if(r.health!==null){const h=r.health;if(!h||h.schema!=='moobee.android.health.v1'||h.device_modified!==false||h.frp_status!=='not_determined')throw Error('health');
 if(h.battery_status==='ok'){const b=h.battery;if(!b||!validInt(b.level_percent,0,100))throw Error('battery');battery={level_percent:b.level_percent,temperature_c:Number.isFinite(b.temperature_c)?b.temperature_c:null,voltage_mv:validInt(b.voltage_mv,0,20000)?b.voltage_mv:null,health_code:validInt(b.health_code,1,7)?b.health_code:null,status_code:validInt(b.status_code,1,5)?b.status_code:null};}
 if(h.storage_status==='ok'){const s=h.storage;if(!s||!validInt(s.total_bytes,1,Number.MAX_SAFE_INTEGER)||!validInt(s.used_bytes,0,s.total_bytes)||!validInt(s.available_bytes,0,s.total_bytes)||s.used_bytes+s.available_bytes>s.total_bytes)throw Error('storage');storage={total_bytes:s.total_bytes,used_bytes:s.used_bytes,available_bytes:s.available_bytes};}}
 if(!['ok','partial'].includes(r.status)&&(battery||storage||apps!==null||Object.keys(metadata).length))throw Error('inconsistent');
 if(r.status==='ok'&&(!battery||!storage||apps===null||Object.keys(metadata).length!==fields.length))throw Error('incomplete');
 const result={status:r.status,metadata,battery,storage,apps};
 if(r.battery_detail!==undefined){
  const d=r.battery_detail;if(!battery||!d||typeof d!=='object'||Array.isArray(d))throw Error('battery_detail');
  const bounds={charge_counter_uah:100000000,cycle_count:100000};const flags=['ac_powered','usb_powered','wireless_powered','present'];const detail={};
  for(const [k,v] of Object.entries(d)){if(Object.hasOwn(bounds,k)&&validInt(v,0,bounds[k])||flags.includes(k)&&typeof v==='boolean')detail[k]=v;else throw Error('battery_detail');}
  if(Object.keys(detail).length)result.batteryDetail=detail;
 }
 if(r.app_versions!==undefined){
  const v=r.app_versions;if(!['ok','partial'].includes(r.status)||!apps||!v||typeof v!=='object'||Array.isArray(v))throw Error('app_versions');
  const keys=Object.keys(v),names=new Set(apps);if(keys.length!==names.size||keys.some(k=>!names.has(k)||!validInt(v[k],0,Number.MAX_SAFE_INTEGER)))throw Error('app_versions');
  result.appVersions=Object.fromEntries(keys.map(k=>[k,v[k]]));
 }
 if(r.performance!==undefined){
  const p=r.performance;if(!['ok','partial'].includes(r.status)||!p||typeof p!=='object'||Array.isArray(p))throw Error('performance');
  const detail={};for(const [k,v] of Object.entries(p)){
   if(k==='cpu_abi'&&['arm64-v8a','armeabi-v7a','armeabi','x86','x86_64','riscv64'].includes(v))detail[k]=v;
   else if(k==='ram_total_bytes'&&validInt(v,1,1099511627776)||k==='ram_available_bytes'&&validInt(v,0,1099511627776))detail[k]=v;
   else if(['swap_total_bytes','swap_free_bytes'].includes(k)&&validInt(v,0,1099511627776))detail[k]=v;
   else throw Error('performance');
  }
  if(Object.hasOwn(detail,'ram_available_bytes')&&(!detail.ram_total_bytes||detail.ram_available_bytes>detail.ram_total_bytes))throw Error('performance');
  if(Object.hasOwn(detail,'swap_total_bytes')!==Object.hasOwn(detail,'swap_free_bytes')||detail.swap_free_bytes>detail.swap_total_bytes)throw Error('performance');
  result.performance=detail;
 }
 const optional=['thermal_status','network_counters','reported_disabled_apps','samsung_profile'];
 if(optional.some(k=>Object.hasOwn(r,k))&&!['ok','partial'].includes(r.status))throw Error('optional_status');
 if(Object.hasOwn(r,'thermal_status')){if(!validInt(r.thermal_status,0,6))throw Error('thermal');result.thermalStatus=r.thermal_status;}
 if(Object.hasOwn(r,'network_counters')){const n=r.network_counters;if(!n||Object.keys(n).length!==3||!validInt(n.rx_bytes,0,Number.MAX_SAFE_INTEGER)||!validInt(n.tx_bytes,0,Number.MAX_SAFE_INTEGER)||!validInt(n.interface_count,1,256))throw Error('network');result.networkCounters={rx_bytes:n.rx_bytes,tx_bytes:n.tx_bytes,interface_count:n.interface_count};}
 if(Object.hasOwn(r,'reported_disabled_apps')){const d=r.reported_disabled_apps;if(!apps||!Array.isArray(d)||d.length>apps.length||new Set(d).size!==d.length||d.some(x=>!apps.includes(x)))throw Error('disabled_apps');result.disabledApps=[...d];}
 if(Object.hasOwn(r,'samsung_profile')){const p=r.samsung_profile;if(metadata.manufacturer?.toLowerCase()!=='samsung'||!/^SM-[A-Z0-9]{3,12}$/i.test(metadata.model??'')||!p||typeof p!=='object'||Array.isArray(p)||!Object.keys(p).length||Object.entries(p).some(([k,v])=>!['product_device','board_platform'].includes(k)||typeof v!=='string'||!/^[A-Za-z0-9_.-]{1,64}$/.test(v)))throw Error('samsung_profile');result.samsungProfile={...p};}
 return result;
}
