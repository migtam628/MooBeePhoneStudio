import {test} from 'node:test';
import assert from 'node:assert/strict';
import {compareFirmwareReferences,compareOrdinaryAppDetails} from './deviceManagement.mjs';
test('matching OEM references never authorize installation',()=>{
 const a={model:'SM-A135U',region:'XAA',build:'A135UABC'};
 assert.deepEqual(compareFirmwareReferences(a,a),{fields:{model:'match',region:'match',build:'match'},status:'reference_match_only',installationAuthorized:false});
 assert.equal(compareFirmwareReferences(a,{...a,model:'SM-A135U1'}).status,'stop_mismatch');
 assert.equal(compareFirmwareReferences(a,{...a,region:'ATT'}).status,'stop_mismatch');
 assert.equal(compareFirmwareReferences(a,{...a,build:'A135UDEF'}).status,'review_required');
 assert.equal(compareFirmwareReferences(a,{...a,region:'unknown'}).fields.region,'unknown');
 assert.equal(compareFirmwareReferences({},{}).status,'review_required');
});
test('ordinary app details distinguish missing evidence from zero changes',()=>{
 const a={metadata:{model:'SM-A135U',manufacturer:'samsung'},apps:['com.example.a'],appVersions:{'com.example.a':2},disabledApps:['com.example.a']};
 const b={...a,appVersions:{'com.example.a':1},disabledApps:[]};
 assert.deepEqual(compareOrdinaryAppDetails(a,b),{versionChanges:[{package:'com.example.a',before:1,after:2}],disabledChanges:[{package:'com.example.a',reportedDisabled:true}]});
 assert.deepEqual(compareOrdinaryAppDetails(a,a),{versionChanges:[],disabledChanges:[]});
 assert.deepEqual(compareOrdinaryAppDetails(a,{...b,appVersions:undefined,disabledApps:undefined}),{versionChanges:null,disabledChanges:null});
 assert.throws(()=>compareOrdinaryAppDetails(a,{...b,metadata:{...b.metadata,model:'SM-A135U1'}}));
});
