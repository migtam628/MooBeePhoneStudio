// A cancel IPC may reach Rust before the start IPC registers its job.
// Retry only the same job and only while the original request remains pending.
export async function requestCancellation(send,pending,{attempts=20,delay=()=>new Promise(r=>setTimeout(r,50))}={}){
 for(let i=0;i<attempts&&pending();i++){
  try{if(await send()===true)return 'acknowledged';}catch{return 'unavailable';}
  if(i+1<attempts&&pending())await delay();
 }
 return pending()?'unavailable':'settled';
}
