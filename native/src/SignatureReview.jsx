import React,{useRef,useState} from 'react';
import {reviewSignature} from './report.mjs';

export default function SignatureReview({lang}){
 const es=lang==='es', [raw,R]=useState(null), [expected,E]=useState(''), [error,X]=useState(false);
 const generation=useRef(0);
 async function load(e){const f=e.target.files[0];e.target.value='';const id=++generation.current;R(null);X(false);if(!f)return;try{if(f.size>1048576)throw Error();const s=await f.text();if(id===generation.current)R(s);}catch{if(id===generation.current)X(true);}}
 let result=null, invalid=false;
 if(raw!==null&&expected.trim()){try{result=reviewSignature(raw,expected);}catch{invalid=true;}}
 return <div><h3>{es?'Evidencia de firma OEM':'OEM signature evidence'}</h3><label>{es?'Seleccione el informe Authenticode':'Select Authenticode report'}<input type="file" accept=".json,application/json" onChange={load}/></label><label>{es?'Huella SHA-256 independiente del certificado':'Independent certificate SHA-256 reference'}<input value={expected} maxLength={64} onChange={e=>E(e.target.value)} /></label><button onClick={()=>{++generation.current;R(null);E('');X(false);}}>{es?'Borrar':'Clear'}</button><p role="status">{error||invalid?(es?'Informe o referencia inválidos':'Invalid report or reference'):result?`${result.status} · ${result.referenceMatch?(es?'Coincidencia de referencia':'Reference match'):(es?'Sin coincidencia de referencia':'No reference match')}`:es?'Seleccione un informe y una referencia independiente.':'Select a report and an independent reference.'}</p><p>{es?'Evidencia importada; no es una verificación de firma nueva ni confirma identidad OEM.':'Imported evidence; not a fresh signature inspection or proof of OEM identity.'}</p></div>;
}
