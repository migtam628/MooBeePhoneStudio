import {test} from 'node:test';
import assert from 'node:assert/strict';
import {parseService} from './androidService.mjs';
const fixture={schema:'moobee.android.service.v1',authorization_attested:true,device_modified:false,frp_status:'not_determined',status:'partial',metadata:{model:'SM-A135U'},apps:['com.example.app'],health:{schema:'moobee.android.health.v1',device_modified:false,frp_status:'not_determined',battery_status:'ok',battery:{level_percent:100,temperature_c:27.8,voltage_mv:4280,health_code:2,status_code:4},storage_status:'ok',storage:{total_bytes:22718427136,used_bytes:5956444160,available_bytes:16627765248}}};
const parse=r=>parseService(JSON.stringify(r));
test('actual health counters can be displayed',()=>{const r=parse(fixture);assert.equal(r.storage.total_bytes,22718427136);assert.equal(r.battery.level_percent,100);});
test('reject changed device or unauthorized claims',()=>{for(const r of [{...fixture,authorization_attested:false},{...fixture,device_modified:true},{...fixture,frp_status:'removed'},{...fixture,status:'device_changed_or_failed'}])assert.throws(()=>parse(r));});
test('reject malformed app inventory and storage counters',()=>{assert.throws(()=>parse({...fixture,apps:['x;command']}));assert.throws(()=>parse({...fixture,health:{...fixture.health,storage:{total_bytes:1,used_bytes:1,available_bytes:1}}}));});
test('optional battery details validate and remain distinct from health',()=>{const d={cycle_count:42,charge_counter_uah:3200000,usb_powered:false};assert.deepEqual(parse({...fixture,battery_detail:d}).batteryDetail,d);assert.throws(()=>parse({...fixture,battery_detail:{cycle_count:-1}}));assert.throws(()=>parse({...fixture,battery_detail:{health_percent:100}}));});

test('optional CPU and RAM metrics preserve validated aggregate values',()=>{
 const performance={cpu_abi:'arm64-v8a',ram_total_bytes:4096,ram_available_bytes:2048};
 assert.deepEqual(parse({...fixture,performance}).performance,performance);
 for(const bad of [{cpu_abi:'unknown'},{ram_available_bytes:1},{ram_total_bytes:4096,ram_available_bytes:4097},{serial:'secret'}])assert.throws(()=>parse({...fixture,performance:bad}));
});

test('version codes require exact ordinary inventory match',()=>{
 assert.deepEqual(parse({...fixture,app_versions:{'com.example.app':42}}).appVersions,{'com.example.app':42});
 for(const v of [{},{'com.other.app':1},{'com.example.app':-1}])assert.throws(()=>parse({...fixture,app_versions:v}));
});
