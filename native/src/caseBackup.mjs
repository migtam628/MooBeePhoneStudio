import {categories,openCase,appendSnapshot,closeCase,exportCases} from './serviceCases.mjs';
const MAX=2*1024*1024, ITER=310000, enc=new TextEncoder(),dec=new TextDecoder('utf-8',{fatal:true});
const hex=b=>Array.from(b,x=>x.toString(16).padStart(2,'0')).join('');
function unhex(s,n){if(typeof s!=='string'||s.length!==n*2||!/^[a-f0-9]+$/.test(s))throw Error('invalid_backup');return Uint8Array.from(s.match(/../g),x=>parseInt(x,16));}
function guard(auth,pass){if(auth!==true||typeof pass!=='string'||pass.length<12||pass.length>256)throw Error('authorization_or_passphrase');}
async function key(pass,salt,c){const material=await c.subtle.importKey('raw',enc.encode(pass),'PBKDF2',false,['deriveKey']);return c.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt,iterations:ITER},material,{name:'AES-GCM',length:256},false,['encrypt','decrypt']);}
const aad=enc.encode('moobee.case.backup.v1');
export function validateCases(value){
 if(!value||value.schema!=='moobee.service.cases.v1'||value.storage!=='session_only'||value.authorization_attested!==true||value.device_identity_verified!==false||value.recovery_verified!==false||value.device_modified!==false||!Array.isArray(value.cases)||value.cases.length>20)throw Error('invalid_backup');
 let rows=[];
 for(const r of value.cases){if(!r||r.id!==rows.length+1||!categories.includes(r.category)||!['open','closed'].includes(r.status)||!Array.isArray(r.history)||r.history.length>100)throw Error('invalid_backup');rows=openCase(rows,r.category,true);for(const h of r.history){const date=new Date(h.recorded_utc);if(!Number.isFinite(date.getTime())||date.toISOString()!==h.recorded_utc)throw Error('invalid_backup');rows=appendSnapshot(rows,h,true,date);}if(r.status==='closed')rows=closeCase(rows,true);}
 return rows;
}
export async function encryptCases(rows,auth,pass,c=globalThis.crypto){guard(auth,pass);const canonical=exportCases(validateCases(exportCases(rows,auth)),auth),bytes=enc.encode(JSON.stringify(canonical));if(bytes.length>MAX)throw Error('invalid_backup');const salt=c.getRandomValues(new Uint8Array(16)),iv=c.getRandomValues(new Uint8Array(12));const ciphertext=await c.subtle.encrypt({name:'AES-GCM',iv,additionalData:aad},await key(pass,salt,c),bytes);return JSON.stringify({schema:'moobee.case.backup.v1',salt:hex(salt),iv:hex(iv),ciphertext:hex(new Uint8Array(ciphertext))});}
export async function decryptCases(raw,auth,pass,c=globalThis.crypto){guard(auth,pass);if(typeof raw!=='string'||raw.length>2*MAX+1024)throw Error('invalid_backup');const b=JSON.parse(raw);if(b?.schema!=='moobee.case.backup.v1'||typeof b.ciphertext!=='string'||b.ciphertext.length<32||b.ciphertext.length%2||b.ciphertext.length>2*(MAX+16))throw Error('invalid_backup');const salt=unhex(b.salt,16),iv=unhex(b.iv,12),cipher=unhex(b.ciphertext,b.ciphertext.length/2);const bytes=await c.subtle.decrypt({name:'AES-GCM',iv,additionalData:aad},await key(pass,salt,c),cipher);return validateCases(JSON.parse(dec.decode(bytes)));}

// A saved backup must correspond to the current authorized session snapshot.
export function backupStillCurrent(startRows,currentRows,authorized){return authorized===true&&startRows===currentRows;}
