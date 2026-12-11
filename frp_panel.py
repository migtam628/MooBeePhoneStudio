"""Bilingual FRP assessment panel, integrated with existing authorized scans."""
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import webbrowser
from frp import assess, CHECKS, ROUTES, RESOURCES, SCREENS
from recovery_session import firmware_evidence

WORDS = {
'en': {'title':'FRP recovery','intro':'Use a previously synced Google account, authorized Samsung service, or your enterprise administrator. No bypass, flashing, or password collection.',
'steps':['Recover the previously synced account in Google’s official browser page; then the owner signs in on the phone.','Bring the device and proof of purchase to an authorized Samsung service center.','Ask the organization’s authorized EMM administrator about its existing FRP account policy.'], 'no_scan':'Authorize and complete a USB / ADB scan first.', 'reference':'OEM reference model (optional)', 'route':'Official recovery route', 'routes':['Google account','Samsung service','Enterprise administrator'],
'links':['Google account recovery','Android protection help','Samsung device protection','Samsung repair','Enterprise FRP help'],
'checks':['I confirmed this is the same device','Official recovery was completed by owner / administrator','Normal setup completed','Home screen reached without a verification prompt'],
'labels':['Detected model','Connection','Observed screen','Firmware build evidence','OEM reference comparison','Firmware compatibility','Recovery outcome'],
'values':{'unknown':'Unknown','google_verification':'Google verification observed','normal_setup_or_unlocked':'Normal setup / unlocked observed','other':'Other','model_match_only':'Model match only','model_mismatch':'Model mismatch — stop and consult OEM','not_verified':'Not verified','pending':'Pending','verification_observed':'Verification still observed','technician_reported_setup_complete':'Technician reports successful setup; FRP state unknown'},
'yes':'Available','no':'Unavailable','refresh':'Assess current evidence','export':'Export recovery assessment','warning':'No direct FRP status or firmware compatibility determination. Sideload does not provide authorized shell access. Do not reset to test FRP.','error':'Assessment unavailable.'},
'es': {'title':'Recuperación FRP','intro':'Use una cuenta Google sincronizada anteriormente, servicio autorizado Samsung o el administrador empresarial. Sin evasión, flasheo ni recolección de contraseñas.',
'steps':['Recupere la cuenta sincronizada en la página oficial de Google; luego el propietario inicia sesión en el teléfono.','Lleve el dispositivo y el comprobante de compra a un centro autorizado Samsung.','Consulte al administrador EMM autorizado sobre la política FRP existente.'], 'no_scan':'Autorice y complete primero un análisis USB / ADB.', 'reference':'Modelo de referencia OEM (opcional)', 'route':'Vía oficial de recuperación','routes':['Cuenta Google','Servicio Samsung','Administrador empresarial'],
'links':['Recuperar cuenta Google','Ayuda de protección Android','Protección Samsung','Reparación Samsung','Ayuda FRP empresarial'],
'checks':['Confirmé que es el mismo dispositivo','El propietario o administrador completó la recuperación oficial','Configuración normal completada','Pantalla de inicio accesible sin solicitud de verificación'],
'labels':['Modelo detectado','Conexión','Pantalla observada','Evidencia de compilación','Comparación de modelo OEM','Compatibilidad del firmware','Resultado de recuperación'],
'values':{'unknown':'Desconocido','google_verification':'Verificación Google observada','normal_setup_or_unlocked':'Configuración normal / desbloqueado observado','other':'Otra','model_match_only':'Solo coincide el modelo','model_mismatch':'Modelo diferente — consulte al fabricante','not_verified':'No verificada','pending':'Pendiente','verification_observed':'Se observa la verificación','technician_reported_setup_complete':'Técnico reporta configuración exitosa; estado FRP desconocido'},
'yes':'Disponible','no':'No disponible','refresh':'Evaluar evidencia actual','export':'Exportar evaluación de recuperación','warning':'No determina directamente el estado FRP ni la compatibilidad del firmware. Sideload no permite acceso autorizado a la consola. No restablezca para probar FRP.','error':'Evaluación no disponible.'}}

