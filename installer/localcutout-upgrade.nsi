Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "FileFunc.nsh"
!include "x64.nsh"
!include "WinVer.nsh"
!include "nsDialogs.nsh"
Var ExistingDir
Var Legacy
Var WelcomeMessage
Var CleanupData
Var CleanupCheckbox
Var CleanupVisited
Var CleanupDialog
Var UninstallSummary

Name "LocalCutout 2.0"
!ifdef OFFLINE
OutFile "../deliverables/LocalCutout-2.0-Windows-x64-Offline-Setup.exe"
!else ifdef UPGRADE_ONLY
OutFile "../deliverables/LocalCutout-2.0-Windows-x64-Update.exe"
!else
OutFile "../deliverables/LocalCutout-2.0-Windows-x64-Setup.exe"
!endif
InstallDir "$LOCALAPPDATA\Programs\LocalCutout"
InstallDirRegKey HKCU "Software\LocalCutoutGPUBeta" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
SetCompressorDictSize 8
ShowInstDetails hide
BrandingText "LocalCutout  /  by plxsd"
VIProductVersion "2.0.0.0"
VIAddVersionKey /LANG=1033 "ProductName" "LocalCutout"
VIAddVersionKey /LANG=1033 "FileDescription" "LocalCutout Setup"
VIAddVersionKey /LANG=1033 "FileVersion" "2.0"
VIAddVersionKey /LANG=1033 "LegalCopyright" "Copyright (c) 2026 plxsd; third-party notices included"

VIAddVersionKey /LANG=1033 "CompanyName" "plxsd"
!define MUI_ICON "../history-beta/LocalCutout-History/cutout.ico"
!define MUI_UNICON "../history-beta/LocalCutout-History/cutout.ico"
!define MUI_WELCOMEFINISHPAGE_BITMAP "sidebar.bmp"
!define MUI_HEADER_TRANSPARENT_TEXT
!define MUI_BGCOLOR "FFFFFF"
!define MUI_TEXTCOLOR "152F51"
!define MUI_INSTFILESPAGE_COLORS "234F86 F2F7FF"
!define MUI_CUSTOMFUNCTION_GUIINIT BrandControls
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Set up LocalCutout"
!define MUI_WELCOMEPAGE_TEXT "$WelcomeMessage"
!define MUI_DIRECTORYPAGE_TEXT_TOP "Choose a dedicated folder on a local drive. Allow 2 GB for LocalCutout and its cache."
!insertmacro MUI_PAGE_WELCOME
!define MUI_PAGE_CUSTOMFUNCTION_PRE UpgradeDirectoryPre
!define MUI_PAGE_CUSTOMFUNCTION_SHOW BrandDirectory
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE VerifyDirectory
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "LocalCutout is ready to launch"
!define MUI_FINISHPAGE_TEXT "Launch LocalCutout to start background preparation. Double-click its tray icon to select images.$\r$\nKeep LocalCutout running while using Photoshop.$\r$\n$\r$\nOptional Photoshop plugin: open Plugins in LocalCutout to check compatibility and save the included CCX."
!ifdef SUPPORT_URL
!define MUI_FINISHPAGE_LINK "Support plxsd"
!define MUI_FINISHPAGE_LINK_LOCATION "${SUPPORT_URL}"
!define MUI_FINISHPAGE_LINK_COLOR "095BEE"
!endif
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "Launch LocalCutout"
!define MUI_FINISHPAGE_RUN_FUNCTION LaunchApp
!insertmacro MUI_PAGE_FINISH
UninstPage custom un.CleanupPage un.CleanupLeave
!define MUI_UNCONFIRMPAGE_TEXT_TOP "$UninstallSummary"
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

 ; Clip native controls to a pill using their actual DPI-scaled bounds.
!macro RoundedControl parent id
  GetDlgItem $0 ${parent} ${id}
  ${If} $0 != 0
    System::Alloc 16
    Pop $1
    System::Call 'user32::GetClientRect(p r0, p r1) i.r2'
    ${If} $2 != 0
      System::Call '*$1(i, i, i.r2, i.r3)'
      IntOp $2 $2 + 1
      IntOp $3 $3 + 1
      System::Call 'gdi32::CreateRoundRectRgn(i 0,i 0,i r2,i r3,i r3,i r3) p.r4'
      ${If} $4 != 0
        System::Call 'user32::SetWindowRgn(p r0,p r4,i 1) i.r2'
        ${If} $2 == 0
          System::Call 'gdi32::DeleteObject(p r4)'
        ${EndIf}
      ${EndIf}
    ${EndIf}
    System::Free $1
  ${EndIf}
