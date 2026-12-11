import {test} from 'node:test';
import assert from 'node:assert/strict';
import {inspectZip,modelHint,filterApps,exportService} from './serviceTools.mjs';
import {parseService} from './androidService.mjs';
function zip(name='file.txt',flags=0){const n=Buffer.from(name),local=Buffer.alloc(30+n.length),dir=Buffer.alloc(46+n.length),end=Buffer.alloc(22);local.writeUInt32LE(0x04034b50);local.writeUInt16LE(n.length,26);n.copy(local,30);dir.writeUInt32LE(0x02014b50);dir.writeUInt16LE(flags,8);dir.writeUInt16LE(n.length,28);n.copy(dir,46);end.writeUInt32LE(0x06054b50);end.writeUInt16LE(1,8);end.writeUInt16LE(1,10);end.writeUInt32LE(dir.length,12);end.writeUInt32LE(local.length,16);return new Blob([local,dir,end]);}
test('ZIP metadata and traversal warning',async()=>{assert.deepEqual(await inspectZip(zip()),{entries:1,compressed:0,expanded:0,encrypted:0,unsafe:0});const r=await inspectZip(zip('../file',1));assert.equal(r.unsafe,1);assert.equal(r.encrypted,1);});
test('invalid ZIP rejected',async()=>{await assert.rejects(inspectZip(new Blob([new Uint8Array(22)])));});
test('model hint is strict and unknown when absent',()=>{assert.equal(modelHint('SM-A135U','SM-A135U_stock.zip'),'match');assert.equal(modelHint('SM-A135U','SM-A135U1.zip'),'mismatch');assert.equal(modelHint('SM-A135U','stock.zip'),'unknown');});
test('filter is case insensitive and export round trips',()=>{assert.deepEqual(filterApps(['com.example.one','com.other.app'],'EXAMPLE'),['com.example.one']);const r={status:'partial',metadata:{model:'SM-A135U'},battery:null,storage:null,apps:['com.example.one']};assert.deepEqual(parseService(JSON.stringify(exportService(r,'live'))),r);});
test('optional battery detail survives diagnostic export',()=>{const r={status:'partial',metadata:{},battery:{level_percent:50,temperature_c:null,voltage_mv:null,health_code:null,status_code:null},storage:null,apps:null,batteryDetail:{usb_powered:true,cycle_count:30}};assert.deepEqual(parseService(JSON.stringify(exportService(r,'live'))),r);});

function apkZip(names){
 const locals=[],dirs=[];let off=0;
 for(const name of names){const n=Buffer.from(name),local=Buffer.alloc(30+n.length),dir=Buffer.alloc(46+n.length);local.writeUInt32LE(0x04034b50);local.writeUInt16LE(n.length,26);n.copy(local,30);dir.writeUInt32LE(0x02014b50);dir.writeUInt16LE(n.length,28);dir.writeUInt32LE(off,42);n.copy(dir,46);locals.push(local);dirs.push(dir);off+=local.length;}
 const end=Buffer.alloc(22);end.writeUInt32LE(0x06054b50);end.writeUInt16LE(names.length,8);end.writeUInt16LE(names.length,10);end.writeUInt32LE(dirs.reduce((n,b)=>n+b.length,0),12);end.writeUInt32LE(off,16);return new Blob([...locals,...dirs,end]);
}
test('APK directory review distinguishes declared signature metadata from verification',async()=>{
 const r=await inspectZip(apkZip(['AndroidManifest.xml','classes.dex','classes2.dex','lib/arm64-v8a/libtest.so','META-INF/TEST.RSA']),true);
 assert.equal(r.dexEntries,2);assert.deepEqual(r.nativeAbis,['arm64-v8a']);assert.equal(r.v1SignatureMetadata,1);assert.equal(r.signatureStatus,'not_verified');
});
test('APK review rejects duplicate manifests, missing manifests and unsafe paths',async()=>{
 for(const names of [['classes.dex'],['AndroidManifest.xml','AndroidManifest.xml'],['AndroidManifest.xml','../bad']])await assert.rejects(inspectZip(apkZip(names),true));
});