SESSION_WORDS = {
'en': {'start':'Start recovery session','finish':'Record completed setup','cancel':'Cancel session','export':'Export sessions','status':'Session','empty':'No session','count':'Tracked','active':'Active','completed':'Technician-reported complete','cancelled':'Cancelled','notice':'Session-only; export explicitly. Revoking authorization clears sessions. No device identity or FRP state verified.','error':'Session rejected: confirm target, route and a new post-recovery scan.','metadata':'Firmware formats (not compatibility)','unavailable':'Unavailable','format_valid':'Format valid','invalid_format':'Invalid format','fields':['Android','Build','Patch','Baseband']},
'es': {'start':'Iniciar sesión de recuperación','finish':'Registrar configuración completa','cancel':'Cancelar sesión','export':'Exportar sesiones','status':'Sesión','empty':'Sin sesión','count':'Registradas','active':'Activa','completed':'Configuración reportada por técnico','cancelled':'Cancelada','notice':'Solo sesión; exportación manual. Revocar autorización borra sesiones. No verifica identidad ni estado FRP.','error':'Sesión rechazada: confirme modelo, vía y un nuevo análisis posterior.','metadata':'Formato del firmware (no compatibilidad)','unavailable':'No disponible','format_valid':'Formato válido','invalid_format':'Formato inválido','fields':['Android','Compilación','Parche','Banda base']}}

