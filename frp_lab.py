"""Synthetic FRP recovery scenarios. No phone access, commands, accounts or files."""
from dataclasses import dataclass

ROUTES = ('account', 'service', 'enterprise')
SCENARIOS = ('official_success', 'credentials_rejected', 'service_declined',
             'enterprise_unavailable', 'verification_returns')

@dataclass(frozen=True)
class LabResult:
    route: str
    scenario: str
    states: tuple
    outcome: str

    def report(self):
        return {'schema': 'moobee.frp.lab.v1', 'simulation_only': True,
                'route': self.route, 'scenario': self.scenario,
                'states': list(self.states), 'outcome': self.outcome,
                'physical_device_contacted': False, 'frp_removed': False,
                'device_modified': False, 'physical_recovery_verified': False}


def simulate(route, scenario, *, authorized):
    """Evaluate predefined fictional events, never accept credentials or commands."""
    if authorized is not True:
        raise PermissionError('Lab authorization required')
    if route not in ROUTES or scenario not in SCENARIOS:
        raise ValueError('Unknown simulation input')
    specific = {'credentials_rejected': 'account', 'service_declined': 'service',
                'enterprise_unavailable': 'enterprise'}
    if scenario in specific and route != specific[scenario]:
        raise ValueError('Scenario does not match recovery route')
    states = ('verification_observed', 'official_route_selected')
    if scenario == 'official_success':
        states += ('synthetic_authorization_accepted', 'synthetic_setup_complete', 'synthetic_recheck_passed')
        outcome = 'simulated_success'
    elif scenario == 'verification_returns':
        states += ('synthetic_authorization_accepted', 'synthetic_setup_complete', 'verification_observed_again')
        outcome = 'simulated_recovery_incomplete'
    else:
        states += ('synthetic_authorization_unavailable', 'verification_remains')
        outcome = 'simulated_recovery_blocked'
    return LabResult(route, scenario, states, outcome)
