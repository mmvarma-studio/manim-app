; NSIS installer hooks for Universal Animation Studio (Windows 11, No Docker, Offline)
!macro NSIS_HOOK_PREINSTALL
  ; Backup existing user database before upgrading
  IfFileExists "$APPDATA\UniversalAnimationStudio\local.db" 0 +2
    CreateDirectory "$APPDATA\UniversalAnimationStudio\backups\nsis_upgrade"
    CopyFiles /SILENT "$APPDATA\UniversalAnimationStudio\local.db" "$APPDATA\UniversalAnimationStudio\backups\nsis_upgrade\local.db"
!macroend

!macro NSIS_HOOK_POSTINSTALL
  CreateShortCut "$DESKTOP\Universal Animation Studio.lnk" "$INSTDIR\universal-animation-studio.exe"
  ; Basic offline runtime validation check
  IfFileExists "$INSTDIR\runtime\python\python.exe" +2 0
    MessageBox MB_OK|MB_ICONEXCLAMATION "Warning: bundled Python runtime was not found. Re-run the installer as Administrator or choose Repair."
!macroend

!macro NSIS_HOOK_PREUNINSTALL
  Delete "$DESKTOP\Universal Animation Studio.lnk"
  ; Preserve user projects by default on uninstall
!macroend
