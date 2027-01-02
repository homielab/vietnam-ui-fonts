# Installs or updates the Vietnam UI fonts on Windows 10 (1809) and later, for the current user,
# without administrator rights.
#
#   irm https://vui.homielab.com/fonts.ps1 | iex                                         all four
#   & ([scriptblock]::Create((irm https://vui.homielab.com/fonts.ps1))) mono             only some: sans, mono, serif, sign
#   & ([scriptblock]::Create((irm https://vui.homielab.com/fonts.ps1))) mono-nerd        the Mono with icons, for terminals
#   & ([scriptblock]::Create((irm https://vui.homielab.com/fonts.ps1))) -Uninstall
#
# Run it again to update. $env:VUI_FONTS_VERSION = '1.3.1' picks a version.
# Keep this file ASCII: Windows PowerShell 5.1 reads it in the code page of the machine.

function Install-VietnamUIFont {
  param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [ValidateSet('sans', 'mono', 'serif', 'sign', 'mono-nerd')]
    [string[]]$Family,
    [switch]$Uninstall
  )
  $ErrorActionPreference = 'Stop'
  $ProgressPreference = 'SilentlyContinue' # The progress bar makes 5.1 download many times slower
  [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

  $repo = 'https://github.com/homielab/vietnam-ui-fonts'
  $folder = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Fonts'
  $key = 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts'
  $all = [ordered]@{ 'sans' = 'Sans'; 'mono' = 'Mono'; 'serif' = 'Serif'; 'sign' = 'Sign'; 'mono-nerd' = 'MonoNF' }
  $every = -not $Family
  if ($every) { $Family = if ($Uninstall) { @($all.Keys) } else { 'sans', 'mono', 'serif', 'sign' } }
  $names = @($Family | ForEach-Object { $all[$_] } | Select-Object -Unique)
  $pattern = '^VietnamUI(' + ($names -join '|') + ')[-\[].*\.ttf$'

  if (-not ('VietnamUI.Fonts' -as [type])) {
    Add-Type -Namespace VietnamUI -Name Fonts -MemberDefinition @'
[DllImport("gdi32.dll", CharSet = CharSet.Unicode)] public static extern int AddFontResourceW(string path);
[DllImport("gdi32.dll", CharSet = CharSet.Unicode)] public static extern bool RemoveFontResourceW(string path);
[DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr SendMessageTimeoutW(IntPtr window, uint message, IntPtr w, IntPtr l, uint flags, uint timeout, out IntPtr result);
'@
  }

  $temp = Join-Path ([IO.Path]::GetTempPath()) ('vietnam-ui-' + [guid]::NewGuid())
  try {
    $new = @()
    if (-not $Uninstall) {
      $version = $env:VUI_FONTS_VERSION
      if (-not $version) {
        # The address of the latest release ends in its tag; the API would limit requests
        $response = [Net.WebRequest]::Create("$repo/releases/latest").GetResponse()
        $version = ($response.ResponseUri.AbsoluteUri -split '/v')[-1]
        $response.Close()
      }
      if ($version -notmatch '^\d+\.\d+\.\d+$') { throw "Could not find the latest version at $repo/releases" }
      if ($every -and [version]$version -lt [version]'1.5.0') { $names = @($names -ne 'Sign') } # It came with 1.5.0

      # Download everything first, so a broken connection leaves the old fonts in place
      Add-Type -AssemblyName System.IO.Compression.FileSystem
      [void](New-Item -ItemType Directory -Path $temp)
      foreach ($name in $names) {
        Write-Host "Downloading Vietnam UI $name $version"
        $zip = Join-Path $temp "$name.zip"
        Invoke-WebRequest -UseBasicParsing -Uri "$repo/releases/download/v$version/VietnamUI$name-$version.zip" -OutFile $zip
        [IO.Compression.ZipFile]::ExtractToDirectory($zip, $temp)
        $files = @(Get-ChildItem -LiteralPath (Join-Path $temp "VietnamUI$name-$version/static") -Filter '*.ttf')
        if (-not $files) { throw "No fonts in VietnamUI$name-$version.zip" }
        $new += $files
      }
    }

    # Take out the old version, also one installed by hand
    if (-not (Test-Path $key)) { [void](New-Item -Path $key -Force) }
    $registry = Get-Item $key
    foreach ($value in $registry.GetValueNames()) {
      $path = [string]$registry.GetValue($value)
      if ((Split-Path $path -Leaf) -match $pattern) {
        [void][VietnamUI.Fonts]::RemoveFontResourceW($path)
        Remove-ItemProperty -LiteralPath $key -Name $value
      }
    }

    # An app that shows a font keeps its file locked, so each version has file names of its own;
    # a locked old file goes at the next run
    [void](New-Item -ItemType Directory -Path $folder -Force)
    $keep = @($new | ForEach-Object { "$($_.BaseName)-$version.ttf" })
    Get-ChildItem -LiteralPath $folder -File | Where-Object { $_.Name -match $pattern -and $keep -notcontains $_.Name } |
      ForEach-Object { Remove-Item -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue }

    foreach ($file in $new) {
      $path = Join-Path $folder "$($file.BaseName)-$version.ttf"
      if (-not (Test-Path -LiteralPath $path) -or (Get-Item -LiteralPath $path).Length -ne $file.Length) {
        Copy-Item -LiteralPath $file.FullName -Destination $path -Force
      }
      # VietnamUISans-BoldItalic -> Vietnam UI Sans Bold Italic (TrueType)
      $title = ($file.BaseName -replace '^VietnamUI', 'Vietnam UI ' -replace 'MonoNF', 'Mono NF' -replace '-', ' ') -creplace '([a-z])Italic$', '$1 Italic'
      Set-ItemProperty -LiteralPath $key -Name "$title (TrueType)" -Value $path
      [void][VietnamUI.Fonts]::AddFontResourceW($path)
    }

    # WM_FONTCHANGE to every window
    $result = [IntPtr]::Zero
    [void][VietnamUI.Fonts]::SendMessageTimeoutW([IntPtr]0xffff, 0x1D, [IntPtr]::Zero, [IntPtr]::Zero, 2, 1000, [ref]$result)

    if ($Uninstall) { Write-Host "Removed Vietnam UI $($names -join ', ')" } else { Write-Host "Installed in $folder" }
    if (Get-ChildItem -Path "$env:windir\Fonts" -Filter 'VietnamUI*.ttf' -ErrorAction SilentlyContinue | Where-Object { $_.Name -match $pattern }) {
      Write-Warning 'Another copy is installed for all users. Remove it in Settings > Personalization > Fonts.'
    }
    Write-Host 'Restart open apps to see the change.'
  } finally {
    if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Recurse -Force }
  }
}

Install-VietnamUIFont @args
