from datetime import datetime, timezone
import json, queue, sqlite3, threading, tkinter as tk, webbrowser
from tkinter import ttk, filedialog, messagebox, simpledialog
from engine import VERSION, LINKS, scan, report
from studio import History, inventory
from cases import Cases
from hotplug import LinuxHotplug
from mac_hotplug import MacHotplug
import sys
from windows_support import WindowsHotplug, inspect_signature
import os
from frp_panel import FrpPanel
from recovery_session import RecoverySessions
from frp_lab_panel import LabPanel
APP_VERSION = "0.24.0"

TEXT={
'en': ['FRP account recovery & diagnostics','Declared model','I have documented owner authorization','Scan USB / ADB','Not scanned','Scanning...','USB inventory','Authorized ADB / firmware','Official recovery and drivers','Google account recovery','Android protection','OEM USB drivers','Samsung USB driver','Platform Tools','Samsung support','Smart Switch','Emergency recovery guide','Enterprise FRP admin help','Pixel support','Motorola support','Xiaomi support','OnePlus support','Export diagnostic report','Confirm owner authorization first.','Scan complete. USB and ADB status:','FRP cannot be inferred from USB or ADB. Official software recovery does not remove FRP.','Observed screen (manual)','Unknown','Google verification','Normal setup / unlocked','Other','Report saved.','Scan failed','Scan in progress','Language','USB vendor match is not proof of phone identity. Driver OK is not proof of ADB access.','Manufacturer','VID:PID','Driver status','Model','Connection','Android','Build','Security patch','Baseband','Sideload/recovery is not authorized ADB shell access. Firmware details require authorized ADB; unknown fields are not guessed.','Select official driver or recovery links below. No automatic installation or flashing.','Report only; no device changes.','Reported USB vendor'],
'es': ['Recuperación de cuentas FRP y diagnóstico','Modelo declarado','Tengo autorización documentada del propietario','Buscar USB / ADB','Sin análisis','Buscando...','Inventario USB','ADB autorizado / firmware','Recuperación oficial y controladores','Recuperar cuenta de Google','Protección de Android','Controladores USB OEM','Controlador USB Samsung','Platform Tools','Soporte Samsung','Smart Switch','Guía de recuperación de emergencia','Ayuda FRP empresarial','Soporte Pixel','Soporte Motorola','Soporte Xiaomi','Soporte OnePlus','Exportar informe de diagnóstico','Confirme primero la autorización del propietario.','Análisis completo. Estado USB y ADB:','No se puede determinar FRP por USB o ADB. La recuperación oficial del software no elimina FRP.','Pantalla observada (manual)','Desconocida','Verificación de Google','Configuración normal / desbloqueado','Otra','Informe guardado.','Error de análisis','Análisis en curso','Idioma','El fabricante USB no confirma la identidad del teléfono. Un controlador OK no confirma acceso ADB.','Fabricante','VID:PID','Estado del controlador','Modelo','Conexión','Android','Compilación','Parche de seguridad','Banda base','Sideload/recuperación no permite acceso autorizado a la consola ADB. El firmware requiere ADB autorizado; no se adivinan los campos desconocidos.','Seleccione enlaces oficiales abajo. Sin instalación automática ni flasheo.','Solo informe; sin cambios al dispositivo.','Proveedor USB declarado']}
STATUS={'en':{'ok':'OK','unknown':'Unknown','error':'Error','degraded':'Degraded','missing':'Missing','unavailable':'Unavailable','unsupported':'Unsupported','device':'Authorized','unauthorized':'Unauthorized','offline':'Offline','recovery':'Recovery','sideload':'Sideload','bootloader':'Bootloader','no permissions':'No permissions'},'es':{'ok':'OK','unknown':'Desconocido','error':'Error','degraded':'Degradado','missing':'No instalado','unavailable':'No disponible','unsupported':'No compatible','device':'Autorizado','unauthorized':'No autorizado','offline':'Sin conexión','recovery':'Recuperación','sideload':'Sideload','bootloader':'Bootloader','no permissions':'Sin permisos'}}
OBS=['unknown','google_verification','normal_setup_or_unlocked','other']

