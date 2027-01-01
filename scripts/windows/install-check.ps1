# Runs install.ps1 on a real Windows: install, install again, uninstall. Each look at the fonts
# is a new process, as an app opened afterwards would see them.
$ErrorActionPreference = 'Stop'
$source = Get-Content -Raw install.ps1

function Assert-Font([int]$files, [int]$families) {
  $found = @(Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Windows\Fonts" -Filter 'VietnamUI*.ttf').Count
  $listed = @((Get-Item 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts').GetValueNames() -like 'Vietnam UI*').Count
  $seen = [int](powershell -NoProfile -Command "Add-Type -AssemblyName System.Drawing; @('Vietnam UI Sans', 'Vietnam UI Mono', 'Vietnam UI Serif' | Where-Object { (New-Object System.Drawing.Text.InstalledFontCollection).Families.Name -contains `$_ }).Count")
  "files $found, registry $listed, families seen by GDI+ $seen"
  if ($found -ne $files -or $listed -ne $files -or $seen -ne $families) { throw "expected $files files and $families families" }
}

$source | Invoke-Expression
Assert-Font 50 3
$source | Invoke-Expression
Assert-Font 50 3
& ([scriptblock]::Create($source)) -Uninstall sans serif
Assert-Font 16 1
& ([scriptblock]::Create($source)) -Uninstall
Assert-Font 0 0
