"""Read-only host USB inventory and authorized Android diagnostics."""
import datetime, json, platform, plistlib, re, shutil, subprocess
from pathlib import Path

VERSION = '0.5.0'
VENDORS = {'04e8':'Samsung','18d1':'Google','22b8':'Motorola','2717':'Xiaomi','2a70':'OnePlus','0bb4':'HTC','12d1':'Huawei','1004':'LG','0fce':'Sony','22d9':'OPPO','2d95':'vivo'}
PROPS = {'manufacturer':'ro.product.manufacturer','model':'ro.product.model','android':'ro.build.version.release','build':'ro.build.display.id','patch':'ro.build.version.security_patch','baseband':'gsm.version.baseband'}
LINKS = {'account':'https://accounts.google.com/signin/recovery','protection':'https://support.google.com/android/answer/9459346','drivers':'https://developer.android.com/studio/run/oem-usb','samsung_driver':'https://developer.samsung.com/android-usb-driver','platform':'https://developer.android.com/tools/releases/platform-tools','samsung':'https://www.samsung.com/us/support/service/','switch':'https://www.samsung.com/us/apps/smart-switch/','emergency':'https://update.kies.samsung.com/SmartSwitchPC_recovery_guide/firmware/emergencyrecovery/','enterprise':'https://support.google.com/work/android/answer/14549362','pixel':'https://support.google.com/pixelphone/','motorola':'https://en-us.support.motorola.com/','xiaomi':'https://www.mi.com/global/support/','oneplus':'https://www.oneplus.com/support'}

def run(args, timeout=15):
    try:
        p=subprocess.run(args,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout,check=False)
        return p.stdout if p.returncode==0 else None
    except (OSError, subprocess.TimeoutExpired): return None

def record(vid,pid,health='unknown'):
    vid,pid=vid.lower(),pid.lower()
    if vid in VENDORS and re.fullmatch(r'[0-9a-f]{4}',pid):
        return {'manufacturer':VENDORS[vid],'vid':vid,'pid':pid,'driver_health':health}

def linux_usb(root=Path('/sys/bus/usb/devices')):
    devices=[]
    for p in sorted(root.glob('*')):
        try:
            d=record((p/'idVendor').read_text().strip(),(p/'idProduct').read_text().strip())
            if d: devices.append(d)
        except OSError: pass
    return devices

def mac_usb(data):
    out=[]
    def walk(x):
        if isinstance(x,dict):
            v=re.search(r'0x([0-9a-fA-F]{4})',str(x.get('vendor_id','')))
            p=re.search(r'0x([0-9a-fA-F]{4})',str(x.get('product_id','')))
            if v and p:
                d=record(v[1],p[1]);
                if d: out.append(d)
            for value in x.values():
                if isinstance(value,(dict,list)): walk(value)
        elif isinstance(x,list):
            for item in x: walk(item)
    walk(data); return out

def registry_record(v, p, vendor_name=None):
    if type(v) is not int or type(p) is not int or not (0 <= v <= 65535 and 0 <= p <= 65535):
        return None
    item = record(f'{v:04x}', f'{p:04x}')
    if item and isinstance(vendor_name, str):
        # Retain only known vendor labels, never arbitrary descriptor strings.
        names = {name.casefold(): name for name in VENDORS.values()}
        label = names.get(vendor_name.strip().casefold())
        if label:
            item['descriptor_vendor'] = label
    return item


def mac_registry_text_usb(raw):
    """Read only direct USB device property blocks; never export raw text."""
    out = []
    node = None
    in_properties = False
    def finish():
        if node is not None:
            item = registry_record(node.get('idVendor'), node.get('idProduct'), node.get('USB Vendor Name'))
            if item: out.append(item)
    for line in raw.splitlines():
        if re.match(r'^\s*[| ]*\+-o ', line):
            finish()
            node = {} if '<class IOUSBHostDevice,' in line or '<class IOUSBDevice,' in line else None
            in_properties = False
            continue
        if node is None: continue
        clean = line.strip(' |\t')
        if clean == '{':
            in_properties = True
        elif clean == '}':
            finish(); node = None; in_properties = False
        elif in_properties:
            m = re.fullmatch(r'"(idVendor|idProduct)" = (\d+|0x[0-9a-fA-F]+)', clean)
            if m:
                node[m[1]] = int(m[2], 16 if m[2].startswith('0x') else 10)
            m = re.fullmatch(r'"USB Vendor Name" = "([^"\r\n]+)"', clean)
            if m: node['USB Vendor Name'] = m[1]
    finish()
    return out


