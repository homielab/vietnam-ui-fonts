# Runs install.ps1 on a real Windows: install, install again, uninstall. Each look at the fonts
# is a new process, as an app opened afterwards would see them.
$ErrorActionPreference = 'Stop'
$source = Get-Content -Raw install.ps1

# The latest release may be older than the Sign
$latest = ([Net.WebRequest]::Create('https://github.com/homielab/vietnam-ui-fonts/releases/latest').GetResponse().ResponseUri.AbsoluteUri -split '/v')[-1]
$sign = if ([version]$latest -ge [version]'1.5.0') { 3 } else { 0 }
$families = if ($sign) { 4 } else { 3 }

function Assert-Font([int]$files, [int]$families) {
  $found = @(Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Windows\Fonts" -Filter 'VietnamUI*.ttf').Count
  $listed = @((Get-Item 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts').GetValueNames() -like 'Vietnam UI*').Count
  $seen = [int](powershell -NoProfile -Command "Add-Type -AssemblyName System.Drawing; @('Vietnam UI Sans', 'Vietnam UI Mono', 'Vietnam UI Serif', 'Vietnam UI Sign' | Where-Object { (New-Object System.Drawing.Text.InstalledFontCollection).Families.Name -contains `$_ }).Count")
  "files $found, registry $listed, families seen by GDI+ $seen"
  if ($found -ne $files -or $listed -ne $files -or $seen -ne $families) { throw "expected $files files and $families families" }
}

$source | Invoke-Expression
Assert-Font (50 + $sign) $families
$source | Invoke-Expression
Assert-Font (50 + $sign) $families
& ([scriptblock]::Create($source)) -Uninstall sans serif
Assert-Font (16 + $sign) ($families - 2)
& ([scriptblock]::Create($source)) -Uninstall
Assert-Font 0 0
