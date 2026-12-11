import {test} from 'node:test';
import assert from 'node:assert/strict';
import {reviewSignature} from './report.mjs';
const sample={status:'Valid',signer:'CN=Example',certificate_sha256:'a'.repeat(64),reference_match:true,installed:false,oem_identity_verified:false};
test('independent reference overrides reported match',()=>{
 assert.deepEqual(reviewSignature(JSON.stringify(sample),'A'.repeat(64)),{status:'Valid',referenceMatch:true});
 assert.equal(reviewSignature(JSON.stringify(sample),'b'.repeat(64)).referenceMatch,false);
 assert.equal(reviewSignature(JSON.stringify({...sample,reference_match:false}),'a'.repeat(64)).referenceMatch,true);
});
test('unverified or unsigned cannot match',()=>{
 assert.equal(reviewSignature(JSON.stringify({...sample,status:'Unverified',certificate_sha256:null}),'a'.repeat(64)).referenceMatch,false);
 assert.throws(()=>reviewSignature(JSON.stringify({...sample,status:'NotTrusted'}),'a'.repeat(64)));
});
test('reject install or identity claims and malformed references',()=>{
 for(const patch of [{installed:true},{oem_identity_verified:true},{extra:'private'},{signer:[]}]) assert.throws(()=>reviewSignature(JSON.stringify({...sample,...patch}),'a'.repeat(64)));
 assert.throws(()=>reviewSignature(JSON.stringify(sample),'bad'));
});
