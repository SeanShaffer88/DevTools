; Original MIT PAL 2.2.9 registry interfaces. No legacy plug-in header copied.
!ifndef DEVTOOLS_REGISTRY_NSH
!define DEVTOOLS_REGISTRY_NSH
!define registry::KeyExists `!insertmacro registry::KeyExists`
!macro registry::KeyExists path result
  registry::_KeyExists /NOUNLOAD `${path}`
  Pop ${result}
!macroend
!define registry::Read `!insertmacro registry::Read`
!macro registry::Read path name value type
  registry::_Read /NOUNLOAD `${path}` `${name}`
  Pop ${value}
  Pop ${type}
!macroend
!define registry::Write `!insertmacro registry::Write`
!macro registry::Write path name value type result
  registry::_Write /NOUNLOAD `${path}` `${name}` `${value}` `${type}`
  Pop ${result}
!macroend
!define registry::DeleteValue `!insertmacro registry::DeleteValue`
!macro registry::DeleteValue path name result
  registry::_DeleteValue /NOUNLOAD `${path}` `${name}`
  Pop ${result}
!macroend
!define registry::DeleteKey `!insertmacro registry::DeleteKey`
!macro registry::DeleteKey path result
  registry::_DeleteKey /NOUNLOAD `${path}`
  Pop ${result}
!macroend
!define registry::DeleteKeyEmpty `!insertmacro registry::DeleteKeyEmpty`
!macro registry::DeleteKeyEmpty path result
  registry::_DeleteKeyEmpty /NOUNLOAD `${path}`
  Pop ${result}
!macroend
!define registry::MoveValue `!insertmacro registry::MoveValue`
!macro registry::MoveValue source name target target_name result
  registry::_MoveValue /NOUNLOAD `${source}` `${name}` `${target}` `${target_name}`
  Pop ${result}
!macroend
!define registry::MoveKey `!insertmacro registry::MoveKey`
!macro registry::MoveKey source target result
  registry::_MoveKey /NOUNLOAD `${source}` `${target}`
  Pop ${result}
!macroend
!define registry::SaveKey `!insertmacro registry::SaveKey`
!macro registry::SaveKey path file options result
  registry::_SaveKey /NOUNLOAD `${path}` `${file}` `${options}`
  Pop ${result}
!macroend
!define registry::RestoreKey `!insertmacro registry::RestoreKey`
!macro registry::RestoreKey file result
  registry::_RestoreKey /NOUNLOAD `${file}`
  Pop ${result}
!macroend
!define registry::Unload `!insertmacro registry::Unload`
!macro registry::Unload
  registry::_Unload
!macroend
!endif
