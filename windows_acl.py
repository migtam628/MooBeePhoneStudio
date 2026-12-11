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
  $kind = if ($root) { 'dir' } elseif ($item.Name -eq 'history.sqlite3-journal') { 'journal' } elseif ($item.Name -eq 'history.sqlite3-wal') { 'wal' } elseif ($item.Name -eq 'history.sqlite3-shm') { 'shm' } else { 'file' }
  $script:stage = $kind + '_owner'
  if ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $sid.Value) { throw 'Owner mismatch' }
  $script:stage = $kind + '_protection'
  if ($root -and -not $acl.AreAccessRulesProtected) { throw 'Inherited directory ACL' }
  $script:stage = $kind + '_rule_count'
  $rules = @($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
  if ($rules.Count -ne 1) { throw 'Unexpected access rules' }
  $r = $rules[0]
  $script:stage = $kind + '_principal'
  if ($r.IdentityReference.Value -ne $sid.Value) { throw 'Unexpected principal' }
  $script:stage = $kind + '_access_type'
  if ($r.AccessControlType -ne $allow) { throw 'Unexpected access type' }
  $script:stage = $kind + '_rights'
  if ($r.FileSystemRights -ne $full) { throw 'Unexpected rights' }
  $script:stage = $kind + '_propagation'
  if ($r.PropagationFlags -ne $none) { throw 'Unexpected propagation' }
  $script:stage = $kind + '_inheritance'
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
# Create only a missing database, with explicit owner and ACL at creation time.
# Never repair or replace an existing database or journal.
if ($env:MPS_CREATE_DATABASE -eq '1') {
  $db = [IO.FileInfo]::new([IO.Path]::Combine($path,'history.sqlite3'))
  if (-not $db.Exists) {
    $script:stage = 'create_file_acl'
    $fsacl = [Security.AccessControl.FileSecurity]::new()
    $fsacl.SetOwner($sid)
    $fsacl.SetAccessRuleProtection($true,$false)
    $fsacl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($sid,$full,$allow))
    $script:stage = 'create_file'
    $stream = [IO.FileStream]::new($db.FullName,[IO.FileMode]::CreateNew,$full,[IO.FileShare]::None,4096,[IO.FileOptions]::None,$fsacl)
    $stream.Dispose()
    $db.Refresh()
    CheckAcl $db $false
  }
}
'MPS_PRIVATE_OK'
} catch {
  Write-Output ('MPS_PRIVATE_FAIL:' + $script:stage)
  exit 1
}
'''


STAGES = frozenset(('drive','identity','ancestry','create_acl','create_directory',
                    'reparse','read_acl','acl_policy','entries','create_file_acl','create_file')) | frozenset(
    kind + '_' + check for kind in ('dir','file','journal','wal','shm')
    for check in ('owner','protection','rule_count','principal','access_type','rights','propagation','inheritance'))


def failure_stage(output):
    if not isinstance(output, str):
        return 'subprocess'
    match = re.fullmatch(r'MPS_PRIVATE_FAIL:([a-z_]+)', output.strip())
    return match.group(1) if match and match.group(1) in STAGES else 'subprocess'


def prepare_private_directory(directory, *, create_database=False):
    if os.name != 'nt':
        raise OSError('Windows ACL verification requires Windows')
    directory = Path(directory).absolute()
    if directory.drive.startswith('\\\\') or not directory.drive:
        raise PermissionError('Local drive required')
    try:
        exe = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
        result = subprocess.run([str(exe), '-NoProfile', '-NonInteractive', '-EncodedCommand',
                                 base64.b64encode(SCRIPT.encode('utf-16-le')).decode('ascii')],
                                env={**os.environ, 'MPS_PRIVATE_DIRECTORY': str(directory),
                                     'MPS_CREATE_DATABASE': '1' if create_database else '0'},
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