def scan_summary(result, lang):
    """Report inventory counts separately from command status."""
    usb, adb = len(result['usb']), len(result['adb'])
    u = STATUS[lang].get(result['usb_status'], result['usb_status'])
    a = STATUS[lang].get(result['adb_status'], result['adb_status'])
    if lang == 'es':
        text = f'USB: {u} ({usb} coincidencias de fabricantes) | ADB: {a} ({adb} registros)'
        if not usb and result['usb_status'] == 'ok':
            text += '. Inventario filtrado vacío; no demuestra ausencia de dispositivos USB.'
    else:
        text = f'USB: {u} ({usb} vendor matches) | ADB: {a} ({adb} records)'
        if not usb and result['usb_status'] == 'ok':
            text += '. Filtered inventory empty; this does not prove no USB devices are connected.'
    return text

EXTRA = {
    'en': ['Unified inventory', 'Source', 'Evidence', 'Auto refresh (10 s polling)', 'Save scan to local history', 'History', 'Refresh history', 'Clear history', 'Clear all local history?', 'History unavailable', 'USB and ADB rows are independent observations, not paired devices.', 'UTC time', 'USB count', 'ADB count', 'ADB states', 'Recorded scan', 'Scan changed', 'Official drivers and recovery: open vendor pages; install only the signed OEM software on your host. Account verification remains required.'],
    'es': ['Inventario unificado', 'Origen', 'Evidencia', 'Actualizar automáticamente (cada 10 s)', 'Guardar análisis en historial local', 'Historial', 'Actualizar historial', 'Borrar historial', '¿Borrar todo el historial local?', 'Historial no disponible', 'Los registros USB y ADB son observaciones independientes, no dispositivos emparejados.', 'Hora UTC', 'Cantidad USB', 'Cantidad ADB', 'Estados ADB', 'Análisis registrado', 'Cambio en análisis', 'Controladores y recuperación oficiales: abra las páginas del fabricante; instale solo software OEM firmado. La verificación de cuenta sigue siendo necesaria.']
}