!macroend

Function BrandControls
  System::Store S
  SetCtlColors $HWNDPARENT 153B70 FFFFFF
  !insertmacro RoundedControl $HWNDPARENT 1
  !insertmacro RoundedControl $HWNDPARENT 2
  !insertmacro RoundedControl $HWNDPARENT 3
  System::Store L
FunctionEnd

Function BrandDirectory
  System::Store S
  FindWindow $5 "#32770" "" $HWNDPARENT
  ${If} $5 != 0
    !insertmacro RoundedControl $5 1001
  ${EndIf}
  System::Store L
FunctionEnd

!macro CheckRunning Prefix
Function ${Prefix}CheckRunning
  System::Call 'kernel32::CreateMutexW(p 0, i 0, w "Local\LocalCutoutDesktopBetaLauncher") p.r0 ?e'
  Pop $1
  System::Call 'kernel32::CloseHandle(p r0)'
  ${If} $1 == 183
    MessageBox MB_ICONEXCLAMATION "Quit LocalCutout Desktop from the tray first." /SD IDOK
    Abort
  ${EndIf}
  System::Call 'kernel32::CreateMutexW(p 0, i 0, w "Local\LocalCutoutGPUBetaLauncher") p.r0 ?e'
  Pop $1
  System::Call 'kernel32::CloseHandle(p r0)'
  ${If} $1 == 183
    MessageBox MB_ICONEXCLAMATION "Quit LocalCutout from the system tray before continuing." /SD IDOK
    Abort
  ${EndIf}
FunctionEnd
!macroend
!insertmacro CheckRunning ""
!insertmacro CheckRunning "un."

Function .onInit
  SetShellVarContext current
  StrCpy $ExistingDir ""
!ifdef OFFLINE
  StrCpy $WelcomeMessage "LocalCutout 2.0  /  CPU$\r$\n$\r$\nRemove backgrounds on this computer. The runtime and BiRefNet Lite are included. The default model works offline.$\r$\n$\r$\nChoose a folder on the next screen. You can add the Photoshop plugin after setup."
!else
  StrCpy $WelcomeMessage "LocalCutout 2.0  /  CPU$\r$\n$\r$\nRemove backgrounds on this computer. First launch requires an internet connection (about 224 MB).$\r$\n$\r$\nChoose a folder on the next screen. You can add the Photoshop plugin after setup."
!endif
  ReadRegStr $ExistingDir HKCU "Software\LocalCutoutGPUBeta" "InstallDir"
  ${If} $ExistingDir != ""
    IfFileExists "$ExistingDir\.localcutout-gpu-install" registered_valid registered_missing
    registered_valid:
      StrCpy $INSTDIR $ExistingDir
      StrCpy $WelcomeMessage "Update LocalCutout in place:$\r$\n$ExistingDir$\r$\n$\r$\nYour local data, history and preferences will be kept. Quit LocalCutout from the tray before continuing."
      Goto registered_done
    registered_missing:
      StrCpy $ExistingDir ""
    registered_done:
  ${EndIf}
  StrCpy $Legacy 0
!ifndef UPGRADE_ONLY
  ${If} $ExistingDir == ""
    StrCpy $INSTDIR "$LOCALAPPDATA\Programs\LocalCutout"
    ReadRegStr $2 HKCU "Software\LocalCutoutDesktopBeta" "InstallDir"
    ${If} $2 != ""
      IfFileExists "$2\.localcutout-desktop-install" 0 legacy_done
      IfFileExists "$2\Launch.vbs" 0 legacy_done
      StrCpy $Legacy 1
      StrCpy $ExistingDir $2
      StrCpy $INSTDIR $2
      StrCpy $WelcomeMessage "Updating LocalCutout:$\r$\n$2$\r$\n$\r$\nYour data will be kept. The old runtime will be saved as runtime-beta1-backup."
      legacy_done:
    ${EndIf}
  ${EndIf}
