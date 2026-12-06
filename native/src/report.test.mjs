import {test} from 'node:test';
import assert from 'node:assert/strict';
import {review} from './report.mjs';
const sample={authorization_attested:true,frp_status:'not_determined',frp_removed:false,device_modified:false,usb_status:'ok',adb_status:'ok',usb:[{vid:'18d1',pid:'d001',descriptor_vendor:'Samsung'}],adb:[{state:'sideload',id:'private'}]};
test('coarse report',()=>assert.deepEqual(review(JSON.stringify(sample)),{usbCount:1,adbCount:1,usbStatus:'ok',adbStatus:'ok',states:['sideload']}));
test('reject removal claim',()=>assert.throws(()=>review(JSON.stringify({...sample,frp_removed:true}))));
test('reject contradiction',()=>assert.throws(()=>review(JSON.stringify({...sample,usb_status:'missing'}))));
test('reject size',()=>assert.throws(()=>review(' '.repeat(1048577))));