class FrpPanel(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent,padding=10); self.app=app; self.words=WORDS[app.lang.get()]
        w=self.words; self.sw=SESSION_WORDS[app.lang.get()]
        footer=ttk.Frame(self); footer.pack(side='bottom',fill='x')
        self.session_status=ttk.Label(footer,wraplength=720); self.session_status.pack(anchor='w')
        session_bar=ttk.Frame(footer); session_bar.pack(fill='x',pady=4)
        for i,name in enumerate(('start','finish','cancel','export')):
            ttk.Button(session_bar,text=self.sw[name],command=lambda n=name:self.session_action(n)).grid(row=i//2,column=i%2,sticky='ew',padx=2)
        session_bar.columnconfigure(0,weight=1); session_bar.columnconfigure(1,weight=1)
        ttk.Label(footer,text=self.sw['notice'],wraplength=720).pack(anchor='w')
        content=ttk.Frame(self); content.pack(fill='both',expand=True)
        self.canvas=tk.Canvas(content,highlightthickness=0,background=ttk.Style().lookup('TFrame','background') or '#f0f0f0')
        scroll=ttk.Scrollbar(content,orient='vertical',command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set); scroll.pack(side='right',fill='y'); self.canvas.pack(side='left',fill='both',expand=True)
        body=ttk.Frame(self.canvas); window=self.canvas.create_window((0,0),window=body,anchor='nw')
        body.bind('<Configure>',lambda _:self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>',lambda e:self.canvas.itemconfigure(window,width=e.width))
        ttk.Label(body,text=w['intro'],wraplength=750).pack(anchor='w')
        row=ttk.Frame(body); row.pack(fill='x',pady=5)
        ttk.Label(row,text=w['reference']).grid(row=0,column=0,sticky='w')
        self.reference=tk.StringVar(value=''); ttk.Entry(row,textvariable=self.reference,width=18).grid(row=0,column=1,sticky='w',padx=5)
        ttk.Label(row,text=w['route']).grid(row=1,column=0,sticky='w')
        self.route=ttk.Combobox(row,values=w['routes'],state='readonly',width=25); active=app.recovery_sessions.active(True) if app.auth.get() else None; self.route.current(ROUTES.index(active['route']) if active else 0); self.route.grid(row=1,column=1,sticky='w',padx=5)
        self.guide=ttk.Label(body,wraplength=750); self.guide.pack(anchor='w',pady=4)
        self.summary=ttk.Label(body,wraplength=750,justify='left'); self.summary.pack(anchor='w',pady=4)
        self.metadata=ttk.Label(body,wraplength=950); self.metadata.pack(anchor='w')
        self.recent=ttk.Label(body,wraplength=720,justify='left'); self.recent.pack(anchor='w',pady=4)
        links=ttk.Frame(body); links.pack(fill='x')
        for i,(key,url) in enumerate(RESOURCES.items()):
            ttk.Button(links,text=w['links'][i],command=lambda u=url:self.open(u)).grid(row=i//2,column=i%2,sticky='w',padx=2,pady=2)
        self.checks={key:tk.BooleanVar(value=False) for key in CHECKS}
        for i,key in enumerate(CHECKS): ttk.Checkbutton(body,text=w['checks'][i],variable=self.checks[key],command=self.refresh).pack(anchor='w')
        ttk.Label(body,text=w['warning'],wraplength=750).pack(anchor='w',pady=5)
        bar=ttk.Frame(body); bar.pack(fill='x'); ttk.Button(bar,text=w['refresh'],command=self.refresh).pack(side='left'); ttk.Button(bar,text=w['export'],command=self.export).pack(side='left',padx=5)
        self.reference.trace_add('write',lambda *_:self.refresh()); self.route.bind('<<ComboboxSelected>>',lambda _:self.clear())
        self.refresh()
    def clear(self):
        for item in self.checks.values(): item.set(False)
        self.refresh()
    def current_report(self):
        a=self.app
        if not a.auth.get() or a.busy or a.result is None: return None
        from engine import report
        return report(a.result,a.model.get(),SCREENS[a.observed],True)
    def data(self):
        r=self.current_report()
        if r is None: return None
        return assess(r,True,reference_model=self.reference.get(),route=ROUTES[self.route.current()],checks={k:v.get() for k,v in self.checks.items()})
    def session_action(self, action):
        a=self.app; store=a.recovery_sessions
        try:
            if not a.auth.get(): raise PermissionError()
            route=ROUTES[self.route.current()]; ref=self.reference.get(); r=self.current_report()
            if action=='start': store.start(r,True,epoch=a.scan_epoch,route=route,reference_model=ref)
            elif action=='finish': store.finish(r,True,epoch=a.scan_epoch,route=route,reference_model=ref,checks={k:v.get() for k,v in self.checks.items()})
            elif action=='cancel': store.cancel(True)
            elif action=='export':
                value=store.export(True)
                path=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','*.json')])
                if path:
                    with open(path,'w',encoding='utf-8') as f: json.dump(value,f,indent=2)
            if action!='export': self.clear()
        except (OSError,ValueError,TypeError): messagebox.showwarning('MooBee',self.sw['error'])
        self.refresh()
    def refresh(self):
        w=self.words
        self.guide.config(text=w['steps'][self.route.current()])
        try: d=self.data()
        except (ValueError,PermissionError,TypeError): d=None
        self.metadata.config(text='')
        rows=self.app.recovery_sessions.export(True)['sessions'] if self.app.auth.get() else []
        last=rows[-1] if rows else None
        self.recent.config(text='\n'.join(f"#{r['id']} · {r['model']} · {w['routes'][ROUTES.index(r['route'])]} · {self.sw[r['status']]}" for r in rows[-5:]))
        self.session_status.config(text=f"{self.sw['status']}: #{last['id']} {self.sw[last['status']]} | {self.sw['count']}: {len(rows)}" if last else self.sw['empty'])
        self.route.config(state='disabled' if last and last['status']=='active' else 'readonly')
        if d is None: self.summary.config(text=w['no_scan']); return
        meta=firmware_evidence(self.current_report(),True)
        self.metadata.config(text=self.sw['metadata']+': '+', '.join(f'{label}: {self.sw[value]}' for label,value in zip(self.sw['fields'],meta.values())))
        vals=w['values']; values=[d['detected_model'] or vals['unknown'],self.app.status(d['connection']),vals[d['screen_observation']],w['yes'] if d['firmware_build_available'] else w['no'],vals[d['reference_model_comparison']],vals[d['firmware_compatibility']],vals[d['recovery_outcome']]]
        self.summary.config(text='\n'.join(f'{k}: {v}' for k,v in zip(w['labels'],values)))
    def open(self,url):
        if not self.app.auth.get(): return messagebox.showwarning('MooBee',self.words['no_scan'])
        webbrowser.open(url)
    def export(self):
        try: d=self.data()
        except (ValueError,PermissionError,TypeError): d=None
        if d is None: return messagebox.showwarning('MooBee',self.words['no_scan'])
        path=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','*.json')])
        if path:
            try:
                with open(path,'w',encoding='utf-8') as f: json.dump(d,f,indent=2)
            except OSError: messagebox.showerror('MooBee',self.words['error'])