!endif
!ifdef UPGRADE_ONLY
  ${If} $ExistingDir == ""
    MessageBox MB_ICONSTOP "No compatible installation found. Run the full LocalCutout installer." /SD IDOK
    Abort
  ${EndIf}
  IfFileExists "$ExistingDir\runtime\python.exe" 0 update_runtime_missing
  IfFileExists "$ExistingDir\runtime\Lib\site-packages\onnxruntime_directml-1.24.4.dist-info\METADATA" update_runtime_ok update_runtime_missing
  update_runtime_missing:
    MessageBox MB_ICONSTOP "Incomplete runtime. Use the full installer." /SD IDOK
    Abort
  update_runtime_ok:
!endif
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "Windows 10 or 11 x64 required." /SD IDOK
    Abort
  ${EndIf}
  ${IfNot} ${AtLeastWin10}
    MessageBox MB_ICONSTOP "Windows 10 or later required." /SD IDOK
    Abort
  ${EndIf}
  Call CheckRunning
FunctionEnd

Function UpgradeDirectoryPre
  ${If} $ExistingDir != ""
    StrCpy $INSTDIR $ExistingDir
    Abort ; Skip choosing a second folder during an ordinary upgrade.
  ${EndIf}
FunctionEnd

Function VerifyDirectory
  ${GetRoot} "$INSTDIR" $0
  ${If} $INSTDIR == $0
    MessageBox MB_ICONEXCLAMATION "Choose a dedicated folder, not a drive root." /SD IDOK
    Abort
  ${EndIf}
  StrCpy $0 $INSTDIR 2
  ${If} $0 == "\\"
    MessageBox MB_ICONEXCLAMATION "Choose a local drive." /SD IDOK
    Abort
  ${EndIf}
  ; Reject unrelated nonempty folders to protect user files.
  IfFileExists "$INSTDIR\.localcutout-gpu-install" directory_writable
  ${If} $Legacy == 1
    ${AndIf} $INSTDIR == $ExistingDir
    IfFileExists "$INSTDIR\.localcutout-desktop-install" directory_writable
  ${EndIf}
  FindFirst $0 $1 "$INSTDIR\*"
  directory_scan:
    ${If} $1 == ""
      Goto directory_empty
    ${EndIf}
    ${If} $1 != "."
    ${AndIf} $1 != ".."
      FindClose $0
      MessageBox MB_ICONEXCLAMATION "Choose an empty folder or an existing LocalCutout installation." /SD IDOK
      Abort
    ${EndIf}
    FindNext $0 $1
    Goto directory_scan
  directory_empty:
    FindClose $0
  directory_writable:
  ClearErrors
  CreateDirectory "$INSTDIR"
  FileOpen $0 "$INSTDIR\.cutout-write-check" w
  ${If} ${Errors}
    MessageBox MB_ICONEXCLAMATION "Choose a folder with write access." /SD IDOK
    Abort
  ${EndIf}
  FileClose $0
  Delete "$INSTDIR\.cutout-write-check"
FunctionEnd

Function LaunchApp
  ExecShell "open" "$SYSDIR\wscript.exe" '$\"$INSTDIR\Launch.vbs$\"'
FunctionEnd

Section "LocalCutout and runtime" SEC_MAIN
  SectionIn RO
  ${If} $ExistingDir != ""
    StrCpy $INSTDIR $ExistingDir
  ${EndIf}
  ; Model storage is needed only if absent; do not reserve it again on upgrades.
  Call CheckRunning
  Call VerifyDirectory
  SetOutPath "$INSTDIR"
  SetOverwrite on
  ${If} $Legacy == 1
    IfFileExists "$INSTDIR\runtime-beta1-backup" backup_done
    IfFileExists "$INSTDIR\runtime" 0 backup_done
    ClearErrors
    Rename "$INSTDIR\runtime" "$INSTDIR\runtime-beta1-backup"
    ${If} ${Errors}
      MessageBox MB_ICONSTOP "Old runtime is in use. Quit LocalCutout and retry." /SD IDOK
      Abort
    ${EndIf}
    backup_done:
  ${EndIf}
  Delete "$INSTDIR\LocalCutout-PS-1.8.ccx"
  File /oname=LocalCutout-PS-2.0.ccx "../LocalCutout-PS-2.0.ccx"
