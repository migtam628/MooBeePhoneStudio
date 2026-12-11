"""Standalone synthetic exercise UI. No device or external package operations."""
import tkinter as tk
from tkinter import ttk
from frp_lab import simulate, ROUTES, SCENARIOS

WORDS = {
    'en': {'title':'FRP Lab (simulation)', 'notice':'Synthetic scenarios only. No phone access or security changes. Results never establish physical recovery.', 'route':'Official recovery route', 'scenario':'Synthetic scenario', 'run':'Run simulation', 'clear':'Clear result', 'auth':'Confirm owner authorization in the main window.', 'invalid':'Select a scenario matching the route.', 'account':'Google account', 'service':'Samsung service', 'enterprise':'Enterprise administrator', 'official_success':'Official recovery succeeds', 'credentials_rejected':'Account recovery rejected', 'service_declined':'Service recovery declined', 'enterprise_unavailable':'Administrator unavailable', 'verification_returns':'Verification returns after setup', 'verification_observed':'Verification observed', 'official_route_selected':'Official route selected', 'synthetic_authorization_accepted':'Synthetic authorization accepted', 'synthetic_setup_complete':'Synthetic setup complete', 'synthetic_recheck_passed':'Synthetic recheck passed', 'verification_observed_again':'Verification observed again', 'synthetic_authorization_unavailable':'Synthetic authorization unavailable', 'verification_remains':'Verification remains', 'simulated_success':'SIMULATED SUCCESS', 'simulated_recovery_incomplete':'SIMULATED INCOMPLETE', 'simulated_recovery_blocked':'SIMULATED BLOCKED'},
    'es': {'title':'Laboratorio FRP (simulación)', 'notice':'Solo escenarios simulados. Sin acceso al teléfono ni cambios de seguridad. No confirma recuperación física.', 'route':'Ruta oficial de recuperación', 'scenario':'Escenario simulado', 'run':'Ejecutar simulación', 'clear':'Borrar resultado', 'auth':'Confirme la autorización en la ventana principal.', 'invalid':'Seleccione un escenario correspondiente a la ruta.', 'account':'Cuenta Google', 'service':'Servicio Samsung', 'enterprise':'Administrador empresarial', 'official_success':'Recuperación oficial exitosa', 'credentials_rejected':'Recuperación de cuenta rechazada', 'service_declined':'Servicio rechazado', 'enterprise_unavailable':'Administrador no disponible', 'verification_returns':'Regresa la verificación después de configurar', 'verification_observed':'Verificación observada', 'official_route_selected':'Ruta oficial seleccionada', 'synthetic_authorization_accepted':'Autorización simulada aceptada', 'synthetic_setup_complete':'Configuración simulada completa', 'synthetic_recheck_passed':'Revisión simulada exitosa', 'verification_observed_again':'Verificación observada nuevamente', 'synthetic_authorization_unavailable':'Autorización simulada no disponible', 'verification_remains':'Verificación permanece', 'simulated_success':'ÉXITO SIMULADO', 'simulated_recovery_incomplete':'RECUPERACIÓN SIMULADA INCOMPLETA', 'simulated_recovery_blocked':'RECUPERACIÓN SIMULADA BLOQUEADA'},
}

class LabPanel(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        self.app = app
        self.words = WORDS[app.lang.get()]
        w = self.words
        self.result = None
        ttk.Label(self,text=w['notice'],wraplength=650).pack(anchor='w',pady=(0,12))
        ttk.Label(self,text=w['route']).pack(anchor='w')
        self.route = ttk.Combobox(self,values=[w[k] for k in ROUTES],state='readonly',width=45)
        self.route.current(0); self.route.pack(anchor='w',pady=(0,8))
        ttk.Label(self,text=w['scenario']).pack(anchor='w')
        self.scenario = ttk.Combobox(self,values=[w[k] for k in SCENARIOS],state='readonly',width=55)
        self.scenario.current(0); self.scenario.pack(anchor='w',pady=(0,8))
        bar = ttk.Frame(self); bar.pack(fill='x')
        ttk.Button(bar,text=w['run'],command=self.run).pack(side='left')
        ttk.Button(bar,text=w['clear'],command=self.clear).pack(side='left',padx=8)
        self.output = tk.StringVar(value='')
        ttk.Label(self,textvariable=self.output,wraplength=650,justify='left').pack(anchor='w',pady=10)

    def clear(self):
        self.result = None
        self.output.set('')

    def run(self):
        self.clear()
        if not self.app.auth.get():
            self.output.set(self.words['auth']); return
        try:
            ri, si = self.route.current(), self.scenario.current()
            if ri < 0 or si < 0: raise ValueError('Invalid selection')
            self.result = simulate(ROUTES[ri], SCENARIOS[si], authorized=True)
        except ValueError:
            self.output.set(self.words['invalid']); return
        self.output.set('\n'.join([self.words[self.result.outcome]] + [self.words[s] for s in self.result.states]))
