import {test} from 'node:test';
import assert from 'node:assert/strict';
import {requestCancellation} from './serviceLifecycle.mjs';
const delay=async()=>{};
test('early cancellation retries until matching job is registered',async()=>{let calls=0;assert.equal(await requestCancellation(async()=>++calls===3,()=>true,{delay}),'acknowledged');assert.equal(calls,3);});
test('settled job prevents more cancellation IPC',async()=>{let pending=true,calls=0;assert.equal(await requestCancellation(async()=>{calls++;pending=false;return false;},()=>pending,{delay}),'settled');assert.equal(calls,1);});
test('retry bound and IPC errors are explicit',async()=>{let calls=0;assert.equal(await requestCancellation(async()=>{calls++;return false;},()=>true,{delay,attempts:3}),'unavailable');assert.equal(calls,3);assert.equal(await requestCancellation(async()=>{throw Error();},()=>true,{delay}),'unavailable');});