!ifdef OFFLINE
  File "../../BiRefNet-LICENSE.txt"
  SetOutPath "$INSTDIR\data\models-cache\models\birefnet-general-lite"
  File /oname=birefnet-general-lite.onnx "../../lite.onnx"
  SetOutPath "$INSTDIR"
!endif
  Delete "$INSTDIR\Plugin-Install-Help.ps1"
  Delete "$INSTDIR\LocalCutout-PS-1.6.ccx"
  Delete "$INSTDIR\LocalCutout-PS-1.7.ccx"
  ; Runtime and Python dependencies are embedded; the model is separate.
  File "../history-beta/LocalCutout-History/Launch.vbs"
  File "../history-beta/LocalCutout-History/Launch-Debug.cmd"
  File "../history-beta/LocalCutout-History/launcher.ps1"
  File "../history-beta/LocalCutout-History/uninstall-data.ps1"
  File "../history-beta/LocalCutout-History/portable_bootstrap.py"
  File "../history-beta/LocalCutout-History/run.py"
  File "../history-beta/LocalCutout-History/cutout.ico"
  File "../history-beta/LocalCutout-History/tray.ico"
  File /oname=LocalCutout-glass.ico "../history-beta/LocalCutout-History/cutout.ico"
  File "../history-beta/LocalCutout-History/README.md"
  File "../history-beta/LocalCutout-History/START_HERE.html"
  File "../history-beta/LocalCutout-History/VALIDATION.md"
  File "../history-beta/LocalCutout-History/THIRD_PARTY_NOTICES.md"
  File "../history-beta/LocalCutout-History/LICENSE-VC-RUNTIME.rtf"
  File "../history-beta/LocalCutout-History/RUNTIME_MANIFEST.json"
  File "../history-beta/LocalCutout-History/requirements.txt"
  SetOutPath "$INSTDIR\app"
  File /r /x "__pycache__" /x "*.pyc" "../history-beta/LocalCutout-History/app/*"
!ifndef UPGRADE_ONLY
  SetOutPath "$INSTDIR\runtime"
  File /r "../history-beta/LocalCutout-History/runtime/*"
!endif
  SetOutPath "$INSTDIR"
  FileOpen $0 "$INSTDIR\.localcutout-gpu-install" w
  FileWrite $0 "LocalCutout GPU Beta 2.0"
  FileClose $0
  CreateDirectory "$INSTDIR\data"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  ${If} $Legacy == 1
    DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\LocalCutoutDesktopBeta"
    DeleteRegKey HKCU "Software\LocalCutoutDesktopBeta"
    Delete "$INSTDIR\.localcutout-desktop-install"
    Delete "$DESKTOP\拾影 Desktop Beta.lnk"
    Delete "$SMPROGRAMS\拾影 Desktop Beta\拾影.lnk"
    Delete "$SMPROGRAMS\拾影 Desktop Beta\卸载.lnk"
    RMDir "$SMPROGRAMS\拾影 Desktop Beta"
  ${ElseIf} $ExistingDir != ""
    Delete "$DESKTOP\拾影 CPU.lnk"
    Delete "$SMPROGRAMS\拾影 CPU\拾影.lnk"
    Delete "$SMPROGRAMS\拾影 CPU\卸载.lnk"
    RMDir "$SMPROGRAMS\拾影 CPU"
    Delete "$DESKTOP\拾影 GPU Beta.lnk"
    Delete "$SMPROGRAMS\拾影 GPU Beta\拾影.lnk"
    Delete "$SMPROGRAMS\拾影 GPU Beta\卸载.lnk"
    RMDir "$SMPROGRAMS\拾影 GPU Beta"
  ${EndIf}
  CreateDirectory "$SMPROGRAMS\LocalCutout"
  CreateShortcut "$SMPROGRAMS\LocalCutout\LocalCutout.lnk" "$SYSDIR\wscript.exe" '$\"$INSTDIR\Launch.vbs$\"' "$INSTDIR\LocalCutout-glass.ico"
  CreateShortcut "$DESKTOP\LocalCutout.lnk" "$SYSDIR\wscript.exe" '$\"$INSTDIR\Launch.vbs$\"' "$INSTDIR\LocalCutout-glass.ico"
  CreateShortcut "$SMPROGRAMS\LocalCutout\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
  Delete "$SMPROGRAMS\LocalCutout\Photoshop installation help.lnk"
  WriteRegStr HKCU "Software\LocalCutoutGPUBeta" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\LocalCutoutGPUBeta" "DisplayName" "LocalCutout 2.0"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\LocalCutoutGPUBeta" "DisplayVersion" "2.0"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\LocalCutoutGPUBeta" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\LocalCutoutGPUBeta" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\LocalCutoutGPUBeta" "DisplayIcon" "$INSTDIR\LocalCutout-glass.ico"
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\LocalCutoutGPUBeta" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\LocalCutoutGPUBeta" "NoRepair" 1
SectionEnd

