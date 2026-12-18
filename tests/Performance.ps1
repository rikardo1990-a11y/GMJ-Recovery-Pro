$ErrorActionPreference = 'Stop'
$cs = @(Get-ChildItem "$PSScriptRoot\..\src\pc-lento\*.cs" | ForEach-Object { $_.FullName })
$cs += (Join-Path $PSScriptRoot 'PerformanceTests.cs')
# The CodeDom compiler on Windows PowerShell 5.1 must see UTF-8 BOMs.
$code = @($cs | ForEach-Object { [IO.File]::ReadAllText($_, [Text.Encoding]::UTF8) })
$dir = Join-Path $env:RUNNER_TEMP ('gmj-perf-' + [guid]::NewGuid())
[void][IO.Directory]::CreateDirectory($dir)
try {
    $files = @(for ($i=0; $i -lt $cs.Length; $i++) {
        $file = Join-Path $dir ([IO.Path]::GetFileName($cs[$i]))
        [IO.File]::WriteAllText($file, $code[$i], [Text.UTF8Encoding]::new($true))
        $file
    })
    Add-Type -Path $files -ReferencedAssemblies @('System.dll','System.Core.dll','System.Drawing.dll','System.Windows.Forms.dll','System.Management.dll','System.Xml.dll')
    [GMJ.Performance.PerformanceTests]::Run()
} finally {
    [IO.Directory]::Delete($dir,$true)
}
