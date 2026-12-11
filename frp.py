"""Owner-authorized FRP case assessment; no device commands or credentials."""
import argparse
import json
import re
from pathlib import Path
from acceptance import review, MAX_BYTES

TARGET = 'SM-A135U'
RESOURCES = {
    'account': 'https://accounts.google.com/signin/recovery',
    'protection': 'https://support.google.com/android/answer/9459346',
    'samsung': 'https://www.samsung.com/us/support/answer/ANS10003349/',
    'service': 'https://www.samsung.com/us/support/service/',
    'enterprise': 'https://support.google.com/work/android/answer/14549362',
}
ROUTES = ('account', 'service', 'enterprise')
SCREENS = ('unknown', 'google_verification', 'normal_setup_or_unlocked', 'other')
CHECKS = ('same_device', 'official_recovery', 'setup_completed', 'home_screen')


def normalize_model(value):
    if not isinstance(value, str):
        return None
    value = value.strip().upper().replace('_', '-')
    return value if re.fullmatch(r'SM-[A-Z0-9]{4,10}', value) else None


def assess(report, authorized, *, reference_model='', route='account', checks=None):
    if authorized is not True:
        raise PermissionError('Owner authorization required')
    review(report)
    if route not in ROUTES:
        raise ValueError('Unknown recovery route')
    checks = {} if checks is None else checks
    if not isinstance(checks, dict) or any(k not in CHECKS or type(v) is not bool for k,v in checks.items()):
        raise ValueError('Invalid verification checklist')
    entries = report['adb']
    device = entries[0] if len(entries) == 1 else None
    model = normalize_model(device.get('model')) if device else None
    state = device.get('state') if device else None
    if state not in ('device','sideload','recovery','unauthorized','offline','bootloader','no permissions'):
        state = 'unknown'
    observation = report.get('technician_observation', 'unknown')
    if observation not in SCREENS:
        observation = 'unknown'
    reference = normalize_model(reference_model)
    match = 'unknown' if not model or not reference else 'model_match_only' if model == reference else 'model_mismatch'
    # Never treat a model match as signed firmware or carrier/build compatibility.
    firmware_available = bool(device and state == 'device' and isinstance(device.get('build'), str) and device['build'].strip())
    outcome = 'pending'
    if observation == 'google_verification':
        outcome = 'verification_observed'
    elif (model == TARGET and state == 'device' and observation == 'normal_setup_or_unlocked'
          and match != 'model_mismatch' and (not reference_model or reference is not None)
          and all(checks.get(k) is True for k in CHECKS)):
        outcome = 'technician_reported_setup_complete'
    return {'schema': 'moobee.frp.assessment.v1', 'authorization_attested': True,
            'detected_model': model, 'target_model': TARGET, 'connection': state,
            'identity_evidence': 'single_adb_record' if model else 'insufficient_or_ambiguous',
            'screen_observation': observation, 'firmware_build_available': firmware_available,
            'reference_model_comparison': match, 'firmware_compatibility': 'not_verified',
            'recovery_route': route, 'checklist': {k: checks.get(k,False) for k in CHECKS},
            'recovery_outcome': outcome, 'frp_status': 'not_determined',
            'frp_removed': False, 'device_modified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('--authorized', action='store_true')
    parser.add_argument('--reference-model', default='')
    parser.add_argument('--route', choices=ROUTES, default='account')
    args = parser.parse_args()
    try:
        with args.report.open('rb') as f:
            raw = f.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:
            raise ValueError('oversized')
        result = assess(json.loads(raw), args.authorized, reference_model=args.reference_model, route=args.route)
    except (OSError, ValueError, TypeError, RecursionError):
        print('Assessment rejected: authorization or report invalid.')
        return 2
    print(json.dumps(result, indent=2))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
