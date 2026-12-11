import {test} from 'node:test';
import assert from 'node:assert/strict';
import {reviewHardware} from './hardwareReport.mjs';
const fixture=()=>({schema:'moobee.hardware.inventory.v1',authorization_attested:true,device_identity_verified:false,device_modified:false,recovery_verified:false,frp_status:'not_determined',observed_screen:'unknown',usb:{status:'ok',count:1},portable:{status:'label_hints',count:0,mtp_session_verified:false,device_access_verified:false},android:{status:'not_requested',connection:'unknown'}});
const review=r=>reviewHardware(JSON.stringify(r));
test('v020 report remains importable',()=>assert.deepEqual(review(fixture()),{usb:1,portable:0,imaging:null}));
test('new aggregate requires reported normal authorized connection',()=>{const r=fixture();r.interfaces={status:'host_metadata',imaging_class_count:1,mtp_capability_verified:false,device_access_verified:false};assert.throws(()=>review(r));r.observed_screen='normal_unlocked';r.android={status:'ok',connection:'authorized_normal_connection'};assert.equal(review(r).imaging,1);});
test('reject overstated recovery or MTP claims and invalid counts',()=>{for(const mutate of [r=>r.recovery_verified=true,r=>r.portable.mtp_session_verified=true,r=>r.usb.count=-1,r=>r.portable.count='0']){const r=fixture();mutate(r);assert.throws(()=>review(r));}});
