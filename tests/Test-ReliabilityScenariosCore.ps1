#requires -Version 7.0
[CmdletBinding()]param()
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
. "$root/lib/QualityGames.ps1"
$tempRoot=[IO.Path]::GetFullPath([IO.Path]::GetTempPath())
$work=[IO.Path]::GetFullPath((Join-Path $tempRoot ('devtools-strict-json-'+[guid]::NewGuid().ToString('N'))))
if([IO.Path]::GetDirectoryName($work).TrimEnd('\','/') -cne $tempRoot.TrimEnd('\','/')){throw 'Fixture directory must be directly beneath the temporary root.'}
if(Test-Path -LiteralPath $work){throw 'Fixture directory must be new.'}
[void][IO.Directory]::CreateDirectory($work)
$p=Join-Path $work 'input.json'
$checks=0
try{
 [IO.File]::WriteAllText($p,'{"schemaVersion":1,"nested":{"value":2}}')
 $valid=QG-Read $p
 if($valid.schemaVersion -ne 1 -or $valid.nested.value -ne 2){throw 'Valid JSON must be accepted before rejection tests.'}
 $checks++
 foreach($case in @(
  @{name='root';json='{"schemaVersion":1,"schemaVersion":1}'},
  @{name='nested';json='{"nested":{"value":1,"value":2}}'},
  @{name='array';json='{"items":[{"value":1,"value":2}]}'},
  @{name='escaped';json='{"value":1,"\u0076alue":2}'}
 )){
  [IO.File]::WriteAllText($p,$case.json)
  $rejected=$false
  try{QG-Read $p | Out-Null}catch{
   if($_.Exception.ToString() -notmatch 'Duplicate JSON property'){throw}
   $rejected=$true
  }
  if(-not $rejected){throw "Duplicate JSON fields must be rejected ($($case.name))."}
  $checks++
 }
 Write-Output "$checks/$checks strict JSON checks passed (valid input; root, nested, array and escaped duplicates)."
}finally{
 if([IO.File]::Exists($p)){[IO.File]::Delete($p)}
 [IO.Directory]::Delete($work,$false)
}
