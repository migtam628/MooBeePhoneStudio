// Integrity only. Hash user-selected local bytes; never extract or execute.
import {inspectTar} from './tarReview.mjs';
const CHUNK=1024*1024;
const hex=bytes=>Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');
export async function md5Trailer(file,cancelled=()=>false){
 const {trailerOffset:offset}=await inspectTar(file,{details:true,cancelled});
 if(offset===null)return null;
 if(cancelled())throw Error('cancelled');
 const tail=new Uint8Array(await file.slice(offset).arrayBuffer());
 if(cancelled())throw Error('cancelled');
 if(tail.length!==file.size-offset)throw Error('file_changed');
 const text=new TextDecoder('utf-8',{fatal:true}).decode(tail);
 const match=/^([a-fA-F0-9]{32})(?:[ \t]+[^\x00-\x1f\x7f\ufffd]{1,255})?\r?\n?$/.exec(text);
 if(!match||match[0].length!==text.length)throw Error('invalid_trailer');
 return {offset,expected:match[1].toLowerCase(),tail};
}
export async function streamIntegrity(file,{createSHA256,createMD5,tar=false,expected='',cancelled=()=>false,progress=()=>{}}){
 if(!file||!Number.isSafeInteger(file.size)||file.size<0)throw Error('invalid_file');
 expected=expected.trim().toLowerCase();
 if(expected&&!/^[a-f0-9]{64}$/.test(expected))throw Error('invalid_reference');
 const ensure=()=>{if(cancelled())throw Error('cancelled');};
 ensure();const trailer=tar?await md5Trailer(file,cancelled):null;ensure();
 const sha=createSHA256(),md=trailer?createMD5():null;
 for(let pos=0;pos<file.size;){
  ensure();const end=Math.min(pos+CHUNK,file.size),bytes=new Uint8Array(await file.slice(pos,end).arrayBuffer());
  ensure();if(bytes.length!==end-pos)throw Error('file_changed');
  sha.update(bytes);
  if(md){
   if(pos<trailer.offset)md.update(bytes.subarray(0,Math.min(bytes.length,trailer.offset-pos)));
   if(end>trailer.offset){const from=Math.max(0,trailer.offset-pos),start=pos+from-trailer.offset;
    if(bytes.subarray(from).some((v,i)=>v!==trailer.tail[start+i]))throw Error('file_changed');}
  }
  pos=end;progress(pos,file.size);
 }
 ensure();const digest=hex(sha.digest()),md5=md?hex(md.digest()):null;
 return {sha256:digest,referenceMatch:expected?digest===expected:null,md5,md5Match:trailer?md5===trailer.expected:null,publisherVerified:false,installationAuthorized:false};
}
