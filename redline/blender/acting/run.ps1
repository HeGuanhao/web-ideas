# Run from a PowerShell prompt. Every Blender pass reopens a saved scene.
[CmdletBinding()]
param(
    [ValidateSet('source','check','reference','polish','main','plates','closeups','angles','clips','reports','package','test')]
    [string[]]$Step = @('test'),
    [string]$CacheRoot = $env:REDLINE_ACTING,
    [string]$PackageRoot = '',
    [string]$Blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe',
    [string]$Python = ''
)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
if (!$CacheRoot) { $CacheRoot = Join-Path $root 'blender/scratch/cues' }
if (!$PackageRoot) { $PackageRoot = Join-Path $root '../../outputs/REDLINE-V3-Motion' }
$cache = [IO.Path]::GetFullPath($CacheRoot)
$package = [IO.Path]::GetFullPath($PackageRoot)
if (!$Python) { $Python = Join-Path (Split-Path -Parent $Blender) '5.3/python/bin/python.exe' }
$steps = '-b','--factory-startup','-t','5','--disable-autoexec'
$original = 'blender/driver-v2-cruise-b2.blend'
$portrait = 'blender/driver-v2-cruise-b2-window.blend'
$master = 'blender/driver-v2-cruise-b2-motion.blend'
$window = 'blender/driver-v2-cruise-b2-motion-window.blend'
$oldCache = $env:REDLINE_ACTING
$oldPaths = $env:PYTHONPATH
$oldModules = $env:NODE_PATH
$oldOMP = $env:OMP_NUM_THREADS
$oldBLAS = $env:OPENBLAS_NUM_THREADS

function Invoke-TakeBlender {
    param([string]$Project,[string]$Source,[string[]]$Parameters=@())
    $scriptPath = Join-Path $PSScriptRoot ($Source + '.py')
    Write-Host "Blender  $Project  $Source  $Parameters"
    & $Blender @steps $Project --python-exit-code 1 -P $scriptPath -- @Parameters
    if ($LASTEXITCODE) { throw "Blender pass stopped in $Source. Code $LASTEXITCODE." }
}
function Invoke-TakePython {
    param([string]$Source,[string[]]$Parameters=@())
    & $Python -X utf8 (Join-Path $PSScriptRoot ($Source + '.py')) @Parameters
    if ($LASTEXITCODE) { throw "Python pass stopped in $Source. Code $LASTEXITCODE." }
}
function Write-TakeFrames {
    param([string]$Project,[string]$Sub,[int]$Width,[int]$Samples,[int]$Level,[string[]]$Shots)
    $jobArgs = @((Join-Path $cache $Sub),$Width,$Samples,$Level) + $Shots
    Invoke-TakeBlender $Project 'frames' $jobArgs
}
function Write-TakeMovies {
    param([string[]]$Names)
    Invoke-TakePython 'editor' (@($package) + $Names)
}

