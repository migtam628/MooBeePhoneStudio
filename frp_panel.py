"""Bilingual FRP assessment panel, integrated with existing authorized scans."""
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import webbrowser
from frp import assess, CHECKS, ROUTES, RESOURCES, SCREENS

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

class FrpPanel(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent,padding=10); self.app=app; self.words=WORDS[app.lang.get()]
        w=self.words
        ttk.Label(self,text=w['intro'],wraplength=750).pack(anchor='w')
        row=ttk.Frame(self); row.pack(fill='x',pady=5)
        ttk.Label(row,text=w['reference']).pack(side='left')
        self.reference=tk.StringVar(value=''); ttk.Entry(row,textvariable=self.reference,width=18).pack(side='left',padx=5)
        ttk.Label(row,text=w['route']).pack(side='left',padx=5)
        self.route=ttk.Combobox(row,values=w['routes'],state='readonly',width=25); self.route.current(0); self.route.pack(side='left')
        self.guide=ttk.Label(self,wraplength=750); self.guide.pack(anchor='w',pady=4)
        self.summary=ttk.Label(self,wraplength=750,justify='left'); self.summary.pack(anchor='w',pady=4)
        links=ttk.Frame(self); links.pack(fill='x')
        for i,(key,url) in enumerate(RESOURCES.items()):
            ttk.Button(links,text=w['links'][i],command=lambda u=url:self.open(u)).grid(row=i//3,column=i%3,sticky='w',padx=2,pady=2)
        self.checks={key:tk.BooleanVar(value=False) for key in CHECKS}
        for i,key in enumerate(CHECKS): ttk.Checkbutton(self,text=w['checks'][i],variable=self.checks[key],command=self.refresh).pack(anchor='w')
        ttk.Label(self,text=w['warning'],wraplength=750).pack(anchor='w',pady=5)
        bar=ttk.Frame(self); bar.pack(fill='x'); ttk.Button(bar,text=w['refresh'],command=self.refresh).pack(side='left'); ttk.Button(bar,text=w['export'],command=self.export).pack(side='left',padx=5)
        self.reference.trace_add('write',lambda *_:self.refresh()); self.route.bind('<<ComboboxSelected>>',lambda _:self.clear())
        self.refresh()
    def clear(self):
        for item in self.checks.values(): item.set(False)
        self.refresh()
    def data(self):
        a=self.app
        if not a.auth.get() or a.busy or a.result is None: return None
        from engine import report
        return assess(report(a.result,a.model.get(),SCREENS[a.observed],True),True,reference_model=self.reference.get(),route=ROUTES[self.route.current()],checks={k:v.get() for k,v in self.checks.items()})
    def refresh(self):
        w=self.words
        self.guide.config(text=w['steps'][self.route.current()])
        try: d=self.data()
        except (ValueError,PermissionError,TypeError): d=None
        if d is None: self.summary.config(text=w['no_scan']); return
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
