import unittest
from frp_lab import simulate, ROUTES, SCENARIOS
from frp_lab_panel import WORDS

class LabTests(unittest.TestCase):
    def test_success_all_routes_is_simulated(self):
        for route in ROUTES:
            with self.subTest(route=route):
                report = simulate(route,'official_success',authorized=True).report()
                self.assertEqual(report['outcome'],'simulated_success')
                self.assertTrue(report['simulation_only'])
                for field in ('physical_device_contacted','frp_removed','device_modified','physical_recovery_verified'):
                    self.assertIs(report[field],False)
    def test_route_specific_failures(self):
        for route, scenario in zip(ROUTES,SCENARIOS[1:4]):
            self.assertEqual(simulate(route,scenario,authorized=True).outcome,'simulated_recovery_blocked')
            for other in set(ROUTES)-{route}:
                with self.assertRaises(ValueError): simulate(other,scenario,authorized=True)
    def test_verification_returns_not_success(self):
        for route in ROUTES:
            r = simulate(route,'verification_returns',authorized=True)
            self.assertEqual(r.outcome,'simulated_recovery_incomplete')
            self.assertEqual(r.states[-1],'verification_observed_again')
    def test_invalid_authorization(self):
        for value in (False,None,1,'yes'):
            with self.assertRaises(PermissionError): simulate('account','official_success',authorized=value)
    def test_unknown_inputs(self):
        for route,scenario in [('other','official_success'),('account','other')]:
            with self.assertRaises(ValueError): simulate(route,scenario,authorized=True)
    def test_localization_complete(self):
        self.assertEqual(WORDS['en'].keys(),WORDS['es'].keys())
        for route in ROUTES:
            for scenario in SCENARIOS:
                try: r=simulate(route,scenario,authorized=True)
                except ValueError: continue
                for language in WORDS.values():
                    for key in (r.outcome,*r.states): self.assertTrue(language[key])

if __name__=='__main__': unittest.main()
