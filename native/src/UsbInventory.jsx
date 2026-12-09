import React,{useEffect,useRef,useState} from 'react';
import {invoke,isTauri} from '@tauri-apps/api/core';
import {parseUsbGroups} from './competitiveDiagnostics.mjs';
export default function UsbInventory({lang}){
 const es=lang==='es',[rows,R]=useState(null),[status,S]=useState('idle'),generation=useRef(0),pending=useRef(false);
 useEffect(()=>()=>{generation.current++;},[]);
 async function scan(){if(pending.current)return;pending.current=true;const id=++generation.current;R(null);S('busy');try{const data=parseUsbGroups(await invoke('usb_inventory',{authorized:true}));if(id===generation.current){R(data);S('ok');}}catch{if(id===generation.current)S('error');}finally{pending.current=false;}}
 return <div className="tool-block"><h3>{es?'Inventario USB detallado':'Detailed USB inventory'}</h3><p>{es?'Grupos VID/PID y clase USB visibles al equipo, sin números de serie ni acceso al dispositivo. No confirma identidad ni modo del teléfono.':'Host-visible VID/PID and USB class groups, without serial numbers or device access. Does not establish phone identity or mode.'}</p><button disabled={!isTauri()||status==='busy'} onClick={scan}>{es?'Consultar inventario':'Scan inventory'}</button><button disabled={status==='busy'} onClick={()=>{generation.current++;R(null);S('idle');}}>{es?'Borrar':'Clear'}</button><p role="status">{status==='busy'?(es?'Consultando…':'Scanning…'):status==='error'?(es?'Inventario no disponible':'Inventory unavailable'):status==='ok'?`${es?'Grupos':'Groups'}: ${rows.length}`:''}</p>{rows&&<ul>{rows.map(r=><li key={`${r.vid}:${r.pid}:${r.classCode}`}><code>{r.vid}:{r.pid}</code> · {es?'Clase':'Class'} {r.classCode} · {r.count} {r.vid==='04e8'?(es?'· VID Samsung':'· Samsung VID'):''}</li>)}</ul>}</div>;
}
