// Integrity only. Hash user-selected local bytes; never extract or execute.
const BLOCK=512, CHUNK=1024*1024;
const hex=bytes=>Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');
export async function md5Trailer(file){
 if(!file||!Number.isSafeInteger(file.size)||file.size<1024)throw Error('invalid_archive');
 // The checksum starts on a TAR block boundary after at least two zero blocks.
 const start=Math.max(0,file.size-1024), tail=new Uint8Array(await file.slice(start).arrayBuffer());
 if(tail.length!==file.size-start)throw Error('file_changed');
 for(let at=Math.ceil(start/BLOCK)*BLOCK;at<file.size;at+=BLOCK){
  if(at<1024)continue;
  const text=new TextDecoder('utf-8',{fatal:false}).decode(tail.subarray(at-start));
  const match=/^([a-fA-F0-9]{32})(?:[ \t]+[^\x00-\x1f\x7f\ufffd]{1,255})?\r?\n?$/.exec(text);
  if(!match||match[0].length!==text.length)continue;
  const zeros=new Uint8Array(await file.slice(at-1024,at).arrayBuffer());
  if(zeros.length!==1024||zeros.some(b=>b!==0))throw Error('invalid_trailer');
  return {offset:at,expected:match[1].toLowerCase()};
 }
 return null;
}
export async function streamIntegrity(file,{createSHA256,createMD5,tar=false,expected='',cancelled=()=>false,progress=()=>{}}){
 if(!file||!Number.isSafeInteger(file.size)||file.size<0)throw Error('invalid_file');
 expected=expected.trim().toLowerCase();
 if(expected&&!/^[a-f0-9]{64}$/.test(expected))throw Error('invalid_reference');
 const ensure=()=>{if(cancelled())throw Error('cancelled');};
 ensure();const trailer=tar?await md5Trailer(file):null;ensure();
 const sha=createSHA256(),md=trailer?createMD5():null;
 for(let pos=0;pos<file.size;){
  ensure();const end=Math.min(pos+CHUNK,file.size),bytes=new Uint8Array(await file.slice(pos,end).arrayBuffer());
  ensure();if(bytes.length!==end-pos)throw Error('file_changed');
  sha.update(bytes);
  if(md&&pos<trailer.offset)md.update(bytes.subarray(0,Math.min(bytes.length,trailer.offset-pos)));
  pos=end;progress(pos,file.size);
 }
 ensure();const digest=hex(sha.digest()),md5=md?hex(md.digest()):null;
 return {sha256:digest,referenceMatch:expected?digest===expected:null,md5,md5Match:trailer?md5===trailer.expected:null,publisherVerified:false,installationAuthorized:false};
}
