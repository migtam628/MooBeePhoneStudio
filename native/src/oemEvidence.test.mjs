import {test} from 'node:test';
import assert from 'node:assert/strict';
import {reviewOemEvidence,createSupportHandoff} from './oemEvidence.mjs';
const device={model:'SM-A135U',region:'XAA',build:'A135UABC'},digest='a'.repeat(64);
const input={observed:device,reference:device,localDigest:digest,referenceDigest:digest,sourceReviewed:true,rollbackReviewed:true};
test('documented firmware reference review never authorizes installation',()=>{
 const r=reviewOemEvidence(input);assert.equal(r.status,'documented_review_only');assert.equal(r.publisherAuthenticated,false);assert.equal(r.installationAuthorized,false);
});
test('firmware mismatch always stops, missing evidence remains unknown',()=>{
 for(const patch of [{reference:{...device,model:'SM-A135U1'}},{reference:{...device,region:'ATT'}},{referenceDigest:'b'.repeat(64)}])assert.equal(reviewOemEvidence({...input,...patch}).status,'stop_mismatch');
 for(const patch of [{referenceDigest:''},{sourceReviewed:false},{rollbackReviewed:false},{reference:{...device,build:'other'}}])assert.equal(reviewOemEvidence({...input,...patch}).status,'review_required');
 assert.equal(reviewOemEvidence({...input,localDigest:'invalid'}).digest,'unknown');
});
const handoff={authorized:true,route:'samsung',proofAvailable:true,ownerParticipating:true,model:'SM-A135U',observedScreen:'verification_observed'};
test('support handoff contains only fixed noncredential fields and no recovery claim',()=>{
 const r=createSupportHandoff({...handoff,password:'secret',serial:'secret',otp:'secret'});
 assert.equal(r.status,'support_handoff_prepared');assert.equal(r.recovery_verified,false);assert.equal(r.frp_status,'not_determined');assert.equal(r.device_modified,false);assert.ok(!JSON.stringify(r).includes('secret'));
});
test('handoff requires authorization, supported route, owner and valid model/observation',()=>{
 for(const patch of [{authorized:false},{ownerParticipating:false},{route:'unknown'},{model:'invalid'},{observedScreen:'removed'}])assert.throws(()=>createSupportHandoff({...handoff,...patch}));
 assert.equal(createSupportHandoff({...handoff,proofAvailable:false}).proof_available,false);
});
