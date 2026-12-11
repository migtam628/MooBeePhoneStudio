import {compareFirmwareReferences} from './deviceManagement.mjs';
const sha=v=>typeof v==='string'&&/^[a-f0-9]{64}$/i.test(v.trim())?v.trim().toLowerCase():null;
export function reviewOemEvidence({observed,reference,localDigest,referenceDigest,sourceReviewed,rollbackReviewed}={}){
 const comparison=compareFirmwareReferences(observed,reference);
 const a=sha(localDigest),b=sha(referenceDigest);
 const digest=!a||!b?'unknown':a===b?'match':'different';
 const status=comparison.status==='stop_mismatch'||digest==='different'?'stop_mismatch':
 comparison.status==='reference_match_only'&&digest==='match'&&sourceReviewed===true&&rollbackReviewed===true?'documented_review_only':'review_required';
 return {fields:comparison.fields,digest,status,sourceReviewAttested:sourceReviewed===true,rollbackReviewAttested:rollbackReviewed===true,publisherAuthenticated:false,installationAuthorized:false};
}
export const handoffRoutes=Object.freeze(['google','samsung','managed']);
export function createSupportHandoff({authorized,route,proofAvailable,ownerParticipating,model,observedScreen}={}){
 if(authorized!==true||ownerParticipating!==true||!handoffRoutes.includes(route))throw Error('authorization_or_route');
 if(typeof model!=='string'||!/^SM-[A-Z0-9]{3,12}$/i.test(model.trim()))throw Error('model');
 if(!['verification_observed','normal_unlocked','unknown'].includes(observedScreen))throw Error('screen_observation');
 return {schema:'moobee.official.support.handoff.v1',model:model.trim().toUpperCase(),route,proof_available:proofAvailable===true,owner_participating:true,observed_screen:observedScreen,status:'support_handoff_prepared',recovery_verified:false,frp_status:'not_determined',device_modified:false};
}
