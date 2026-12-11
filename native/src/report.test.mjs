import {test} from 'node:test';
import assert from 'node:assert/strict';
import {review} from './report.mjs';
const sample={authorization_attested:true,frp_status:'not_determined',frp_removed:false,device_modified:false,usb_status:'ok',adb_status:'ok',usb:[{vid:'18d1',pid:'d001',descriptor_vendor:'Samsung'}],adb:[{state:'sideload',id:'private'}]};
test('coarse report',()=>assert.deepEqual(review(JSON.stringify(sample)),{usbCount:1,adbCount:1,usbStatus:'ok',adbStatus:'ok',states:['sideload']}));
test('reject removal claim',()=>assert.throws(()=>review(JSON.stringify({...sample,frp_removed:true}))));
test('reject contradiction',()=>assert.throws(()=>review(JSON.stringify({...sample,usb_status:'missing'}))));
test('reject size',()=>assert.throws(()=>review(' '.repeat(1048577))));

test('coarse monitoring evidence only',()=>{
 const r=review(JSON.stringify({...sample,monitoring:{native_available:true,event_batches:2,poll_requests:0,serial:'private'}}));
 assert.deepEqual(r.monitoring,{nativeAvailable:true,eventBatches:2,pollRequests:0});
 assert.ok(!JSON.stringify(r).includes('private'));
});
test('reject malformed monitoring counters',()=>{
 for(const m of [null,[],{native_available:'true',event_batches:1,poll_requests:0},{native_available:true,event_batches:-1,poll_requests:0},{native_available:true,event_batches:1.5,poll_requests:0},{native_available:true,event_batches:0,poll_requests:9007199254740992}]) assert.throws(()=>review(JSON.stringify({...sample,monitoring:m})));
});

import {reviewEventProbe} from './report.mjs';
const probe={registration:true,device_identity_verified:false,inventory_polling:false,disconnect_event:true,reconnect_event:true};
test('reported isolated IOKit evidence',()=>assert.deepEqual(reviewEventProbe(JSON.stringify(probe)),{registration:true,disconnectEvent:true,reconnectEvent:true,deviceIdentityVerified:false}));
test('reject identity, polling, extra private fields and malformed probes',()=>{
 for(const x of [{...probe,device_identity_verified:true},{...probe,inventory_polling:true},{...probe,serial:'private'},{...probe,reconnect_event:'true'},null,[]]) assert.throws(()=>reviewEventProbe(JSON.stringify(x)));
});
test('failed registration is not event proof',()=>assert.deepEqual(reviewEventProbe('{"registration":false}'),{registration:false,disconnectEvent:false,reconnectEvent:false,deviceIdentityVerified:false}));

import {reviewPackage} from './report.mjs';
const pkg={sha256:'a'.repeat(64),bytes:17,reference_match:true,installed:false,oem_identity_verified:false};
test('package report exposes only digest evidence',()=>assert.deepEqual(reviewPackage(JSON.stringify(pkg)),{sha256:pkg.sha256,bytes:17,referenceMatch:true}));
test('reject package trust claims, private fields and malformed digests',()=>{
 for(const x of [{...pkg,installed:true},{...pkg,oem_identity_verified:true},{...pkg,path:'private'},{...pkg,sha256:'bad'},{...pkg,bytes:-1},{...pkg,reference_match:'true'}]) assert.throws(()=>reviewPackage(JSON.stringify(x)));
});
