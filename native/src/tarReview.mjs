// Bounded USTAR metadata reader. Never extracts, executes or interprets payloads.
const MAX_HEADERS=10000, BLOCK=512;
const zero=b=>b.every(x=>x===0);
const field=(b,a,n)=>new TextDecoder().decode(b.slice(a,a+n)).split('\0',1)[0].trim();
function octal(b,a,n){const s=field(b,a,n);if(!/^[0-7]+$/.test(s))throw Error('unsupported_archive');const v=Number.parseInt(s,8);if(!Number.isSafeInteger(v))throw Error('unsupported_archive');return v;}
export async function inspectTar(file,{details=false,cancelled=()=>false}={}){
 if(!file||!Number.isSafeInteger(file.size)||file.size<1024)throw Error('invalid_archive');
 const read=async(a,n)=>{if(cancelled())throw Error('cancelled');if(a+n>file.size)throw Error('invalid_archive');const b=new Uint8Array(await file.slice(a,a+n).arrayBuffer());if(cancelled())throw Error('cancelled');if(b.length!==n)throw Error('invalid_archive');return b;};
 let p=0,entries=0,expanded=0,unsafe=0;
 while(entries<=MAX_HEADERS){
  const b=await read(p,BLOCK);p+=BLOCK;
  if(zero(b)){
   if(!zero(await read(p,BLOCK)))throw Error('invalid_archive');p+=BLOCK;
   // Allow ordinary tar zero padding and a bounded opaque checksum trailer.
   // Never claim the appended checksum is authentic or verified.
   let padding=0;
   while(file.size-p>=BLOCK&&padding<64){const pad=await read(p,BLOCK);if(!zero(pad))break;p+=BLOCK;padding++;}
   const remaining=file.size-p;
   if(remaining>1024)throw Error('unsupported_archive');
   let trailer='none';
   if(remaining){const tail=await read(p,remaining);if(!zero(tail)){const t=new TextDecoder().decode(tail);if(!/^[a-fA-F0-9]{32}(?:[ \t]+[^\x00-\x1f\x7f]{1,255})?\r?\n?$/.test(t))throw Error('unsupported_archive');trailer='md5_text_unverified';}}
   return {entries,expanded,unsafe,trailer,...(details?{trailerOffset:trailer==='md5_text_unverified'?p:null}:{})};
  }
  if(entries===MAX_HEADERS)throw Error('unsupported_archive');
  const checksum=octal(b,148,8),actual=b.reduce((sum,v,i)=>sum+(i>=148&&i<156?32:v),0);
  if(checksum!==actual)throw Error('invalid_archive');
  const magic=field(b,257,6);if(magic!=='ustar')throw Error('unsupported_archive');
  const type=b[156];if(![0,48,53].includes(type))throw Error('unsupported_archive');
  const size=octal(b,124,12);if(type===53&&size!==0)throw Error('invalid_archive');
  const prefix=field(b,345,155),name=(prefix?prefix+'/':'')+field(b,0,100);
  if(!name)throw Error('invalid_archive');
  if(/^[\\/]|^[A-Za-z]:|(?:^|[\\/])\.\.(?:[\\/]|$)|[\x00-\x1f\x7f]/.test(name))unsafe++;
  if(!Number.isSafeInteger(expanded+size))throw Error('unsupported_archive');expanded+=size;entries++;
  const skip=Math.ceil(size/BLOCK)*BLOCK;if(!Number.isSafeInteger(p+skip)||p+skip>file.size)throw Error('invalid_archive');p+=skip;
 }
 throw Error('unsupported_archive');
}
