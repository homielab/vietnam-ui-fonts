# Draws the static fonts with GDI, which Office and older apps use, and prints what GDI
# reads from them. Accented and plain words must sit on the same baseline.
param([switch]$Draw)

# GDI+ lists the fonts once per process, maybe before the last one is in: a new process draws
if (-not $Draw) {
  Add-Type -Namespace Win -Name Gdi -MemberDefinition '[DllImport("gdi32.dll", CharSet = CharSet.Unicode)] public static extern int AddFontResourceEx(string path, uint flags, IntPtr reserved);'
  Get-ChildItem fonts/ttf/*.ttf | ForEach-Object { [void][Win.Gdi]::AddFontResourceEx($_.FullName, 0, [IntPtr]::Zero) }
  powershell -NoProfile -File $PSCommandPath -Draw
  exit $LASTEXITCODE
}

Add-Type -AssemblyName System.Drawing, System.Windows.Forms
$bitmap = New-Object System.Drawing.Bitmap 1150, 1150
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.Clear([System.Drawing.Color]::White)
$flags = [System.Windows.Forms.TextFormatFlags]'NoPadding, NoPrefix'
$text = [regex]::Unescape('Nh\u1EEFng ng\u01B0\u1EDDi th\u1EE3 g\u1ED1m v\u1EABn gi\u1EEF l\u1EEDa l\u00F2. \u1EA8m \u01B0\u1EDBt, nghi\u1EC5m nhi\u00EAn, khu\u1EF7u tay, \u1EB2 \u1EB4 1.250.000 \u20AB')
$y = 8
foreach ($size in 9, 10, 11, 12, 14, 18) {
  foreach ($style in 'Regular', 'Bold', 'Italic') {
    $font = [System.Drawing.Font]::new('Vietnam UI Sans', [single]$size, [System.Drawing.FontStyle]$style)
    [System.Windows.Forms.TextRenderer]::DrawText($graphics, "$size $text", $font, (New-Object System.Drawing.Point 8, $y), [System.Drawing.Color]::Black, [System.Drawing.Color]::White, $flags)
    $y += [System.Windows.Forms.TextRenderer]::MeasureText($graphics, $text, $font, (New-Object System.Drawing.Size 9999, 999), $flags).Height
  }
}
# The Sign: its widths are families of their own here
$text = [regex]::Unescape('\u0110\u01AF\u1EDCNG NGUY\u1EC4N H\u1EEEU HU\u00C2N, PH\u1ED0 H\u00C0NG B\u1EA0C, NG\u00D5 36')
foreach ($family in 'Vietnam UI Sign', 'Vietnam UI Sign Expanded', 'Vietnam UI Sign Wide') {
  foreach ($size in 10, 14, 24) {
    $font = [System.Drawing.Font]::new($family, [single]$size)
    if ($font.Name -ne $family) { throw "GDI has no $family" }
    [System.Windows.Forms.TextRenderer]::DrawText($graphics, $text, $font, (New-Object System.Drawing.Point 8, $y), [System.Drawing.Color]::Black, [System.Drawing.Color]::White, $flags)
    $y += [System.Windows.Forms.TextRenderer]::MeasureText($graphics, $text, $font, (New-Object System.Drawing.Size 9999, 999), $flags).Height
  }
}
$font = [System.Drawing.Font]::new('Vietnam UI Sans', [single]24)
"family found: $($font.Name)"
foreach ($word in 'Mueller', ([regex]::Unescape('M\u00FCller')), ([regex]::Unescape('50 \u20AC')), ([regex]::Unescape('\u1EB2n'))) {
  $cell = New-Object System.Drawing.Bitmap 300, 90
  $g = [System.Drawing.Graphics]::FromImage($cell); $g.Clear([System.Drawing.Color]::White)
  [System.Windows.Forms.TextRenderer]::DrawText($g, $word, $font, (New-Object System.Drawing.Point 4, 10), [System.Drawing.Color]::Black, [System.Drawing.Color]::White, $flags)
  $rows = 0..89 | Where-Object { $r = $_; (0..299 | Where-Object { $cell.GetPixel($_, $r).GetBrightness() -lt 0.4 } | Select-Object -First 1) -ne $null }
  $box = [System.Windows.Forms.TextRenderer]::MeasureText($g, $word, $font, (New-Object System.Drawing.Size 999, 999), $flags)
  "{0,-8} ink rows {1}-{2}, box height {3}" -f $word, $rows[0], $rows[-1], $box.Height
}
$bitmap.Save("$PWD/windows/gdi.png")
