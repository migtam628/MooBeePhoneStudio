import {test} from 'node:test';
import assert from 'node:assert/strict';
import {parseUsbGroups,storageBreakdown,compareOemModel,compareAppReports} from './competitiveDiagnostics.mjs';
test('USB groups preserve VID PID and class without identity',()=>{assert.deepEqual(parseUsbGroups([[0x04e8,0xd001,0,2]]),[{vid:'04e8',pid:'d001',classCode:'00',count:2}]);assert.deepEqual(parseUsbGroups([]),[]);});
test('USB groups reject invalid counts duplicates and total cap',()=>{for(const rows of [[[1,2,256,1]],[[1,2,0,0]],[[1,2,0,1],[1,2,0,2]],[[1,2,0,4096],[2,2,0,1]]])assert.throws(()=>parseUsbGroups(rows));});
test('storage preserves difference rather than calling it used',()=>{assert.deepEqual(storageBreakdown({total_bytes:100,used_bytes:25,available_bytes:70}),{usedPercent:25,availablePercent:70,otherBytes:5});assert.equal(storageBreakdown(null),null);assert.throws(()=>storageBreakdown({total_bytes:100,used_bytes:90,available_bytes:20}));});
test('OEM model reference never treats near matches as exact',()=>{assert.equal(compareOemModel('SM-A135U',' sm-a135u '),'match');assert.equal(compareOemModel('SM-A135U','SM-A135U1'),'mismatch');assert.equal(compareOemModel('SM-A135U',''),'unknown');});
test('app report diff requires matching model and manufacturer and known inventories',()=>{const a={metadata:{model:'SM-A135U',manufacturer:'samsung'},apps:['com.example.new','com.example.same','com.example.new']};const b={metadata:a.metadata,apps:['com.example.old','com.example.same']};assert.deepEqual(compareAppReports(a,b),{added:['com.example.new'],removed:['com.example.old']});assert.throws(()=>compareAppReports(a,{...b,metadata:{...b.metadata,model:'SM-A135U1'}}));assert.throws(()=>compareAppReports(a,{...b,apps:null}));});

import {parseUsbInterfaces} from './competitiveDiagnostics.mjs';
test('cached interface groups are bounded and distinct',()=>{
 const row=[0x04e8,0x6860,6,1,1,1];assert.equal(parseUsbInterfaces([row])[0].codes,'06/01/01');
 for(const rows of [[row,row],[[0x04e8,0x6860,256,1,1,1]],[[1,2,3,4,5,0]]])assert.throws(()=>parseUsbInterfaces(rows));
});
