"""Experimental private Windows SQLite directory guard. No live records by default.
Only explicit lab callers use this; a failed check never opens the database.
"""
import os
import base64
import re
from pathlib import Path
import subprocess

# Fixed script; paths travel only via the environment, never as PowerShell code.
SCRIPT = r'''
$ErrorActionPreference = 'Stop'
$script:stage = 'drive'
try {
$path = [IO.Path]::GetFullPath($env:MPS_PRIVATE_DIRECTORY)
$drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($path))
if (-not $drive.IsReady -or $drive.DriveType -ne [IO.DriveType]::Fixed -or $drive.DriveFormat -ne 'NTFS') { throw 'Local fixed NTFS drive required' }
$script:stage = 'identity'
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User
$full = [Security.AccessControl.FileSystemRights]::FullControl
$inherit = [Security.AccessControl.InheritanceFlags]'ContainerInherit, ObjectInherit'
$none = [Security.AccessControl.PropagationFlags]::None
$allow = [Security.AccessControl.AccessControlType]::Allow
function NoReparse([IO.FileSystemInfo]$item) {
  if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Reparse point' }
}
function CheckAcl([IO.FileSystemInfo]$item, [bool]$root) {
  $script:stage = 'reparse'
  NoReparse $item
  $script:stage = 'read_acl'
  $acl = $item.GetAccessControl()
  $script:stage = 'acl_policy'
  if ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $sid.Value) { throw 'Owner mismatch' }
  if ($root -and -not $acl.AreAccessRulesProtected) { throw 'Inherited directory ACL' }
  $rules = @($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
  if ($rules.Count -ne 1) { throw 'Unexpected access rules' }
  $r = $rules[0]
  if ($r.IdentityReference.Value -ne $sid.Value -or $r.AccessControlType -ne $allow -or $r.FileSystemRights -ne $full -or $r.PropagationFlags -ne $none) { throw 'Unexpected access rule' }
  if ($root -and ($r.IsInherited -or $r.InheritanceFlags -ne $inherit)) { throw 'Unexpected directory inheritance' }
}
$script:stage = 'ancestry'
$dir = [IO.DirectoryInfo]::new($path)
if ($null -eq $dir.Parent -or -not $dir.Parent.Exists) { throw 'Existing parent required' }
# Reject junctions/symlinks in the full existing ancestry. This is not protection
# against a hostile administrator or another process running as the same user.
for ($parent = $dir.Parent; $null -ne $parent; $parent = $parent.Parent) { NoReparse $parent }
if (-not $dir.Exists) {
  if ([IO.File]::Exists($path)) { throw 'Not a directory' }
  $script:stage = 'create_acl'
  $acl = [Security.AccessControl.DirectorySecurity]::new()
  $acl.SetOwner($sid)
  $acl.SetAccessRuleProtection($true,$false)
  $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($sid,$full,$inherit,$none,$allow))
  # Windows PowerShell/.NET Framework overload creates with the ACL, not chmod after creation.
  $script:stage = 'create_directory'
  $dir = [IO.Directory]::CreateDirectory($path,$acl)
}
CheckAcl $dir $true
$script:stage = 'entries'
foreach ($entry in $dir.GetFileSystemInfos()) {
  $script:stage = 'entries'
  if ($entry -isnot [IO.FileInfo] -or $entry.Name -notin @('history.sqlite3','history.sqlite3-journal','history.sqlite3-wal','history.sqlite3-shm')) { throw 'Unexpected entry' }
  CheckAcl $entry $false
}
'MPS_PRIVATE_OK'
} catch {
  Write-Output ('MPS_PRIVATE_FAIL:' + $script:stage)
  exit 1
}
'''


STAGES = frozenset(('drive','identity','ancestry','create_acl','create_directory',
                    'reparse','read_acl','acl_policy','entries'))


def failure_stage(output):
    if not isinstance(output, str):
        return 'subprocess'
    match = re.fullmatch(r'MPS_PRIVATE_FAIL:([a-z_]+)', output.strip())
    return match.group(1) if match and match.group(1) in STAGES else 'subprocess'


def prepare_private_directory(directory):
    if os.name != 'nt':
        raise OSError('Windows ACL verification requires Windows')
    directory = Path(directory).absolute()
    if directory.drive.startswith('\\\\') or not directory.drive:
        raise PermissionError('Local drive required')
    try:
        exe = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
        result = subprocess.run([str(exe), '-NoProfile', '-NonInteractive', '-EncodedCommand',
                                 base64.b64encode(SCRIPT.encode('utf-16-le')).decode('ascii')],
                                env={**os.environ, 'MPS_PRIVATE_DIRECTORY': str(directory)},
                                capture_output=True, text=True, timeout=20, check=True)
        if result.stdout.strip() != 'MPS_PRIVATE_OK':
            raise PermissionError('Private ACL not verified')
        for path in directory.iterdir():
            if not path.is_file() or path.is_symlink() or path.stat().st_nlink != 1:
                raise PermissionError('Unexpected link or entry')
    except subprocess.CalledProcessError as exc:
        raise PermissionError('Windows private storage verification failed: ' + failure_stage(exc.stdout)) from None
    except (OSError, KeyError, subprocess.SubprocessError, ValueError):
        raise PermissionError('Windows private storage verification failed: local_check') from None
    return directory
