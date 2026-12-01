# Windows tests for the exact shared production installer modules. No retail data.
$ErrorActionPreference='Stop'
$utf8=New-Object Text.UTF8Encoding($false)
. (Join-Path $PSScriptRoot 'Core.ps1')
. (Join-Path $PSScriptRoot 'Transaction.ps1')
. (Join-Path $PSScriptRoot 'Restore.ps1')
$root=Join-Path ([IO.Path]::GetTempPath()) ('tom-core-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $root)
$n=0
function Check([bool]$ok,[string]$message){if(!$ok){throw $message};$script:n++}
function Reject([scriptblock]$action,[string]$message){$threw=$false;try{& $action}catch{$threw=$true};Check $threw $message}
function WriteText([string]$path,[string]$value){[void](New-Item -ItemType Directory -Path (Split-Path -Parent $path) -Force);[IO.File]::WriteAllText($path,$value,$utf8)}
try{
  foreach($bad in @('../outside','a/../../outside','C:/bad','a//b','foo/NUL','a/COM1.txt','x?y','a.','a ')){Reject {Safe-Path $root $bad} "Accepted unsafe path: $bad"}
  Check ((Safe-Path $root 'a/b') -ceq (Join-Path $root 'a\b')) 'Valid path rejected'
  $ini="[Mods]`r`nOther=1,all`r`nTalesOfManiac_PL=0,hd`r`n[Mods]`r`nSecond=1,hd`r`nTalesOfManiac_PL=0,sd`r`n[Paths]`r`nSaveDir=keep`r`n[Cheats]`r`nAutoHealBelowPercent=65`r`n"
  $ini=Set-IniValue $ini 'Mods' 'TalesOfManiac_PL' '1,all'
  Check ($ini -cmatch '(?m)^\[Mods\]\r?\nTalesOfManiac_PL=1,all\r?\nOther=1,all') 'Polish mod not first'
  Check (([regex]::Matches($ini,'(?m)^TalesOfManiac_PL=')).Count -eq 1) 'Duplicate Polish entries'
  Check ((Read-IniValue $ini 'Mods' 'Second') -ceq '1,hd') 'Other mod changed'
  Check ((Read-IniValue $ini 'Paths' 'SaveDir') -ceq 'keep') 'Save directory changed'
  Check ((Read-IniValue $ini 'Cheats' 'AutoHealBelowPercent') -ceq '65') 'Healing setting changed'
  Reject {Set-IniValue $ini 'Video' 'Msaa' "1`nFake=1"} 'INI injection accepted'
  $game=Join-Path $root 'game';[void](New-Item -ItemType Directory -Path $game)
  WriteText (Join-Path $game 'save.dat') 'user save';WriteText (Join-Path $game 'mods/Other/user.txt') 'user mod';WriteText (Join-Path $game 'mods/TalesOfManiac_PL/dialog.csv') 'translation'
  $before=@{};foreach($p in @('save.dat','mods/Other/user.txt','mods/TalesOfManiac_PL/dialog.csv')){$before[$p]=Sha (Safe-Path $game $p)}
  $lock=Enter-TomLock $game;try{Reject {Enter-TomLock $game} 'Concurrent lock accepted'}finally{$lock.Dispose()}
  $lock=Enter-TomLock $game;$lock.Dispose();Check $true 'Lock was not released'
  $bk=Join-Path $game 'TalesOfManiac_backup_20261201_010203_12345678';[void](New-Item -ItemType Directory -Path $bk)
  $target=Join-Path $game 'opencross.ini';WriteText $target 'NEW';WriteText (Join-Path $bk 'opencross.ini') 'OLD'
  $r=[pscustomobject]@{version='1.5-RC3';state='complete';game=$game;files=@([pscustomobject]@{path='opencross.ini';existed=$true;phase='applied'})}
  Save-TomJournal $bk $r;Check ((Get-Json (Join-Path $bk 'instalacja.json')).state -ceq 'complete') 'Journal not persisted'
  $rec=Restore-Previous $game $bk
  Check ((Get-Content -LiteralPath $target -Raw) -ceq 'OLD') 'Restore failed'
  Check ((Get-Content -LiteralPath (Join-Path $rec 'opencross.ini') -Raw) -ceq 'NEW') 'New config lost'
  Check ((Get-Content -LiteralPath (Join-Path $bk 'opencross.ini') -Raw) -ceq 'OLD') 'Original backup changed'
  Reject {Restore-Previous $game $bk} 'Repeated restore allowed'
  $bk2=Join-Path $game 'TalesOfManiac_backup_20261201_010203_12345679';[void](New-Item -ItemType Directory -Path $bk2)
  $r2=[pscustomobject]@{version='1.5-RC3';state='in_progress';game=$game;files=@([pscustomobject]@{path='opencross.ini';existed=$true;phase='planned'})}
  Save-TomJournal $bk2 $r2;Reject {Assert-NoInterruptedInstall $game} 'Interrupted install did not block next install'
  Check (@(Get-TomRestoreRows $game $bk2 $r2).Count -eq 0) 'Unmoved original would be restored'
  $exe=Join-Path $game 'opencross.exe';WriteText $exe 'ORIGINAL';Move-Item -LiteralPath $exe -Destination (Join-Path $bk2 'opencross.exe')
  $r2.files+=([pscustomobject]@{path='opencross.exe';existed=$true;phase='planned'})
  $marker=Join-Path $game 'TalesOfManiac_proxy.sha256';WriteText $marker 'marker'
  $r2.files+=([pscustomobject]@{path='TalesOfManiac_proxy.sha256';existed=$false;phase='backed_up'})
  Save-TomJournal $bk2 $r2
  Check (@(Get-TomRestoreRows $game $bk2 $r2).Count -eq 2) 'Interrupted moves not identified'
  $rec2=Restore-Previous $game $bk2
  Check ((Get-Content -LiteralPath $exe -Raw) -ceq 'ORIGINAL') 'Crash recovery lost original executable'
  Check ((Get-Content -LiteralPath $target -Raw) -ceq 'OLD') 'Untouched config changed'
  Check (!(Test-Path -LiteralPath $marker)) 'New marker not removed from game'
  Check ((Get-Content -LiteralPath (Join-Path $rec2 'TalesOfManiac_proxy.sha256') -Raw) -ceq 'marker') 'New marker not preserved'
  Assert-NoInterruptedInstall $game;Check $true 'Recovery did not clear interrupted state'
  foreach($p in $before.Keys){Check ((Sha (Safe-Path $game $p)) -ceq $before[$p]) "Protected file changed: $p"}
  Write-Host "OK — $n production installer core checks passed."
}finally{Remove-Item -LiteralPath $root -Recurse -Force -ErrorAction SilentlyContinue}
