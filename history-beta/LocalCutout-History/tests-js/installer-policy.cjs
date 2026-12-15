const fs=require('node:fs');const assert=require('node:assert/strict');
const s=fs.readFileSync(process.argv[2],'utf8');
// Packaging policies: an upgrade never chooses a second folder; a clean uninstall
// removes only app-owned data under the validated installed root.
assert(s.includes('Function UpgradeDirectoryPre'));
assert(s.includes('ReadRegStr $ExistingDir HKCU "Software\\LocalCutoutGPUBeta" "InstallDir"'));
assert(s.includes('UninstPage custom un.CleanupPage un.CleanupLeave'));
assert(s.includes('StrCmp $CleanupData ${BST_CHECKED}'));
assert(s.includes('uninstall-data.ps1')&&s.includes('-InstallDirectory')); 
assert(!s.includes('RMDir /r "$INSTDIR"'));
assert(!s.includes('Delete "$PROFILE'));
console.log('Installer upgrade/cleanup policies passed');
