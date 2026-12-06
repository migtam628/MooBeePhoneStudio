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
