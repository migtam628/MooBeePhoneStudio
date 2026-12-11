// Read only explicitly selected local files; no device access, paths or network.
export const MAX_COMPARE_BYTES=512*1024*1024;
const CHUNK=1024*1024;
function fileSize(file,max){
 if(!file||!Number.isSafeInteger(file.size)||file.size<0||file.size>max||typeof file.slice!=='function')throw Error('invalid_file');
 return file.size;
}
async function read(file,start,end,check){
 check();const data=new Uint8Array(await file.slice(start,end).arrayBuffer());check();
 if(data.length!==end-start)throw Error('file_changed');return data;
}
export async function compareLocalFiles(first,second,{cancelled=()=>false,progress=()=>{}}={}){
 const a=fileSize(first,MAX_COMPARE_BYTES),b=fileSize(second,MAX_COMPARE_BYTES);
 const check=()=>{if(cancelled())throw Error('cancelled');};check();
 const result={first_bytes:a,second_bytes:b,match:false,compared_bytes:0,device_transfer_verified:false};
 if(a!==b)return result;
 for(let start=0;start<a;start+=CHUNK){
  const end=Math.min(a,start+CHUNK),x=await read(first,start,end,check),y=await read(second,start,end,check);
  for(let i=0;i<x.length;i++)if(x[i]!==y[i])return {...result,compared_bytes:start+i+1};
  result.compared_bytes=end;progress(end,a);check();
 }
 check();return {...result,match:true};
}
export async function inspectLocalPng(file,{cancelled=()=>false}={}){
 const size=fileSize(file,32*1024*1024);
 const check=()=>{if(cancelled())throw Error('cancelled');};
 if(size<45)throw Error('invalid_png');
 const bytes=await read(file,0,33,check),v=new DataView(bytes.buffer);
 if(v.getUint32(0)!==0x89504e47||v.getUint32(4)!==0x0d0a1a0a||v.getUint32(8)!==13||v.getUint32(12)!==0x49484452)throw Error('invalid_png');
 const width=v.getUint32(16),height=v.getUint32(20),depth=bytes[24],color=bytes[25];
 const allowed={0:[1,2,4,8,16],2:[8,16],3:[1,2,4,8],4:[8,16],6:[8,16]};
 if(!width||!height||width>16384||height>16384||width*height>64000000||!allowed[color]?.includes(depth)||bytes[26]!==0||bytes[27]!==0||bytes[28]>1)throw Error('invalid_png');
 let crc=0xffffffff;for(let i=12;i<29;i++){crc^=bytes[i];for(let j=0;j<8;j++)crc=(crc>>>1)^((crc&1)?0xedb88320:0);}
 if((crc^0xffffffff)>>>0!==v.getUint32(29))throw Error('invalid_png');
 check();return {bytes:size,width,height,bit_depth:depth,header_checked:true,image_decoded:false,device_capture_verified:false};
}
