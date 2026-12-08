import {encryptCases,decryptCases} from './caseBackup.mjs';
export const VAULT_KEY='moobee.cases.encrypted.v1';
const MAX=4195328;
function requireAuth(auth){if(auth!==true)throw Error('authorization_required');}
export function vaultStatus(storage){const raw=storage.getItem(VAULT_KEY);return raw===null?'empty':'present';}
export async function saveVault(storage,rows,pass,current,{replace=false,crypto=globalThis.crypto}={}){
 const initial=current();requireAuth(initial.authorized);
 if(initial.rows!==rows||!rows.length)throw Error('session_changed');
 const before=storage.getItem(VAULT_KEY);
 if(before!==null&&!replace)throw Error('vault_exists');
 const encrypted=await encryptCases(rows,true,pass,crypto);
 const latest=current();requireAuth(latest.authorized);
 if(latest.rows!==rows||storage.getItem(VAULT_KEY)!==before)throw Error('session_changed');
 if(encrypted.length>MAX)throw Error('vault_too_large');
 storage.setItem(VAULT_KEY,encrypted);
}
export async function restoreVault(storage,pass,current,crypto=globalThis.crypto){
 const initial=current();requireAuth(initial.authorized);if(initial.rows.length)throw Error('session_not_empty');
 const raw=storage.getItem(VAULT_KEY);if(raw===null||raw.length>MAX)throw Error('invalid_backup');
 const rows=await decryptCases(raw,true,pass,crypto);
 const latest=current();requireAuth(latest.authorized);
 if(latest.rows!==initial.rows||latest.rows.length||storage.getItem(VAULT_KEY)!==raw)throw Error('session_changed');
 return rows;
}
export function deleteVault(storage,authorized,confirmed){requireAuth(authorized);if(confirmed!==true)throw Error('confirmation_required');storage.removeItem(VAULT_KEY);}
