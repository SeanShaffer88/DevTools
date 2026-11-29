; Original MIT PAL-compatible Unicode replacement declarations.
; ANSI variants are supplied by PAL's licensed ReplaceInFileWithTextReplace.nsh.
!ifndef DEVTOOLS_TEXTREPLACE_NSH
!define DEVTOOLS_TEXTREPLACE_NSH

!define textreplace::ReplaceInFile `!insertmacro DevToolsReplaceFile`
!macro DevToolsReplaceFile Input Output Search Replacement Options Result
  newtextreplace::_ReplaceInFile /NOUNLOAD `${Input}` `${Output}` `${Search}` `${Replacement}` `${Options}`
  Pop ${Result}
!macroend

!define textreplace::Unload `!insertmacro DevToolsTextUnload`
!macro DevToolsTextUnload
  newtextreplace::_Unload
!macroend

!define ReplaceInFileUTF16LECS `!insertmacro DevToolsReplaceUTF16Sensitive`
!macro DevToolsReplaceUTF16Sensitive Input Search Replacement
  Push `/U=1 /S=1`
  Push `${Input}`
  Push `${Search}`
  Push `${Replacement}`
  Call ReplaceInFile
!macroend

!define ReplaceInFileUTF16LE `!insertmacro DevToolsReplaceUTF16Insensitive`
!macro DevToolsReplaceUTF16Insensitive Input Search Replacement
  Push `/U=1 /S=0`
  Push `${Input}`
  Push `${Search}`
  Push `${Replacement}`
  Call ReplaceInFile
!macroend
!endif
