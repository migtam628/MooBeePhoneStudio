"""Local-only, bounded owner-authorized recovery session tracking.

No raw reports, credentials, device identifiers or device commands are retained.
A completed session is a technician attestation, never an FRP state reading.
"""
from copy import deepcopy
from datetime import date
import re
from frp import assess, TARGET, normalize_model

LIMIT = 20
FIELDS = ('android', 'build', 'patch', 'baseband')


def firmware_evidence(report, authorized):
    a = assess(report, authorized)
    device = report['adb'][0] if a['detected_model'] == TARGET and a['connection'] == 'device' else {}
    result = {}
    for field in FIELDS:
        value = device.get(field)
        if value is None or value == '':
            result[field] = 'unavailable'
            continue
        valid = isinstance(value, str) and len(value) <= 128
        if valid and field == 'android':
            valid = re.fullmatch(r'[0-9]{1,2}(\.[0-9]{1,2}){0,2}', value) is not None
        elif valid and field == 'patch':
            try:
                valid = re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value) is not None and date.fromisoformat(value).year >= 2008
            except ValueError:
                valid = False
        elif valid:
            valid = re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}', value) is not None
        result[field] = 'format_valid' if valid else 'invalid_format'
    return result


class RecoverySessions:
    def __init__(self):
        self._rows = []
        self._next = 1
        self._start_epoch = None

    def clear(self):
        self._rows.clear()
        self._next = 1
        self._start_epoch = None

    def _authorized(self, authorized):
        if authorized is not True:
            self.clear()
            raise PermissionError('Current authorization required')

    def active(self, authorized):
        self._authorized(authorized)
        return deepcopy(self._rows[-1]) if self._rows and self._rows[-1]['status'] == 'active' else None

    def export(self, authorized):
        self._authorized(authorized)
        return {'schema': 'moobee.frp.sessions.v1', 'authorization_attested': True,
                'storage': 'session_only', 'sessions': deepcopy(self._rows),
                'frp_status': 'not_determined', 'frp_removed': False, 'device_modified': False}

    def start(self, report, authorized, *, epoch, route='account', reference_model=''):
        self._authorized(authorized)
        if self.active(True):
            raise ValueError('An active session already exists')
        if type(epoch) is not int or epoch < 0 or (reference_model and not normalize_model(reference_model)):
            raise ValueError('Invalid evidence revision or reference model')
        a = assess(report, True, route=route, reference_model=reference_model)
        if (a['detected_model'] != TARGET or a['screen_observation'] != 'google_verification'
                or a['reference_model_comparison'] == 'model_mismatch'):
            raise ValueError('Target model and observed verification required')
        row = {'id': self._next, 'model': TARGET, 'route': route, 'status': 'active',
               'initial_connection': a['connection'], 'initial_observation': 'google_verification',
               'outcome': 'pending'}
        self._start_epoch = epoch
        self._next += 1
        self._rows = (self._rows + [row])[-LIMIT:]
        return deepcopy(row)

    def finish(self, report, authorized, *, epoch, checks, route, reference_model=''):
        self._authorized(authorized)
        active = self.active(True)
        if (not active or route != active['route'] or type(epoch) is not int or epoch <= self._start_epoch
                or (reference_model and not normalize_model(reference_model))):
            raise ValueError('Active recovery route required')
        a = assess(report, True, route=route, checks=checks, reference_model=reference_model)
        if (a['recovery_outcome'] != 'technician_reported_setup_complete'
                or a['reference_model_comparison'] == 'model_mismatch'):
            raise ValueError('Post-recovery evidence incomplete')
        self._start_epoch = None
        self._rows[-1].update(status='completed', outcome=a['recovery_outcome'])
        return deepcopy(self._rows[-1])

    def cancel(self, authorized):
        self._authorized(authorized)
        if not self.active(True):
            raise ValueError('No active session')
        self._start_epoch = None
        self._rows[-1].update(status='cancelled', outcome='pending')
        return deepcopy(self._rows[-1])
