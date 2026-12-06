// Host-wide counts only; no device identity, descriptors, or device access.
export function createUsbMonitor({scan, publish, schedule=setTimeout, cancel=clearTimeout, delay=2000}) {
  let active=false, generation=0, pending=false, timer=null, previous=null;
  function queue(ms) {
    if(!active || pending || timer!==null)return;
    timer=schedule(()=>{timer=null;void tick();},ms);
  }
  async function tick() {
    if(!active || pending)return;
    pending=true;
    const id=generation;
    try {
      const count=await scan();
      if(!Number.isSafeInteger(count)||count<0)throw Error('invalid_count');
      if(active && id===generation){
        const change=previous===null?'baseline':count>previous?'increase':count<previous?'decrease':'unchanged';
        previous=count;
        publish({status:'ok',count,change});
      }
    } catch {
      if(active && id===generation){previous=null;publish({status:'error',count:null,change:null});}
    } finally {
      pending=false;
      queue(id===generation?delay:0);
    }
  }
  return {
    start(){if(active)return;active=true;++generation;previous=null;publish({status:'busy',count:null,change:null});if(!pending)void tick();},
    stop(){active=false;++generation;previous=null;if(timer!==null){cancel(timer);timer=null;}publish({status:'idle',count:null,change:null});}
  };
}
