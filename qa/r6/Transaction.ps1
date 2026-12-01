# TalesOfManiac RC3 — durable transaction journal and exclusive per-game lock.
# The RC2 payload and its verified manifest are unchanged.
function Enter-TomLock([string]$game){
  $root=Assert-PlainItem $game
  if(!$root.PSIsContainer){throw 'Wskaż folder gry.'}
  $path=Safe-Path $root.FullName '.tom-install.lock'
  try { return [IO.File]::Open($path,[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None) }
  catch { throw "Nie można uzyskać blokady instalatora. Zamknij drugi instalator i sprawdź uprawnienia: $path" }
}
function Save-TomJournal([string]$backup,$record){
  $path=Safe-Path $backup 'instalacja.json'
  $temp=Safe-Path $backup ('.journal-'+[guid]::NewGuid().ToString('N')+'.tmp')
  $text=$record|ConvertTo-Json -Depth 8
  $stream=[IO.File]::Open($temp,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
  try{ $bytes=$utf8.GetBytes($text+"`n");$stream.Write($bytes,0,$bytes.Length);$stream.Flush($true) }
  finally{$stream.Dispose()}
  $previous=Safe-Path $backup ('.journal-prev-'+[guid]::NewGuid().ToString('N')+'.tmp')
  try {
    if(Test-Path -LiteralPath $path){[IO.File]::Replace($temp,$path,$previous)}else{[IO.File]::Move($temp,$path)}
  }finally{foreach($p in @($temp,$previous)){if(Test-Path -LiteralPath $p){Remove-Item -LiteralPath $p -Force -ErrorAction SilentlyContinue}}}
}
function Assert-NoInterruptedInstall([string]$game){
  foreach($d in (Get-ChildItem -LiteralPath $game -Directory -Force -Filter 'TalesOfManiac_backup_*')){
    if($d.Name -cnotmatch '^TalesOfManiac_backup_\d{8}_\d{6}_[a-f0-9]{8}$'){continue}
    [void](Assert-PlainItem $d.FullName)
    $j=Safe-Path $d.FullName 'instalacja.json'
    if(!(Test-Path -LiteralPath $j -PathType Leaf)){continue}
    $r=Get-Json $j
    if($r.version -ceq '1.5-RC3' -and $r.state -ceq 'in_progress' -and !(Test-Path -LiteralPath (Safe-Path $d.FullName 'przywrocono.json'))){
      throw "Wykryto przerwaną instalację. Przed kolejną instalacją użyj opcji Przywróć kopię: $($d.FullName)"
    }
  }
}
# A planned row is persisted BEFORE the old path can be moved. During recovery,
# an absent backup is only harmless when that move never happened and the old path still exists.
function Get-TomRestoreRows([string]$game,[string]$backup,$record){
  $allowed=@('d3d11.dll','XINPUT9_1_0.dll','mods/ChronoAuto/ChronoAuto.dll','opencross.exe','TalesOfManiac_proxy.sha256','mods/TalesOfManiac_PL','opencross.ini','TalesOfManiac_OpenCross_source','data/radicaldreamers.dat','data/launcher.dat','RADICALDREAMERS.exe')
  $seen=@{}; $partial=$record.version -ceq '1.5-RC3' -and $record.state -ceq 'in_progress'
  if($record.version -ceq '1.5-RC3' -and $record.state -cnotin @('in_progress','complete')){throw 'Kopia nie jest aktywną ani przerwaną instalacją RC3.'}
  foreach($r in @($record.files)){
    if($null -eq $r){continue}
    $rel=[string]$r.path
    if($rel -cnotin $allowed -or $seen.ContainsKey($rel)){throw "Nieprawidłowy wpis kopii: $rel"};$seen[$rel]=1
    if($r.existed -isnot [bool]){throw 'Nieprawidłowy dziennik.'}
    if($record.version -ceq '1.5-RC3' -and $r.phase -cnotin @('planned','backed_up','applied')){throw 'Nieprawidłowa faza dziennika RC3.'}
    $current=Safe-Path $game $rel;$old=Safe-Path $backup $rel
    $hasCurrent=Test-Path -LiteralPath $current;$hasOld=Test-Path -LiteralPath $old
    if(!$r.existed -and $hasOld){throw "Niespodziewany plik w kopii: $rel"}
    if($r.existed -and !$hasOld){
      if($partial -and $r.phase -ceq 'planned' -and $hasCurrent){continue}
      throw "Brak pliku kopii: $rel"
    }
    if($partial -and !$r.existed -and !$hasCurrent){continue}
    foreach($path in @($current,$old)){if(Test-Path -LiteralPath $path){$item=Assert-PlainItem $path;if($item.PSIsContainer){[void]@(Get-PlainFiles $path)}}}
    $r
  }
}
