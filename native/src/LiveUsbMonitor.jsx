import React,{useEffect,useRef,useState} from 'react';
import {invoke,isTauri} from '@tauri-apps/api/core';
import {createUsbMonitor} from './usbMonitor.mjs';
const labels={en:{title:'Live USB monitoring',start:'Start monitoring',stop:'Stop and clear',idle:'Monitoring stopped',busy:'Reading host inventory…',error:'USB inventory unavailable; retrying',ok:'Visible USB records',baseline:'Baseline count',increase:'Count increased',decrease:'Count decreased',unchanged:'Count unchanged',notice:'Host-wide counts, sampled every 2 seconds after each scan. Count changes do not prove a phone was connected or disconnected. Leaving this tab stops monitoring.'},es:{title:'Monitoreo USB en vivo',start:'Iniciar monitoreo',stop:'Detener y borrar',idle:'Monitoreo detenido',busy:'Leyendo inventario…',error:'Inventario USB no disponible; reintentando',ok:'Registros USB visibles',baseline:'Recuento inicial',increase:'El recuento aumentó',decrease:'El recuento disminuyó',unchanged:'Sin cambios',notice:'Recuentos del equipo cada 2 segundos después de cada consulta. Los cambios no prueban la conexión o desconexión de un teléfono. Salir de esta pestaña detiene el monitoreo.'}};
let scanPending=false;
async function scanHost(){
  if(!isTauri()||scanPending)throw Error('native_unavailable');
  scanPending=true;
  try{return await invoke('usb_count',{authorized:true});}finally{scanPending=false;}
}
export default function LiveUsbMonitor({lang,onCapture,canCapture=false}) {
  const t=labels[lang], [state,setState]=useState({status:'idle',count:null,change:null}), ref=useRef(null);
  useEffect(()=>{
    let mounted=true;
    const monitor=createUsbMonitor({scan:scanHost,publish:value=>{if(mounted)setState(value);}});
    ref.current=monitor;
    return()=>{mounted=false;monitor.stop();ref.current=null;};
  },[]);
  return <><h3>{t.title}</h3><div className="actions"><button disabled={state.status!=='idle'} onClick={()=>ref.current?.start()}>{t.start}</button><button disabled={state.status==='idle'} onClick={()=>ref.current?.stop()}>{t.stop}</button><button disabled={!canCapture||state.status!=='ok'} onClick={()=>onCapture(state.count)}>{lang==='es'?'Registrar recuento en caso':'Record count in case'}</button></div><p role="status">{state.status==='ok'?`${t.ok}: ${state.count} · ${t[state.change]}`:t[state.status]}</p><p>{t.notice}</p></>;
}