class App(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('MooBeePhoneStudio — Legacy diagnostics '+APP_VERSION); self.geometry('1100x800'); self.minsize(800,650)
        self.lang=tk.StringVar(value='en'); self.model=tk.StringVar(value='Samsung Galaxy A13'); self.auth=tk.BooleanVar(value=False); self.observed=0; self.result=None; self.busy=False; self.failed=False
        self.auto=tk.BooleanVar(value=False); self.history=History(); self.cases=Cases(); self.hotplug=WindowsHotplug() if os.name == 'nt' else MacHotplug() if sys.platform == 'darwin' else LinuxHotplug(); self.pending_usb=False; self.auth_epoch=0; self.usb_event_batches=0; self.poll_requests=0
        self.scan_epoch=0; self.scan_completed_utc=None; self.recovery_sessions=RecoverySessions(); self.render(); self.auth.trace_add("write", self.auth_changed); self.after(10000,self.auto_tick); self.after(500,self.event_tick); self.protocol("WM_DELETE_WINDOW", self.close_app)
    def auth_changed(self, *_):
        self.auth_epoch += 1
        if not self.auth.get():
            self.auto.set(False); self.pending_usb=False; self.result=None; self.scan_completed_utc=None; self.failed=False; self.usb_event_batches=0; self.poll_requests=0
            for tree in (self.usb,self.adb,self.unified,self.case_tree): tree.delete(*tree.get_children())
            self.hist.delete(*self.hist.get_children())
            self.recovery_sessions.clear(); self.frp_panel.clear(); self.lab_panel.clear()
            self.refresh()
    def close_app(self):
        self.hotplug.close(); self.history.close(); self.cases.close(); self.destroy()
    def event_tick(self):
        changed = self.hotplug.drain()
        if self.auth.get() and self.auto.get() and changed: self.usb_event_batches += 1
        counters = (f" | Events: {self.usb_event_batches} / polls: {self.poll_requests}" if self.lang.get()=='en' else f" | Eventos: {self.usb_event_batches} / sondeos: {self.poll_requests}")
        self.auto_btn.config(text=self.e(3)+" — "+self.case_text(12 if self.hotplug.available else 13)+counters)
        if self.auto.get() and self.auth.get():
            self.pending_usb = self.pending_usb or changed
            if self.pending_usb and not self.busy:
                self.pending_usb=False; self.start()
        else: self.pending_usb=False
        self.after(500,self.event_tick)
    def case_text(self, i):
        words = {'en':['Cases','Case ID','State','Open case from current scan','Refresh cases','Close selected','Delete selected','Delete selected case permanently?','Case operation unavailable','Open','Closed','Cases store only coarse evidence; a closed case does not establish successful recovery.','USB events + polling','Polling fallback'], 'es':['Casos','ID del caso','Estado','Abrir caso del análisis','Actualizar casos','Cerrar seleccionado','Eliminar seleccionado','¿Eliminar el caso seleccionado?','Operación de caso no disponible','Abierto','Cerrado','Los casos guardan solo evidencia general; cerrar un caso no confirma la recuperación.','Eventos USB y sondeo','Sondeo alternativo']}
        return words[self.lang.get()][i]
    def case_action(self, action):
        if not self.auth.get(): return messagebox.showwarning('MooBee',self.t(23))
        try:
            if action=='create':
                if self.busy or self.result is None: return messagebox.showwarning('MooBee',self.t(33) if self.busy else self.t(4))
                self.cases.create(report(self.result,'', 'unknown', True))
            elif action in ('close','delete'):
                selected=self.case_tree.selection()
                if not selected: return
                if action=='delete' and not messagebox.askyesno('MooBee',self.case_text(7)): return
                self.cases.change(selected[0],action)
            rows=self.cases.list()
        except (OSError, ValueError, sqlite3.Error):
            return messagebox.showerror('MooBee', self.case_text(8))
        self.case_tree.delete(*self.case_tree.get_children())
        for row in rows:
            evidence=row['evidence']
            self.case_tree.insert('', 'end', iid=row['id'], values=(row['id'],row['utc'],self.case_text(9 if row['status']=='open' else 10),evidence['usb_count'],evidence['adb_count']))
    def e(self,i): return EXTRA[self.lang.get()][i]
    def auto_tick(self):
        if self.auto.get() and self.auth.get() and not self.busy:
            self.poll_requests += 1; self.start()
        self.after(10000,self.auto_tick)
    def t(self,i): return TEXT[self.lang.get()][i]
    def status(self,s): return STATUS[self.lang.get()].get(s,s)
    def render(self):
        for w in self.winfo_children(): w.destroy()
        f=ttk.Frame(self,padding=15); f.pack(fill='both',expand=True)
        top=ttk.Frame(f); top.pack(fill='x'); ttk.Label(top,text=self.t(0),font=('TkDefaultFont',18,'bold')).pack(side='left'); ttk.Label(top,text=self.t(34)).pack(side='right'); c=ttk.Combobox(top,textvariable=self.lang,values=['en','es'],state='readonly',width=5); c.pack(side='right',padx=8); c.bind('<<ComboboxSelected>>',lambda _:self.render())
        r=ttk.Frame(f); r.pack(fill='x',pady=8); ttk.Label(r,text=self.t(1)).pack(side='left'); ttk.Entry(r,textvariable=self.model).pack(side='left',fill='x',expand=True,padx=8); ttk.Checkbutton(f,text=self.t(2),variable=self.auth).pack(anchor='w')
        r=ttk.Frame(f); r.pack(fill='x',pady=8); ttk.Label(r,text=self.t(26)).pack(side='left'); obs=ttk.Combobox(r,values=[self.t(i) for i in range(27,31)],state='readonly',width=32); obs.current(self.observed); obs.pack(side='left',padx=8); obs.bind('<<ComboboxSelected>>',lambda _:self.set_observation(obs.current()))
        self.btn=ttk.Button(r,text=self.t(3),command=self.start,state='disabled' if self.busy else 'normal'); self.btn.pack(side='right'); self.auto_btn=ttk.Checkbutton(f,text=self.e(3)+" — "+self.case_text(12 if self.hotplug.available else 13),variable=self.auto); self.auto_btn.pack(anchor='w')
        self.msg=ttk.Label(f,wraplength=950); self.msg.pack(anchor='w'); tabs=ttk.Notebook(f); tabs.pack(fill='both',expand=True,pady=8)
        vf=ttk.Frame(tabs,padding=10); hf=ttk.Frame(tabs,padding=10); uf=ttk.Frame(tabs,padding=10); af=ttk.Frame(tabs,padding=10); lf=ttk.Frame(tabs,padding=10); self.frp_panel=FrpPanel(tabs,self); tabs.add(self.frp_panel,text=self.frp_panel.words['title']); self.lab_panel=LabPanel(tabs,self); tabs.add(self.lab_panel,text=self.lab_panel.words['title']); tabs.add(vf,text=self.e(0)); tabs.add(uf,text=self.t(6)); tabs.add(af,text=self.t(7)); tabs.add(lf,text=self.t(8)); tabs.add(hf,text=self.e(5)); cf=ttk.Frame(tabs,padding=10); tabs.add(cf,text=self.case_text(0))
        self.case_tree=ttk.Treeview(cf,columns=("id","utc","state","usb","adb"),show="headings")
        for key,label,width in zip(("id","utc","state","usb","adb"),(self.case_text(1),self.e(11),self.case_text(2),self.e(12),self.e(13)),(230,180,90,90,90)):
            self.case_tree.heading(key,text=label); self.case_tree.column(key,width=width)
        self.case_tree.pack(fill="both",expand=True)
        ttk.Label(cf,text=self.case_text(11),wraplength=740).pack(anchor="w")
        if self.cases.history.session_only:
            ttk.Label(cf,text=self.session_note(),wraplength=740).pack(anchor="w")
        cb=ttk.Frame(cf); cb.pack(fill="x")
        for i,action in enumerate(("create","list","close","delete"),3):
            ttk.Button(cb,text=self.case_text(i),command=lambda a=action:self.case_action(a)).pack(side="left")
        self.unified=ttk.Treeview(vf,columns=('source','vendor','model','state','evidence'),show='headings')
        for key,label in zip(('source','vendor','model','state','evidence'),(self.e(1),self.t(36),self.t(39)+' / '+self.t(37),self.t(40),self.e(2))):
            self.unified.heading(key,text=label); self.unified.column(key,width=125)
        self.unified.pack(fill='both',expand=True); ttk.Label(vf,text=self.e(10),wraplength=740).pack(anchor='w',pady=8)
        self.hist=ttk.Treeview(hf,columns=('utc','usb','adb','states'),show='headings')
        for key,i in zip(('utc','usb','adb','states'),(11,12,13,14)):
            self.hist.heading(key,text=self.e(i)); self.hist.column(key,width=140)
        self.hist.pack(fill='both',expand=True)
        if self.history.session_only:
            ttk.Label(hf,text=self.session_note(),wraplength=740).pack(anchor='w')
        bar=ttk.Frame(hf); bar.pack(fill='x'); ttk.Button(bar,text=self.e(4),command=self.save_history).pack(side='left'); ttk.Button(bar,text=self.e(6),command=self.load_history).pack(side='left'); ttk.Button(bar,text=self.e(7),command=self.clear_history).pack(side='right')
        self.usb=self.tree(uf,[36,48,37,38]); ttk.Label(uf,text=self.t(35),wraplength=750).pack(anchor='w',pady=8)
        self.adb=self.tree(af,[36,39,40,41,42,43,44]); ttk.Label(af,text=self.t(45),wraplength=750).pack(anchor='w',pady=8)
        ttk.Label(lf,text=self.e(17),wraplength=750).pack(anchor='w',pady=8)
        guide = ('Recovery checklist: verify ownership; use the previously associated Google account or official account recovery; if unresolved, contact the OEM with proof of purchase. Never reset solely to test FRP.' if self.lang.get()=='en' else 'Lista de recuperación: verifique la propiedad; use la cuenta Google asociada previamente o la recuperación oficial; si no se resuelve, contacte al fabricante con comprobante de compra. No restablezca solo para probar FRP.')
        ttk.Label(lf,text=guide,wraplength=750).pack(anchor='w',pady=4)
        buttons=ttk.Frame(lf); buttons.pack(fill='x')
        for i,k in enumerate(LINKS):
            ttk.Button(buttons,text=self.t(i+9),command=lambda key=k:self.open_link(key)).grid(row=i//2,column=i%2,sticky='ew',padx=4,pady=4)
        buttons.columnconfigure(0,weight=1); buttons.columnconfigure(1,weight=1)
        if os.name == 'nt':
            ttk.Button(lf,text='Inspect package signature' if self.lang.get()=='en' else 'Revisar firma del paquete',command=self.signature_action).pack(anchor='w')
        ttk.Label(f,text=self.t(25),wraplength=900).pack(anchor='w',pady=8); ttk.Button(f,text=self.t(22),command=self.export).pack(anchor='e'); self.refresh()
    def session_note(self):
        return 'Session only: records are lost when the app closes.' if self.lang.get()=='en' else 'Solo sesión: los registros se pierden al cerrar.'
    def signature_action(self):
        if not self.auth.get(): return messagebox.showwarning('MooBee',self.t(23))
        path=filedialog.askopenfilename(filetypes=[('Windows packages','*.exe *.msi *.cat')])
        if not path: return
        prompt = ("Optional: enter the signer certificate SHA-256 from an independently trusted OEM source (64 hex characters). Blank = no comparison." if self.lang.get()=='en' else "Opcional: ingrese el SHA-256 del certificado del firmante de una fuente OEM independiente (64 caracteres hexadecimales). Vacío = sin comparación.")
        reference=simpledialog.askstring('MooBee',prompt,parent=self)
        if reference is None: return
        epoch=self.auth_epoch; q=queue.Queue()
        def worker():
            try: q.put(inspect_signature(path,reference.strip() or None))
            except Exception: q.put(None)
        def poll():
            try: value=q.get_nowait()
            except queue.Empty: self.after(100,poll); return
            if epoch!=self.auth_epoch or not self.auth.get(): return
            note='Signature and optional reference comparison only; OEM identity not independently verified. No installation.' if self.lang.get()=='en' else 'Firma y comparación opcional; identidad OEM no verificada independientemente. Sin instalación.'
            messagebox.showinfo('MooBee',note+'\n'+(json.dumps(value,ensure_ascii=False) if value else self.t(32)))
        threading.Thread(target=worker,daemon=True).start(); self.after(100,poll)
    def tree(self,parent,indices):
        tree=ttk.Treeview(parent,columns=[str(i) for i in indices],show='headings',height=8)
        for i in indices: tree.heading(str(i),text=self.t(i)); tree.column(str(i),width=110,minwidth=65)
        tree.pack(fill='both',expand=True); return tree
    def open_link(self,key):
        if not self.auth.get(): return messagebox.showwarning('MooBee',self.t(23))
        webbrowser.open(LINKS[key])
    def set_observation(self,value):
        self.observed=value; self.frp_panel.clear()
    def refresh(self):
        self.frp_panel.refresh()
        self.msg.config(text=self.t(5) if self.busy else self.t(32) if self.failed else self.t(4) if self.result is None else scan_summary(self.result,self.lang.get()))
        if self.result:
            for tree in (self.usb,self.adb,self.unified): tree.delete(*tree.get_children())
            for source,vendor,model,state,evidence in inventory(self.result):
                ev = {'en':{'descriptor':'USB descriptor','vendor_id':'USB vendor ID','adb':'ADB'},'es':{'descriptor':'Descriptor USB','vendor_id':'ID de proveedor USB','adb':'ADB'}}[self.lang.get()][evidence]
                self.unified.insert('', 'end',values=(source,self.status(vendor),self.status(model),self.status(state),ev))
            for d in self.result['usb']: self.usb.insert('', 'end',values=(d['manufacturer'],d.get('descriptor_vendor',self.t(27)),d['vid']+':'+d['pid'],self.status(d['driver_health'])))
            for d in self.result['adb']: self.adb.insert('', 'end',values=tuple(self.status(d.get(k,'unknown')) if k=='state' else d.get(k,self.t(27)) for k in ('manufacturer','model','state','android','build','patch','baseband')))
    def start(self):
        if not self.auth.get(): return messagebox.showwarning('MooBee',self.t(23))
        if self.busy: return
        self.busy=True; self.failed=False; self.result=None; self.scan_completed_utc=None; self.frp_panel.clear(); self.usb.delete(*self.usb.get_children()); self.adb.delete(*self.adb.get_children()); self.unified.delete(*self.unified.get_children()); self.btn.config(state='disabled'); self.refresh(); q=queue.Queue(); epoch=self.auth_epoch
        def work():
            try: q.put(scan())
            except Exception: q.put(None)
        def poll():
            try: self.result=q.get_nowait()
            except queue.Empty: self.after(100,poll); return
            if not self.auth.get() or epoch!=self.auth_epoch: self.result=None
            if self.result is not None:
                self.scan_epoch += 1
                self.scan_completed_utc=datetime.now(timezone.utc).isoformat()
            self.busy=False; self.failed=self.result is None and self.auth.get() and epoch==self.auth_epoch; self.btn.config(state='normal'); self.refresh()
        threading.Thread(target=work,daemon=True).start(); self.after(100,poll)
    def load_history(self):
        if not self.auth.get(): return messagebox.showwarning('MooBee',self.t(23))
        try:
            rows=self.history.recent()
        except (OSError, ValueError, sqlite3.Error):
            return messagebox.showerror('MooBee',self.e(9))
        self.hist.delete(*self.hist.get_children())
        for utc,item in rows: self.hist.insert('', 'end',values=(utc,item['usb_count'],item['adb_count'],', '.join(self.status(x) for x in item['states'])))
    def save_history(self):
        if not self.auth.get(): return messagebox.showwarning('MooBee',self.t(23))
        if self.busy or self.result is None: return messagebox.showwarning('MooBee',self.t(33) if self.busy else self.t(4))
        try: self.history.save(self.result,True)
        except (OSError, ValueError, sqlite3.Error): return messagebox.showerror('MooBee',self.e(9))
        self.load_history()
    def clear_history(self):
        if not self.auth.get(): return messagebox.showwarning('MooBee',self.t(23))
        if not messagebox.askyesno('MooBee',self.e(8)): return
        try: self.history.clear()
        except (OSError, ValueError, sqlite3.Error): return messagebox.showerror('MooBee',self.e(9))
        self.load_history()
    def diagnostic_report(self):
        if not self.auth.get() or self.busy or self.result is None or not self.scan_completed_utc:
            raise ValueError("Current authorized scan required")
        return {**report(self.result,self.model.get(),OBS[self.observed],True),
                "scan_completed_utc":self.scan_completed_utc,"version":APP_VERSION,"engine_version":VERSION,
                "monitoring":{"native_available":self.hotplug.available,"event_batches":self.usb_event_batches,"poll_requests":self.poll_requests}}
    def export(self):
        if not self.auth.get(): return messagebox.showwarning('MooBee',self.t(23))
        if self.busy: return messagebox.showwarning('MooBee',self.t(33))
        if self.result is None: return messagebox.showwarning('MooBee',self.t(4))
        path=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','*.json')])
        if path:
            try:
                data=self.diagnostic_report()
                with open(path,'w',encoding='utf-8') as file: json.dump(data,file,indent=2,ensure_ascii=False)
            except (OSError,ValueError): return messagebox.showerror('MooBee',self.t(32))
            messagebox.showinfo('MooBee',self.t(31))
if __name__=='__main__': App().mainloop()
