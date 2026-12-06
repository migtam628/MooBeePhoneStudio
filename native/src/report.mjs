const statuses = ['ok','missing','unavailable','unsupported'];
const states = ['device','unauthorized','offline','recovery','sideload','bootloader','no permissions'];
export function review(raw) {
  if(typeof raw !== 'string' || new TextEncoder().encode(raw).length > 1048576) throw Error('size');
  const r = JSON.parse(raw);
  if(!r || r.authorization_attested !== true || r.frp_status !== 'not_determined' || r.frp_removed !== false || r.device_modified !== false) throw Error('claims');
  for(const key of ['usb','adb']) {
    if(!statuses.includes(r[key+'_status']) || !Array.isArray(r[key]) || r[key].some(x=>!x || typeof x!=='object' || Array.isArray(x)) || (r[key+'_status']!=='ok' && r[key].length)) throw Error('schema');
  }
  return {usbCount:r.usb.length, adbCount:r.adb.length, usbStatus:r.usb_status, adbStatus:r.adb_status, states:[...new Set(r.adb.map(x=>x.state).filter(x=>states.includes(x)))]};
}
