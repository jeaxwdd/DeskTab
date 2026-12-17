param(
    [string]$TargetBat,
    [string]$WorkingDir,
    [string]$IconPath
)

$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($TargetBat) -or !(Test-Path -LiteralPath $TargetBat)) {
    throw "Launcher not found: $TargetBat"
}
if ([string]::IsNullOrWhiteSpace($WorkingDir) -or !(Test-Path -LiteralPath $WorkingDir)) {
    throw "Working directory not found: $WorkingDir"
}
$TargetBat = (Resolve-Path -LiteralPath $TargetBat).Path
$WorkingDir = (Resolve-Path -LiteralPath $WorkingDir).Path
if (![string]::IsNullOrWhiteSpace($IconPath) -and (Test-Path -LiteralPath $IconPath)) {
    $IconPath = (Resolve-Path -LiteralPath $IconPath).Path
} else {
    $IconPath = $null
}

$ws = New-Object -ComObject WScript.Shell
$desktop = [System.Environment]::GetFolderPath('Desktop')
if ([string]::IsNullOrWhiteSpace($desktop)) { throw 'Windows Desktop folder could not be found.' }
$shortcutPath = [System.IO.Path]::Combine($desktop, "DeskTab.lnk")

$shortcut = $ws.CreateShortcut($shortcutPath)
$shortcut.TargetPath = "$env:SystemRoot\System32\cmd.exe"
$shortcut.Arguments = "/c `"`"$TargetBat`"`""
$shortcut.WorkingDirectory = $WorkingDir
$shortcut.WindowStyle = 7  # the launcher console stays minimised
if (![string]::IsNullOrWhiteSpace($IconPath) -and (Test-Path -LiteralPath $IconPath)) {
    $shortcut.IconLocation = "$IconPath,0"
}
$shortcut.Description = "DeskTab - Turn Your PC Screen into a Mobile Tablet (by jeaxwdd)"
$shortcut.Save()
if (!(Test-Path -LiteralPath $shortcutPath)) { throw "Shortcut was not created: $shortcutPath" }

Write-Host "Shortcut created and verified at: $shortcutPath"
