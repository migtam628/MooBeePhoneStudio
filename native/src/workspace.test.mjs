import {test} from 'node:test';
import assert from 'node:assert/strict';
import {webcrypto} from 'node:crypto';
import {pages,reviewEvidence,digestPackage,compareDigest,MAX_PACKAGE_BYTES} from './workspace.mjs';
test('one home and one entry per native tool',()=>assert.equal(new Set(pages).size,7));
test('diagnostic report uses existing validation',()=>{const r={authorization_attested:true,frp_status:'not_determined',frp_removed:false,device_modified:false,usb_status:'ok',usb:[{}],adb_status:'ok',adb:[]};assert.equal(reviewEvidence(JSON.stringify(r)).data.usbCount,1);assert.throws(()=>reviewEvidence(JSON.stringify({...r,device_modified:true})));});
test('hardware reports share one importer without claims',()=>{const r={schema:'moobee.hardware.inventory.v1',authorization_attested:true,device_identity_verified:false,device_modified:false,recovery_verified:false,frp_status:'not_determined',usb:{status:'ok',count:1},portable:{status:'label_hints',count:0,mtp_session_verified:false,device_access_verified:false}};assert.equal(reviewEvidence(JSON.stringify(r)).kind,'hardware');assert.throws(()=>reviewEvidence(JSON.stringify({...r,recovery_verified:true})));});
test('known SHA256 and exact digest comparison',async()=>{const hash=await digestPackage(new Blob(['abc']),webcrypto);assert.equal(hash,'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad');assert.equal(compareDigest(hash,hash.toUpperCase()),true);assert.equal(compareDigest(hash,'0'.repeat(64)),false);assert.throws(()=>compareDigest(hash,'abc'));});
test('oversize file never read',async()=>{let read=false;await assert.rejects(digestPackage({size:MAX_PACKAGE_BYTES+1,arrayBuffer(){read=true;}},webcrypto));assert.equal(read,false);});
