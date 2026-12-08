import {test} from 'node:test';
import assert from 'node:assert/strict';
import {webcrypto} from 'node:crypto';
import {encryptCases,decryptCases,validateCases,backupStillCurrent} from './caseBackup.mjs';
import {openCase,appendSnapshot,hostSnapshot,exportCases} from './serviceCases.mjs';
const pass='a long test passphrase',rows=appendSnapshot(openCase([],'diagnostic',true),hostSnapshot(1),true,new Date('2026-01-01T00:00:00Z'));
test('encrypted case backup roundtrip',async()=>{const x=await encryptCases(rows,true,pass,webcrypto),y=await encryptCases(rows,true,pass,webcrypto);assert.notEqual(x,y);assert(!x.includes('diagnostic'));assert.deepEqual(await decryptCases(x,true,pass,webcrypto),rows);});
test('wrong password, tampering and lack of authorization rejected',async()=>{const raw=await encryptCases(rows,true,pass,webcrypto);await assert.rejects(decryptCases(raw,true,'wrong passphrase',webcrypto));const b=JSON.parse(raw);b.ciphertext=(b.ciphertext[0]==='a'?'b':'a')+b.ciphertext.slice(1);await assert.rejects(decryptCases(JSON.stringify(b),true,pass,webcrypto));await assert.rejects(decryptCases(raw,false,pass,webcrypto));});
test('invalid case evidence rejected',()=>{const r=exportCases(rows,true);r.cases[0].history[0].adb=2;assert.throws(()=>validateCases(r));});

test('backup completion rejects changed or revoked session',()=>{assert.equal(backupStillCurrent(rows,rows,true),true);assert.equal(backupStillCurrent(rows,[...rows],true),false);assert.equal(backupStillCurrent(rows,rows,false),false);});
