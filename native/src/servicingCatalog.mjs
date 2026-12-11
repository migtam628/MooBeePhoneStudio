// Fixed bilingual registry; no command execution, custom scripts, or path interpolation.
const entries = [
 ['connection-check','Connection check','Comprobar conexión','Check one already-authorized USB transport.','Comprueba un transporte USB ya autorizado.',false,''],
 ['server-start','Start local ADB server','Iniciar servidor ADB local','Host action; may start the local ADB service.','Acción local; puede iniciar el servicio ADB.',true,''],
 ['app-inventory','Ordinary app inventory','Inventario de aplicaciones','List third-party app IDs and reported version codes.','Lista identificadores de terceros y códigos de versión.',false,''],
 ['screenshot','Capture screenshot','Capturar pantalla','Owner-approved visible screen only; protected content remains protected.','Solo pantalla visible autorizada; se respetan protecciones.',true,' --output "$HOME/Downloads/moobee-screen.png"'],
 ['screen-record','Record screen (10 seconds)','Grabar pantalla (10 segundos)','Owner-approved normal screen; raw H.264, no protected-content override.','Pantalla normal autorizada; H.264 sin alterar protecciones.',true,' --output "$HOME/Downloads/moobee-screen.h264"'],
 ['export-download','Export one Download file','Exportar archivo de Descargas','Exact selected public Download filename, up to 32 MiB, no overwrite.','Archivo público seleccionado en Descargas, hasta 32 MiB, sin sobrescritura.',true,' --filename sample.txt --output "$HOME/Downloads/moobee-sample.txt"'],
 ['normal-reboot','Normal reboot','Reinicio normal','Interrupts active work; owner must unlock again normally. No other boot modes.','Interrumpe el trabajo; el propietario debe desbloquear normalmente. Sin otros modos.',true,''],
];
export const operations=Object.freeze(entries.map(([id,en,es,detailEn,detailEs,confirm,args])=>Object.freeze({id,en,es,detailEn,detailEs,confirm,args})));
export const commandFor=(id)=>{const item=operations.find(x=>x.id===id);if(!item)throw Error('operation');return `python3 adb_servicing.py ${item.id} --authorized-unlocked${item.confirm?' --confirm':''}${item.args}`;};
export const recoveryRoutes=Object.freeze([
 Object.freeze({id:'google',en:'Previously synced Google account',es:'Cuenta Google sincronizada anteriormente',url:'https://accounts.google.com/signin/recovery',help:'https://support.google.com/accounts/answer/7682439'}),
 Object.freeze({id:'samsung',en:'Samsung account recovery (separate from Google FRP)',es:'Recuperar cuenta Samsung (independiente de FRP Google)',url:'https://www.samsung.com/us/support/answer/ANS10001482/',help:'https://www.samsung.com/us/support/service/'}),
 Object.freeze({id:'managed',en:'Organization-managed device: contact authorized administrator',es:'Equipo de organización: contacte al administrador autorizado',url:'https://support.google.com/work/android/answer/14549362',help:'https://support.google.com/android/answer/9459346'}),
]);
