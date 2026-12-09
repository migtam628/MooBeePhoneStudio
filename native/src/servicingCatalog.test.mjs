import {test} from 'node:test';
import assert from 'node:assert/strict';
import {operations,commandFor,recoveryRoutes} from './servicingCatalog.mjs';
test('fixed bilingual catalog and confirmation on impact operations',()=>{
 assert.equal(new Set(operations.map(x=>x.id)).size,7);
 for(const x of operations){assert.ok(x.en&&x.es&&x.detailEn&&x.detailEs);assert.ok(commandFor(x.id).includes('--authorized-unlocked'));assert.equal(commandFor(x.id).includes('--confirm'),x.confirm);}
 for(const id of ['shell','custom','reset','disable','frp'])assert.throws(()=>commandFor(id));
});
test('official recovery routes use fixed HTTPS OEM links',()=>{
 assert.deepEqual(recoveryRoutes.map(x=>x.id),['google','samsung','managed']);
 for(const route of recoveryRoutes)for(const v of [route.url,route.help]){const u=new URL(v);assert.equal(u.protocol,'https:');assert.ok(['accounts.google.com','support.google.com','www.samsung.com'].includes(u.hostname));assert.equal(u.search,'');}
});
