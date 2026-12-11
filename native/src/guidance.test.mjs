import {test} from 'node:test';
import assert from 'node:assert/strict';
import {resources,driverResources,recoveryResources,hostFacts} from './guidance.mjs';
test('Windows OEM driver links, macOS no Windows driver',()=>{
  assert.ok(driverResources('windows').some(x=>x.key==='samsungDriver'));
  assert.ok(!driverResources('macos').some(x=>x.key==='samsungDriver'));
});
test('official HTTPS only',()=>{
  const domains=['accounts.google.com','support.google.com','developer.android.com','developer.samsung.com','www.samsung.com','en-us.support.motorola.com','www.mi.com','www.oneplus.com'];
  for(const x of resources){const u=new URL(x.url);assert.equal(u.protocol,'https:');assert.ok(domains.includes(u.hostname));}
  assert.equal(recoveryResources().length,8);
  assert.ok(!recoveryResources().some(x=>x.key==='samsungDriver'));
  assert.ok(recoveryResources().some(x=>x.key==='enterprise'));
});
test('validate fixed host facts',()=>{
  assert.deepEqual(hostFacts(['macos','aarch64','64','debug']),{os:'macos',arch:'aarch64',bits:'64',profile:'debug'});
  assert.throws(()=>hostFacts(['macos','private path','64','debug']));
  assert.throws(()=>hostFacts(['macos','aarch64','private','release']));
  assert.throws(()=>hostFacts(['macos','aarch64','64','unknown']));
});