Function un.onInit
  SetShellVarContext current
  StrCpy $CleanupData ${BST_UNCHECKED}
  StrCpy $CleanupVisited 0
  StrCpy $UninstallSummary "Remove the app and keep models and history."
  Call un.CheckRunning
  IfFileExists "$INSTDIR\.localcutout-gpu-install" +3
    MessageBox MB_ICONSTOP "Installation marker missing. Removal stopped." /SD IDOK
    Abort
FunctionEnd

Function un.CleanupPage
  !insertmacro MUI_HEADER_TEXT "Uninstall options" "Choose whether to keep your models and history."
  nsDialogs::Create 1018
  Pop $CleanupDialog
  ${If} $CleanupDialog == error
    Abort
  ${EndIf}
  ${NSD_CreateLabel} 0 0 100% 34u "Install folder:$\r$\n$INSTDIR"
  Pop $0
  ${NSD_CreateCheckbox} 0 45u 100% 22u "Also delete models, images, history, logs and cache"
  Pop $CleanupCheckbox
  ${If} $CleanupVisited == 0
    StrCpy $CleanupData ${BST_UNCHECKED}
    StrCpy $CleanupVisited 1
  ${EndIf}
  ${NSD_SetState} $CleanupCheckbox $CleanupData
  ${NSD_CreateLabel} 0 76u 100% 50u "Selecting this option permanently removes the data folder on confirmation. Files saved elsewhere are kept."
  Pop $0
  nsDialogs::Show
FunctionEnd

Function un.CleanupLeave
  ${NSD_GetState} $CleanupCheckbox $CleanupData
  StrCmp $CleanupData ${BST_CHECKED} cleanup_summary keep_summary
  cleanup_summary:
    StrCpy $UninstallSummary "Permanently remove LocalCutout, models, originals, results, history and logs from:$\r$\n$INSTDIR\data$\r$\nContinue?"
    Return
  keep_summary:
    StrCpy $UninstallSummary "Remove LocalCutout and keep models and history in $INSTDIR\data."
FunctionEnd

