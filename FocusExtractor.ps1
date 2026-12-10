# FocusExtractor.ps1
# Portable Windows Spotlight / Bing wallpaper exporter.
# Pure ASCII source by project convention.

param(
    [string]$Config = '',
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$Root = $PSScriptRoot
$LogLines = New-Object 'System.Collections.Generic.List[string]'
$Counters = @{ scanned = 0; valid = 0; written = 0; duplicate = 0; rejected = 0; failed = 0 }

function Log {
    param([string]$Message)
    $line = '[' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + '] ' + $Message
    $script:LogLines.Add($line)
    Write-Host $line
}

function Read-Ini {
    param([string]$Path)
    $map = @{}
    $section = ''
    foreach ($raw in [IO.File]::ReadAllLines($Path)) {
        $line = $raw.Trim()
        if ($line -eq '' -or $line.StartsWith(';') -or $line.StartsWith('#')) { continue }
        if ($line.StartsWith('[') -and $line.EndsWith(']')) {
            $section = $line.Substring(1, $line.Length - 2).Trim()
            continue
        }
        $pos = $line.IndexOf('=')
        if ($pos -gt 0) {
            $key = $section + '.' + $line.Substring(0, $pos).Trim()
            $map[$key] = $line.Substring($pos + 1).Trim()
        }
    }
    return $map
}

function Get-Setting {
    param($Map, [string]$Key, [string]$Default)
    if ($Map.ContainsKey($Key)) { return [string]$Map[$Key] }
    return $Default
}

function Resolve-SettingPath {
    param([string]$Value, [string]$Base)
    if ([string]::IsNullOrWhiteSpace($Value)) { return '' }
    $v = [Environment]::ExpandEnvironmentVariables($Value)
    if (-not [IO.Path]::IsPathRooted($v)) { $v = Join-Path $Base $v }
    return [IO.Path]::GetFullPath($v)
}

function Find-CdmSource {
    $local = $env:LOCALAPPDATA
    if ([string]::IsNullOrWhiteSpace($local)) { return '' }
    $names = @(
        'Microsoft.Windows.ContentDeliveryManager_cw5n1h2txyewy',
        'Microsoft.Windows.ContentDeliveryManager_8wekyb3d8bbwe'
    )
    foreach ($n in $names) {
        $p = Join-Path $local ('Packages\' + $n + '\LocalState\Assets')
        if (Test-Path -LiteralPath $p) { return $p }
    }
    return ''
}

function Find-IrisSource {
    $local = $env:LOCALAPPDATA
    if ([string]::IsNullOrWhiteSpace($local)) { return '' }
    $p = Join-Path $local 'Packages\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\LocalCache\Microsoft\IrisService'
    if (Test-Path -LiteralPath $p) { return $p }
    return ''
}

function Get-ImageInfo {
    param([string]$Path)
    $b = [IO.File]::ReadAllBytes($Path)
    if ($b.Length -lt 24) { return $null }

    if ($b[0] -eq 0xFF -and $b[1] -eq 0xD8 -and $b[2] -eq 0xFF) {
        $sof = @(0xC0,0xC1,0xC2,0xC3,0xC5,0xC6,0xC7,0xC9,0xCA,0xCB,0xCD,0xCE,0xCF)
        $i = 2
        while ($i -lt ($b.Length - 9)) {
            if ($b[$i] -ne 0xFF) { $i++; continue }
            $m = $b[$i + 1]
            if ($m -eq 0xD8 -or $m -eq 0xD9 -or ($m -ge 0xD0 -and $m -le 0xD7)) { $i += 2; continue }
            if ($sof -contains $m) {
                $h = $b[$i + 5] * 256 + $b[$i + 6]
                $w = $b[$i + 7] * 256 + $b[$i + 8]
                if ($w -gt 0 -and $h -gt 0) { return @{ Format = 'jpg'; Width = $w; Height = $h } }
                return $null
            }
            $len = $b[$i + 2] * 256 + $b[$i + 3]
            if ($len -lt 2) { return $null }
            $i += 2 + $len
        }
        return $null
    }

    if ($b[0] -eq 0x89 -and $b[1] -eq 0x50 -and $b[2] -eq 0x4E -and $b[3] -eq 0x47) {
        $w = $b[16] * 16777216 + $b[17] * 65536 + $b[18] * 256 + $b[19]
        $h = $b[20] * 16777216 + $b[21] * 65536 + $b[22] * 256 + $b[23]
        if ($w -gt 0 -and $h -gt 0) { return @{ Format = 'png'; Width = $w; Height = $h } }
        return $null
    }

    if ($b[0] -eq 0x52 -and $b[1] -eq 0x49 -and $b[2] -eq 0x46 -and $b[3] -eq 0x46) {
        if ([Text.Encoding]::ASCII.GetString($b, 8, 4) -eq 'WEBP') {
            if ($b.Length -ge 30 -and [Text.Encoding]::ASCII.GetString($b, 12, 4) -eq 'VP8X') {
                $w = 1 + $b[24] + $b[25] * 256 + $b[26] * 65536
                $h = 1 + $b[27] + $b[28] * 256 + $b[29] * 65536
                return @{ Format = 'webp'; Width = $w; Height = $h }
            }
        }
    }
    return $null
}

function Get-FileHashCached {
    param([string]$Path)
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $fs = [IO.File]::OpenRead($Path)
        try {
            return ([BitConverter]::ToString($sha.ComputeHash($fs)) -replace '-', '').ToLowerInvariant()
        } finally { $fs.Dispose() }
    } finally { $sha.Dispose() }
}

function Add-ExistingHashes {
    param([string]$Directory, $Set)
    if (-not (Test-Path -LiteralPath $Directory)) { return }
    foreach ($f in (Get-ChildItem -LiteralPath $Directory -File -ErrorAction SilentlyContinue)) {
        try { $Set[(Get-FileHashCached $f.FullName)] = $true } catch { }
    }
}

function Process-File {
    param(
        [string]$Path,
        [string]$Tag,
        [string]$Target,
        $Seen,
        [string]$DateOverride = ''
    )
    $script:Counters.scanned++
    try {
        $item = Get-Item -LiteralPath $Path
        if ($item.Length -lt $script:MinBytes) { $script:Counters.rejected++; return }
        $info = Get-ImageInfo $Path
        if ($null -eq $info) { $script:Counters.rejected++; return }
        if ($info.Width -lt $script:MinWidth -or $info.Height -lt $script:MinHeight) {
            $script:Counters.rejected++
            return
        }
        $hash = Get-FileHashCached $Path
        if ($Seen.ContainsKey($hash)) { $script:Counters.duplicate++; return }

        if (-not [string]::IsNullOrWhiteSpace($DateOverride)) {
            $dt = [datetime]$DateOverride
        } elseif ($script:DateFrom -eq 'Today') {
            $dt = Get-Date
        } else {
            $dt = $item.LastWriteTime
        }
        $stamp = $dt.ToString('yyyyMMdd')
        $short = $hash.Substring(0, 8)
        $name = $stamp + '_' + $Tag + '_' + $short + '_' + $info.Width + 'x' + $info.Height + '.' + $info.Format
        $dest = Join-Path $Target $name
        if (Test-Path -LiteralPath $dest) {
            $Seen[$hash] = $true
            $script:Counters.duplicate++
            return
        }
        if (-not $script:DryRun) {
            Copy-Item -LiteralPath $Path -Destination $dest -Force
        }
        $Seen[$hash] = $true
        $script:Counters.written++
        Log ('WRITE ' + $Tag + ' ' + $name)
    } catch {
        $script:Counters.failed++
        Log ('FAIL ' + $Path + ' : ' + $_.Exception.Message)
    }
}

function Process-Directory {
    param([string]$Source, [string]$Tag, [string]$Buffer)
    if ([string]::IsNullOrWhiteSpace($Source) -or -not (Test-Path -LiteralPath $Source)) {
        Log ('SKIP ' + $Tag + ' source not found: ' + $Source)
        return
    }
    $files = @(Get-ChildItem -LiteralPath $Source -File -Recurse -ErrorAction SilentlyContinue)
    Log ('SCAN ' + $Tag + ' source=' + $Source + ' files=' + $files.Count)
    foreach ($f in $files) {
        $tmp = Join-Path $Buffer ([guid]::NewGuid().ToString('N'))
        try {
            Copy-Item -LiteralPath $f.FullName -Destination $tmp -Force
            $info = Get-ImageInfo $tmp
            if ($null -eq $info) {
                Process-File -Path $tmp -Tag $Tag -Target $script:BingDir -Seen $script:HashBing
                continue
            }
            if ($info.Width -gt $info.Height) {
                Process-File -Path $tmp -Tag $Tag -Target $script:Landscape -Seen $script:HashSpotlight
            } elseif ($info.Height -gt $info.Width) {
                Process-File -Path $tmp -Tag $Tag -Target $script:Portrait -Seen $script:HashSpotlight
            } else {
                $script:Counters.rejected++
                Log ('SKIP square image ' + $f.Name)
            }
        } finally {
            if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
        }
    }
}

function Process-BingLocal {
    param([string]$Source, [string]$Tag, [string]$Buffer)
    if ([string]::IsNullOrWhiteSpace($Source) -or -not (Test-Path -LiteralPath $Source)) {
        Log ('SKIP ' + $Tag + ' source not found: ' + $Source)
        return
    }
    $files = @(Get-ChildItem -LiteralPath $Source -File -Recurse -ErrorAction SilentlyContinue)
    Log ('SCAN ' + $Tag + ' source=' + $Source + ' files=' + $files.Count)
    foreach ($f in $files) {
        $tmp = Join-Path $Buffer ([guid]::NewGuid().ToString('N'))
        try {
            Copy-Item -LiteralPath $f.FullName -Destination $tmp -Force
            Process-File -Path $tmp -Tag $Tag -Target $script:BingDir -Seen $script:HashBing
        } finally {
            if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
        }
    }
}

function Process-BingApi {
    param([string]$Buffer)
    try {
        for ($idx = 0; $idx -lt $script:BingDays; $idx++) {
            $api = 'https://www.bing.com/HPImageArchive.aspx?format=js&idx=' + $idx + '&n=1&mkt=' + $script:BingMarket
            $json = Invoke-RestMethod -Uri $api -TimeoutSec 20
            if ($null -eq $json.images -or $json.images.Count -eq 0) { continue }
            $img = $json.images[0]
            $url = 'https://www.bing.com' + $img.urlbase + '_' + $script:BingResolution + '.jpg'
            $tmp = Join-Path $Buffer ([guid]::NewGuid().ToString('N') + '.jpg')
            Invoke-WebRequest -Uri $url -OutFile $tmp -TimeoutSec 60 -UseBasicParsing
            Process-File -Path $tmp -Tag 'Bing' -Target $script:BingDir -Seen $script:HashBing -DateOverride ([string]$img.startdate)
            Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue
        }
    } catch {
        $script:Counters.failed++
        Log ('FAIL Bing API : ' + $_.Exception.Message)
    }
}

# ---------- main ----------
$configPath = $Config
if ([string]::IsNullOrWhiteSpace($configPath)) { $configPath = Join-Path $Root 'config.ini' }
if (-not (Test-Path -LiteralPath $configPath)) {
    Write-Host ('Config not found: ' + $configPath)
    exit 2
}
$cfg = Read-Ini $configPath

$Landscape = Resolve-SettingPath (Get-Setting $cfg 'Paths.LandscapeDir' '.\Output\Landscape') $Root
$Portrait  = Resolve-SettingPath (Get-Setting $cfg 'Paths.PortraitDir'  '.\Output\Portrait')  $Root
$BingDir   = Resolve-SettingPath (Get-Setting $cfg 'Paths.BingDir'      '.\Output\Bing')      $Root
$LogDir    = Resolve-SettingPath (Get-Setting $cfg 'Paths.LogDir'       '.\Logs')             $Root
$TempBase  = Resolve-SettingPath (Get-Setting $cfg 'Paths.TempDir'      '')                   $Root
if ([string]::IsNullOrWhiteSpace($TempBase)) { $TempBase = [IO.Path]::GetTempPath() }

$LockSource = Resolve-SettingPath (Get-Setting $cfg 'Paths.SpotlightSource' '') $Root
if ([string]::IsNullOrWhiteSpace($LockSource)) { $LockSource = Find-CdmSource }
$DeskSource = Resolve-SettingPath (Get-Setting $cfg 'Paths.DesktopSpotlightSource' '') $Root
if ([string]::IsNullOrWhiteSpace($DeskSource)) { $DeskSource = Find-IrisSource }
$BingSource = Resolve-SettingPath (Get-Setting $cfg 'Paths.BingSource' '') $Root
if ([string]::IsNullOrWhiteSpace($BingSource)) { $BingSource = $DeskSource }

$MinWidth  = [int](Get-Setting $cfg 'Options.MinWidth'  '800')
$MinHeight = [int](Get-Setting $cfg 'Options.MinHeight' '600')
$MinBytes  = [int64](Get-Setting $cfg 'Options.MinBytes' '100000')
$DateFrom  = Get-Setting $cfg 'Options.DateFrom' 'FileTime'
$CleanTemp = (Get-Setting $cfg 'Options.CleanTemp' '1') -eq '1'
$KeepLogs  = [int](Get-Setting $cfg 'Options.KeepLogs' '10')
$BingMode  = Get-Setting $cfg 'Bing.Mode' 'Local'
$BingMarket = Get-Setting $cfg 'Bing.Market' 'zh-CN'
$BingDays   = [int](Get-Setting $cfg 'Bing.Days' '1')
$BingResolution = Get-Setting $cfg 'Bing.Resolution' '1920x1080'

$HashSpotlight = @{}
$HashBing = @{}
Add-ExistingHashes $Landscape $HashSpotlight
Add-ExistingHashes $Portrait  $HashSpotlight
Add-ExistingHashes $BingDir   $HashBing

$Buffer = Join-Path $TempBase ('FocusExtractor_' + [guid]::NewGuid().ToString('N'))
if (-not (Test-Path -LiteralPath $Buffer)) { New-Item -ItemType Directory -Path $Buffer -Force | Out-Null }
if (-not $DryRun) {
    foreach ($d in @($Landscape, $Portrait, $BingDir)) {
        if (-not (Test-Path -LiteralPath $d)) { New-Item -ItemType Directory -Path $d -Force | Out-Null }
    }
}

Log ('START dryrun=' + $DryRun + ' lock=' + $LockSource + ' desk=' + $DeskSource + ' bing=' + $BingSource)
Process-Directory -Source $LockSource -Tag 'Lock' -Buffer $Buffer

if ($BingMode -eq 'Local' -or $BingMode -eq 'Both') {
    Process-BingLocal -Source $BingSource -Tag 'Bing' -Buffer $Buffer
}
if ($BingMode -eq 'Api' -or $BingMode -eq 'Both') {
    Process-BingApi -Buffer $Buffer
}

if ($CleanTemp -and (Test-Path -LiteralPath $Buffer)) {
    Remove-Item -LiteralPath $Buffer -Recurse -Force -ErrorAction SilentlyContinue
}

$summary = 'DONE scanned=' + $Counters.scanned + ' written=' + $Counters.written +
           ' duplicate=' + $Counters.duplicate + ' rejected=' + $Counters.rejected +
           ' failed=' + $Counters.failed
Log $summary

if (-not $DryRun) {
    if (-not (Test-Path -LiteralPath $LogDir)) { New-Item -ItemType Directory -Path $LogDir -Force | Out-Null }
    $logPath = Join-Path $LogDir ((Get-Date -Format 'yyyyMMdd_HHmmss') + '.log')
    [IO.File]::WriteAllLines($logPath, $LogLines, [Text.Encoding]::UTF8)
    $old = @(Get-ChildItem -LiteralPath $LogDir -File | Sort-Object LastWriteTime -Descending | Select-Object -Skip $KeepLogs)
    foreach ($f in $old) { Remove-Item -LiteralPath $f.FullName -Force -ErrorAction SilentlyContinue }
}

if ($Counters.failed -gt 0) { exit 1 }
exit 0
