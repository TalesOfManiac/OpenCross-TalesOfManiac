# Restore a complete RC2 transaction; preserve any files modified since installation in a separate recovery directory.
function Restore-Previous([string]$game,[string]$backupPath){
  $root=Assert-PlainItem $game;$lock=Enter-TomLock $root.FullName
  try{return (Restore-PreviousLocked $root.FullName $backupPath)}finally{$lock.Dispose()}
}
function Restore-PreviousLocked([string]$game,[string]$backupPath){
  $game=(Assert-PlainItem $game).FullName
  $bk=(Assert-PlainItem $backupPath).FullName
  if((Split-Path -Parent $bk) -ine $game -or (Split-Path -Leaf $bk) -cnotmatch '^TalesOfManiac_backup_\d{8}_\d{6}_[a-f0-9]{8}$'){throw 'Wskaż kopię utworzoną przez instalator bezpośrednio w folderze gry.'}
  if(Get-Process -Name 'CHRONOCROSS','RADICALDREAMERS','opencross','CHRONOCROSS_LAUNCHER' -ErrorAction SilentlyContinue){throw 'Zamknij grę przed przywróceniem kopii.'}
  $record=Get-Json (Safe-Path $bk 'instalacja.json')
  if($record.version -cnotin @('1.5-RC2','1.5-RC3') -or $record.game -ine $game){throw 'Nieprawidłowy zapis instalacji RC2/RC3.'}
  if(Test-Path -LiteralPath (Safe-Path $bk 'przywrocono.json')){throw 'Tę kopię już przywrócono.'}
  $rows=@(Get-TomRestoreRows $game $bk $record)
  if(!$rows.Count -and !($record.version -ceq '1.5-RC3' -and $record.state -ceq 'in_progress')){throw 'Brak plików do przywrócenia.'}
  $recovery=Join-Path $game ('TalesOfManiac_recovery_'+(Get-Date -Format 'yyyyMMdd_HHmmss')+'_'+[guid]::NewGuid().ToString('N').Substring(0,8))
  $stage=Join-Path $game ('.tom-restore-'+[guid]::NewGuid().ToString('N'));[void](New-Item -ItemType Directory -Path $stage);[void](New-Item -ItemType Directory -Path $recovery)
  $done=New-Object 'Collections.Generic.List[object]'
  try{
    # Preserve the source backup. Stage copies before any changes to the game.
    foreach($r in $rows){if($r.existed){$rel=[string]$r.path;$from=Safe-Path $bk $rel;$to=Safe-Path $stage $rel;[void](New-Item -ItemType Directory -Path (Split-Path -Parent $to) -Force);Copy-Item -LiteralPath $from -Destination $to -Recurse -Force}}
    for($i=$rows.Count-1;$i -ge 0;$i--){
      $r=$rows[$i];$rel=[string]$r.path;$dst=Safe-Path $game $rel;$saved=Safe-Path $recovery $rel;$had=Test-Path -LiteralPath $dst
      if($had){[void](New-Item -ItemType Directory -Path (Split-Path -Parent $saved) -Force);Move-Item -LiteralPath $dst -Destination $saved}
      $done.Add([pscustomobject]@{path=$rel;had=[bool]$had})
      if($r.existed){[void](New-Item -ItemType Directory -Path (Split-Path -Parent $dst) -Force);Move-Item -LiteralPath (Safe-Path $stage $rel) -Destination $dst}
    }
    [IO.File]::WriteAllText((Safe-Path $bk 'przywrocono.json'),([pscustomobject]@{recovery=$recovery;date=(Get-Date).ToString('o')}|ConvertTo-Json),$utf8)
    return $recovery
  }catch{
    $failure=$_;$errors=New-Object 'Collections.Generic.List[string]'
    for($i=$done.Count-1;$i -ge 0;$i--){$r=$done[$i];try{$dst=Safe-Path $game $r.path;if(Test-Path -LiteralPath $dst){Remove-Item -LiteralPath $dst -Recurse -Force};if($r.had){Move-Item -LiteralPath (Safe-Path $recovery $r.path) -Destination $dst}}catch{$errors.Add($_.Exception.Message)}}
    if($errors.Count){throw "Niepełne cofnięcie przywracania. Kopia odzyskiwania: $recovery. $($errors -join '; ')"};throw $failure
  }finally{if(Test-Path -LiteralPath $stage){Remove-Item -LiteralPath $stage -Force -Recurse -ErrorAction SilentlyContinue}}
}
