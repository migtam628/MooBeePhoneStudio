import {test} from 'node:test';
import assert from 'node:assert/strict';
import {compareLocalFiles,inspectLocalPng,MAX_COMPARE_BYTES} from './localMedia.mjs';
const blob=x=>new Blob([x]);
test('exact same-size bytes match; different bytes or lengths do not',async()=>{
 assert.deepEqual(await compareLocalFiles(blob('abc'),blob('abc')),{first_bytes:3,second_bytes:3,match:true,compared_bytes:3,device_transfer_verified:false});
 assert.equal((await compareLocalFiles(blob('abc'),blob('abd'))).match,false);
 assert.equal((await compareLocalFiles(blob('abc'),blob('abcd'))).compared_bytes,0);
 assert.equal((await compareLocalFiles(blob(''),blob(''))).match,true);
});
test('comparison reads bounded chunks and stops on cancellation',async()=>{
 const data=blob(new Uint8Array(2*1024*1024+1));let reads=0;
 const wrapped={size:data.size,slice(a,b){assert.ok(b-a<=1024*1024);reads++;return data.slice(a,b);}};
 const r=await compareLocalFiles(wrapped,wrapped);assert.equal(r.match,true);assert.equal(reads,6);
 reads=0;await assert.rejects(compareLocalFiles(wrapped,wrapped,{cancelled:()=>reads>0}),/cancelled/);assert.equal(reads,1);
});
test('oversize and short reads fail closed',async()=>{
 await assert.rejects(compareLocalFiles({size:MAX_COMPARE_BYTES+1,slice(){throw Error('unexpected');}},blob('x')),/invalid_file/);
 await assert.rejects(compareLocalFiles({size:3,slice:()=>blob('x')},blob('abc')),/file_changed/);
});
const png=Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aX1sAAAAASUVORK5CYII=','base64');
test('PNG header inspection reports dimensions but does not claim decoding or capture',async()=>{
 const r=await inspectLocalPng(blob(png));assert.equal(r.width,1);assert.equal(r.height,1);assert.equal(r.header_checked,true);assert.equal(r.image_decoded,false);assert.equal(r.device_capture_verified,false);
});
test('invalid PNG signature, header CRC, dimensions and cancellation rejected',async()=>{
 for(const offset of [0,16,29]){const copy=Buffer.from(png);copy[offset]^=255;await assert.rejects(inspectLocalPng(blob(copy)),/invalid_png/);}
 await assert.rejects(inspectLocalPng(blob('invalid')),/invalid_png/);
 await assert.rejects(inspectLocalPng(blob(png),{cancelled:()=>true}),/cancelled/);
});
