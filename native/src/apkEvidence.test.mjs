import {test} from 'node:test';
import assert from 'node:assert/strict';
import {parseApkEvidence,assessApkEvidence} from './apkEvidence.mjs';
const sha='a'.repeat(64),signer='b'.repeat(64);
const fixture={schema:'moobee.apk.sdk.v1',sha256:sha,bytes:120,signature:'verified_by_sdk',manifest:{application_id:'com.example.demo',version_code:2,version_name:'2',min_sdk:24},signer_sha256:[signer],reference_match:null,publisher_authenticated:false,device_modified:false};
const parse=x=>parseApkEvidence(JSON.stringify(x));
test('matching imported evidence never authenticates publisher or authorizes installation',()=>{
 const r=assessApkEvidence({sha256:sha,bytes:120},parse(fixture),signer);
 assert.deepEqual(r,{sameBytes:true,signerMatch:true,reportedSignature:'verified_by_sdk',publisherAuthenticated:false,installationAuthorized:false});
});
test('digest and size mismatch hide imported signature verdict',()=>{
 for(const local of [{sha256:'c'.repeat(64),bytes:120},{sha256:sha,bytes:121}])assert.deepEqual(assessApkEvidence(local,parse(fixture),signer),{sameBytes:false,signerMatch:null,reportedSignature:null,publisherAuthenticated:false,installationAuthorized:false});
});
test('reject malformed or inconsistent SDK evidence',()=>{
 for(const patch of [{publisher_authenticated:true},{device_modified:true},{bytes:0},{signer_sha256:[]},{signature:'not_verified'},{signer_sha256:[signer,signer]},{manifest:{...fixture.manifest,application_id:'x;bad'}},{manifest:{...fixture.manifest,min_sdk:-1}}])assert.throws(()=>parse({...fixture,...patch}));
});
test('independent single-signer reference fails closed with multiple signers',()=>{
 const report=parse({...fixture,signer_sha256:[signer,'c'.repeat(64)]});
 assert.equal(assessApkEvidence({sha256:sha,bytes:120},report,signer).signerMatch,false);
 assert.throws(()=>assessApkEvidence({sha256:sha,bytes:120},report,'bad'));
});