Section "Uninstall"
  Call un.CheckRunning
  StrCmp $CleanupData ${BST_CHECKED} clean_data keep_data
  clean_data:
    DetailPrint "Removing models, history and cache…"
    nsExec::ExecToLog '$\"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe$\" -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $\"$INSTDIR\uninstall-data.ps1$\" -InstallDirectory $\"$INSTDIR$\"'
    Pop $0
    ${If} $0 != 0
      MessageBox MB_ICONSTOP "Data cleanup failed. Close open files and retry. Application files retained." /SD IDOK
      Abort
    ${EndIf}
    Goto data_done
  keep_data:
    DetailPrint "Keeping models and history."
  data_done:
  RMDir /r "$INSTDIR\runtime"
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\__pycache__"
  Delete "$INSTDIR\LocalCutout-PS-2.0.ccx"
  Delete "$INSTDIR\BiRefNet-LICENSE.txt"
  Delete "$INSTDIR\Plugin-Install-Help.ps1"
  Delete "$INSTDIR\Launch.vbs"
  Delete "$INSTDIR\launcher.ps1"
  Delete "$INSTDIR\portable_bootstrap.py"
  Delete "$INSTDIR\run.py"
  Delete "$INSTDIR\tray.ico"
  Delete "$INSTDIR\LocalCutout-blue.ico"
  Delete "$INSTDIR\cutout.ico"
  Delete "$INSTDIR\LocalCutout-glass.ico"
  Delete "$INSTDIR\README.md"
  Delete "$INSTDIR\START_HERE.html"
  Delete "$INSTDIR\VALIDATION.md"
  Delete "$INSTDIR\THIRD_PARTY_NOTICES.md"
  Delete "$INSTDIR\RUNTIME_MANIFEST.json"
  Delete "$INSTDIR\RUNTIME_NOTICES.md"
  Delete "$INSTDIR\LICENSE-VC-RUNTIME.rtf"
  Delete "$INSTDIR\requirements.txt"
  Delete "$INSTDIR\Launch-Debug.cmd"
  ; Preserve the uninstaller and registration if any owned files remain locked.
  IfFileExists "$INSTDIR\runtime\*" uninstall_incomplete
  IfFileExists "$INSTDIR\app\*" uninstall_incomplete
  IfFileExists "$INSTDIR\__pycache__\*" uninstall_incomplete
  IfFileExists "$INSTDIR\Launch.vbs" uninstall_incomplete
  IfFileExists "$INSTDIR\launcher.ps1" uninstall_incomplete
  IfFileExists "$INSTDIR\portable_bootstrap.py" uninstall_incomplete
  IfFileExists "$INSTDIR\run.py" uninstall_incomplete
  IfFileExists "$INSTDIR\LocalCutout-glass.ico" uninstall_incomplete
  IfFileExists "$INSTDIR\README.md" uninstall_incomplete
  IfFileExists "$INSTDIR\START_HERE.html" uninstall_incomplete
  IfFileExists "$INSTDIR\VALIDATION.md" uninstall_incomplete
  IfFileExists "$INSTDIR\THIRD_PARTY_NOTICES.md" uninstall_incomplete
  IfFileExists "$INSTDIR\RUNTIME_MANIFEST.json" uninstall_incomplete
  IfFileExists "$INSTDIR\RUNTIME_NOTICES.md" uninstall_incomplete
  IfFileExists "$INSTDIR\LICENSE-VC-RUNTIME.rtf" uninstall_incomplete
  IfFileExists "$INSTDIR\requirements.txt" uninstall_incomplete
  IfFileExists "$INSTDIR\Launch-Debug.cmd" uninstall_incomplete
  IfFileExists "$INSTDIR\Plugin-Install-Help.ps1" uninstall_incomplete
  Goto files_removed
  uninstall_incomplete:
    MessageBox MB_ICONEXCLAMATION "Files are in use. Close LocalCutout and retry. Uninstaller retained." /SD IDOK
    Abort
  files_removed:
  Delete "$INSTDIR\uninstall-data.ps1"
  StrCmp $CleanupData ${BST_CHECKED} remove_install_marker preserve_data_marker
  remove_install_marker:
    Delete "$INSTDIR\.localcutout-gpu-install"
  preserve_data_marker:
  Delete "$INSTDIR\Uninstall.exe"
  Delete "$DESKTOP\LocalCutout.lnk"
  Delete "$SMPROGRAMS\LocalCutout\LocalCutout.lnk"
  Delete "$SMPROGRAMS\LocalCutout\Uninstall.lnk"
  Delete "$SMPROGRAMS\LocalCutout\Photoshop installation help.lnk"
  RMDir "$SMPROGRAMS\LocalCutout"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\LocalCutoutGPUBeta"
  DeleteRegKey HKCU "Software\LocalCutoutGPUBeta"
  RMDir "$INSTDIR"
  StrCmp $CleanupData ${BST_CHECKED} clean_finished keep_finished
  clean_finished:
    MessageBox MB_ICONINFORMATION "LocalCutout and its data removed. Files saved elsewhere are unaffected." /SD IDOK
    Goto uninstall_finished
  keep_finished:
    MessageBox MB_ICONINFORMATION "LocalCutout removed. History and models retained in the data folder." /SD IDOK
  uninstall_finished:
SectionEnd
