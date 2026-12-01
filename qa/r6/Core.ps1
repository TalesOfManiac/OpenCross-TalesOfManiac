# TalesOfManiac RC5 — production filesystem and INI helpers.
function Sha([string]$path){ (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Get-Json([string]$path){ Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json }
function Safe-Path([string]$root,[string]$rel){
  if(!$rel -or $rel.StartsWith('/') -or $rel.StartsWith('\') -or $rel.Contains(':')) { throw "Niedozwolona ścieżka: $rel" }
  foreach($part in ($rel -split '[/\\]')){
    if([string]::IsNullOrEmpty($part) -or $part -in @('..','.') -or $part.EndsWith('.') -or $part.EndsWith(' ')){throw "Niedozwolony element ścieżki: $rel"}
    if($part -match '[<>"|?*\x00-\x1f]' -or $part -match '^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\..*)?$'){throw "Niedozwolona nazwa systemu Windows: $part"}
  }
  $r=[IO.Path]::GetFullPath($root).TrimEnd('\','/')
  $p=[IO.Path]::GetFullPath((Join-Path $r ($rel.Replace('/','\'))))
  if(!$p.StartsWith($r+'\',[StringComparison]::OrdinalIgnoreCase)){throw "Ścieżka poza katalogiem: $rel"}
  # Refuse junctions and symlinks in existing targets and all parent components below the game root.
  $cur=$r
  foreach($component in ($rel -split '[/\\]')){
    $cur=Join-Path $cur $component
    if(Test-Path -LiteralPath $cur){if(((Get-Item -LiteralPath $cur -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0){throw "Dowiązanie lub punkt ponownej analizy: $cur"}}
  }
  return $p
}
function Assert-PlainItem([string]$path){
  $item=Get-Item -LiteralPath $path -Force
  if(($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0){throw "Niedozwolone dowiązanie: $path"}
  return $item
}
function Get-PlainFiles([string]$root){
  $r=Assert-PlainItem $root
  if(!$r.PSIsContainer){throw "Nie jest folderem: $root"}
  foreach($entry in Get-ChildItem -LiteralPath $r.FullName -Force){
    $i=Assert-PlainItem $entry.FullName
    if($i.PSIsContainer){Get-PlainFiles $i.FullName}else{$i}
  }
}
function Read-IniValue([string]$text,[string]$section,[string]$key){
  $active=$false;$result=$null
  foreach($line in ($text -split "`r?`n")){
    if($line -match '^\s*\[([^]]+)\]'){$active=($Matches[1].Trim() -ceq $section);continue}
    if($active -and $line -cmatch ('^\s*'+[regex]::Escape($key)+'\s*=(.*)$')){$result=$Matches[1].Trim()}
  };return $result
}
function Set-IniValue([string]$text,[string]$section,[string]$key,[string]$value){
  if($value -match '[\r\n]'){throw 'Wartość ustawienia zawiera niedozwolony znak nowego wiersza.'}
  $lines=New-Object 'Collections.Generic.List[string]';$active=$false;$inserted=$false
  foreach($line in ($text -split "`r?`n")){
    if($line -match '^\s*\[([^]]+)\]'){
      $active=($Matches[1].Trim() -ceq $section);$lines.Add($line)
      if($active -and !$inserted){$lines.Add("$key=$value");$inserted=$true};continue
    }
    if($active -and $line -cmatch ('^\s*'+[regex]::Escape($key)+'\s*=')){continue};$lines.Add($line)
  }
  if(!$inserted){$lines.Add('');$lines.Add("[$section]");$lines.Add("$key=$value")}
  return (($lines -join "`r`n").TrimEnd()+"`r`n")
}