def mac_registry_usb(data):
    """Read I/O Registry USB descriptors; do not export serials or registry paths."""
    out=[]
    def walk(node):
        if not isinstance(node,dict): return
        v,p=node.get('idVendor'),node.get('idProduct')
        item=registry_record(v,p,node.get('USB Vendor Name'))
        if item: out.append(item)
        children=node.get('IORegistryEntryChildren',[])
        if isinstance(children,list):
            for child in children: walk(child)
    for root in data if isinstance(data,list) else [data]: walk(root)
    return out

def mac_usb_scan():
    # Prefer the native registry, which may see devices omitted by System Profiler.
    registry_valid=False
    raw=run(['/usr/sbin/ioreg','-a','-l','-p','IOUSB','-w0'],15)
    if raw is not None:
        try:
            data=plistlib.loads(raw.encode('utf-8'))
            if isinstance(data,list) and all(isinstance(x,dict) for x in data):
                registry_valid=True
                devices=mac_registry_usb(data)
                if devices: return devices,'ok'
        except (ValueError,TypeError,OverflowError,plistlib.InvalidFileException): pass
    raw=run(['/usr/sbin/ioreg','-p','IOUSB','-l','-w0'],15)
    if raw is not None and re.search(r'^\s*[| ]*\+-o ',raw,re.M):
        registry_valid=True
        devices=mac_registry_text_usb(raw)
        if devices: return devices,'ok'
    raw=run(['/usr/sbin/system_profiler','SPUSBDataType','-json'],30)
    if raw is not None:
        try:
            data=json.loads(raw)
            if isinstance(data,dict) and isinstance(data.get('SPUSBDataType'),list):
                return mac_usb(data),'ok'
        except (ValueError,TypeError,AttributeError): pass
    return [],'ok' if registry_valid else 'unavailable'

def windows_usb(data):
    out=[]
    for x in data if isinstance(data,list) else [data] if isinstance(data,dict) else []:
        m=re.match(r'USB\\VID_([0-9A-F]{4})&PID_([0-9A-F]{4})(?:\\|$)',str(x.get('InstanceId','')),re.I)
        if m:
            status=str(x.get('Status','')).lower()
            d=record(*m.groups(),health={'ok':'ok','error':'error','degraded':'degraded'}.get(status,'unknown'))
            if d: out.append(d)
    return out

def usb_scan():
    osname=platform.system()
    if osname=='Linux':
        root=Path('/sys/bus/usb/devices')
        return (linux_usb(root),'ok') if root.is_dir() else ([], 'unavailable')
    if osname=='Darwin': return mac_usb_scan()
    elif osname=='Windows':
        exe=shutil.which('powershell.exe')
        if not exe: return [],'unavailable'
        args=[exe,'-NoProfile','-NonInteractive','-Command',"Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -like 'USB\\VID_*' } | Select-Object InstanceId,Status | ConvertTo-Json -Compress"]
        parser=windows_usb
    else: return [],'unsupported'
    raw=run(args,30)
    if raw is None: return [],'unavailable'
    try: return parser(json.loads(raw or '[]')),'ok'
    except (ValueError,TypeError,AttributeError): return [],'unavailable'

def parse_devices(output):
    out=[]
    for line in output.splitlines():
        p=line.split()
        if len(p)<2 or p[1] not in ('device','unauthorized','offline','recovery','sideload','bootloader','no'): continue
        if p[1]=='no' and p[2:3]!=['permissions']: continue
        meta=dict(x.split(':',1) for x in p[2:] if ':' in x)
        out.append({'id':p[0],'state':'no permissions' if p[1]=='no' else p[1],'model':meta.get('model','')})
    return out

def adb_scan():
    adb=shutil.which('adb')
    if not adb: return [],'missing'
    raw=run([adb,'devices','-l'])
    if raw is None: return [],'unavailable'
    devices=parse_devices(raw)
    for d in devices:
        if d['state']!='device': continue
        # Only already-authorized connections; no enablement, pairing or device writes.
        raw=run([adb,'-s',d['id'],'shell','getprop'])
        if raw is None: continue
        values=dict(re.findall(r'^\[([^\]]+)\]: \[([^\r\n]*)\]$',raw,re.M))
        d.update({k:values[v][:200] for k,v in PROPS.items() if v in values and values[v]})
    return devices,'ok'

def scan():
    usb,us=usb_scan(); adb,ads=adb_scan()
    return {'os':platform.system(),'usb_status':us,'adb_status':ads,'usb':usb,'adb':[{k:v for k,v in d.items() if k!='id'} for d in adb], 'frp_status':'not_determined','frp_removed':False}

def report(result,model,observed,authorized):
    if not authorized: raise PermissionError('Owner authorization required')
    return {'version':VERSION,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'declared_model':model[:100], 'technician_observation':observed,'authorization_attested':True,**{k:result.get(k) for k in ('os','usb_status','adb_status','usb','adb')},'frp_status':'not_determined','frp_removed':False,'device_modified':False}