Push-Location -LiteralPath $root
try {
    [void][IO.Directory]::CreateDirectory($cache)
    $env:REDLINE_ACTING = $cache
    $env:PYTHONPATH = (@(
        (Join-Path $root 'blender/scratch/figure/pydeps'),
        (Join-Path $root 'blender/scratch/seat/dependencies'),
        $oldPaths) | Where-Object { $_ }) -join [IO.Path]::PathSeparator
    $env:NODE_PATH = (@(
        (Join-Path $root 'blender/scratch/figure/test-deps/node_modules'),
        $oldModules) | Where-Object { $_ }) -join [IO.Path]::PathSeparator
    $env:OMP_NUM_THREADS='2'
    $env:OPENBLAS_NUM_THREADS='2'
    foreach ($section in $Step) {
        Write-Host "B2 / 03  $section"
        switch ($section) {
            'source' {
                # Keep all B2 sources intact and publish to new file names.
                # A new cache directory is essential when changing the actions.
                if (Test-Path -LiteralPath (Join-Path $cache 'cinema')) {
                    throw 'Choose a fresh -CacheRoot for a new bake. Existing video frames remain untouched.'
                }
                Invoke-TakeBlender $portrait 'survey'
                Invoke-TakePython 'knuckles'
                Invoke-TakePython 'elastic'
                $cinema = Join-Path $cache 'screen1.blend'
                $studio = Join-Path $cache 'bench1.blend'
                Invoke-TakeBlender $portrait 'native' @($cinema,'face','sleeves')
                Invoke-TakeBlender $original 'native' @($studio,'face','sleeves')
                $rawWindow = Join-Path $cache 'unfaired-window.blend'
                $rawMaster = Join-Path $cache 'unfaired-full.blend'
                Invoke-TakeBlender $cinema 'publish' @($rawWindow)
                Invoke-TakeBlender $studio 'publish' @($rawMaster)
                Invoke-TakeBlender $rawWindow 'throat_capture'
                Invoke-TakePython 'throat'
                Invoke-TakeBlender $rawWindow 'throat_install' @($window)
                Invoke-TakeBlender $rawMaster 'throat_install' @($master)
            }
            'check' {
                Invoke-TakeBlender $window 'verify'
                Invoke-TakeBlender $master 'verify'
                Invoke-TakeBlender $window 'check_hands' @('all')
                Invoke-TakeBlender $window 'contact_sheet' @('all')
            }
            'reference' {
                Invoke-TakeBlender $window 'reference_motion' @((Join-Path $cache 'B2-motion.npz'))
            }
            'polish' {
                Invoke-TakeBlender $window 'safety_pass'
                Invoke-TakeBlender $master 'safety_pass'
            }
            'main' {
                Write-TakeFrames $window 'cinema' 1920 26 1 @('cab@131,61,89,173,202','cab@61:252')
                Write-TakeMovies @('turn','window')
            }
            'plates' {
                Write-TakeFrames $window 'plates' 1740 32 1 @('actor@61','irises@89,131','throat@105','knit@173','ivory@163','index@173','bevel@178','over@131')
                Write-TakeFrames $master 'plates' 1740 32 1 @('far@131','atlas@131','rigside@131')
                Write-TakeMovies @('stills')
            }
            'closeups' {
                Write-TakeFrames $window 'detail' 1250 22 0 @('actor@131,61,89,202','actor@61:252')
                Write-TakeMovies @('portrait')
                Write-TakeFrames $window 'detail' 1392 17 0 @('ivory@61,163,178','index@61,163,178','ivory@61:252','index@61:252')
                Write-TakeMovies @('tap')
            }
            'angles' {
                Write-TakeFrames $master 'angles' 1340 16 0 @('rig@61,131,163','rig@61:252')
                Write-TakeMovies @('rig','all')
                Write-TakeFrames $window 'angles' 1344 16 0 @('sidelong@61,131,173','sidelong@61:252')
                Write-TakeMovies @('side')
                Write-TakeFrames $master 'angles' 1216 16 0 @('arc@61,131,173','arc@61:252')
                Write-TakeMovies @('wheel')
            }
            'clips' {
                Write-TakeMovies @('turn','window','portrait','tap','side','rig','wheel','all')
            }
            'reports' { Invoke-TakePython 'reports' @($package) }
            'package' {
                Write-TakeMovies @('build')
                Invoke-TakePython 'lookback' @($package)
                Invoke-TakePython 'bundle' @($package)
            }
            'test' {
                & node (Join-Path $PSScriptRoot 'check.cjs') (Join-Path $package 'index.html') (Join-Path $cache 'tests')
                if ($LASTEXITCODE) { throw "Viewer test failed. Code $LASTEXITCODE." }
            }
        }
    }
} finally {
    Pop-Location
    $env:REDLINE_ACTING=$oldCache
    $env:PYTHONPATH=$oldPaths
    $env:NODE_PATH=$oldModules
    $env:OMP_NUM_THREADS=$oldOMP
    $env:OPENBLAS_NUM_THREADS=$oldBLAS
}
