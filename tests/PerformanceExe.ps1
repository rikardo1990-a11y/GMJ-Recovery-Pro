# Run the exact release artifact in a disposable directory on the hosted Windows runner.
$ErrorActionPreference='Stop'
$exe=(Resolve-Path .\GMJ-Recovery-Pro.exe).Path
$hash=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
$declared=(Get-Content -LiteralPath ($exe+'.sha256') -Raw).Trim()
if($declared -notmatch ('^'+$hash+'\s+GMJ-Recovery-Pro\.exe$')){throw 'Executable SHA-256 mismatch'}
$base=Join-Path $env:RUNNER_TEMP ('gmj-desktop-'+[guid]::NewGuid())
$data=Join-Path $base 'GMJ-Recovery-Dados'
[void][IO.Directory]::CreateDirectory($data)
[IO.File]::WriteAllText((Join-Path $data 'atualizacao-automatica.txt'),'DESATIVADO')
$target=Join-Path $base 'GMJ Recovery Pro.exe'
Copy-Item -LiteralPath $exe -Destination $target
$native=Start-Process -FilePath $target -WorkingDirectory $base -PassThru
$limit=[datetime]::UtcNow.AddSeconds(50)
$found=$false
while([datetime]::UtcNow -lt $limit -and -not $native.HasExited){
    $hostPid=Get-CimInstance -ClassName Win32_Process -Filter ("ParentProcessId="+$native.Id+" AND Name='powershell.exe'") |
        Select-Object -ExpandProperty ProcessId -First 1
    if($hostPid){
        $child=Get-Process -Id $hostPid -ErrorAction SilentlyContinue
        if($child -and $child.MainWindowTitle -like ('GMJ Recovery Pro*'+$env:GMJ_TEST_VERSION+'*')){
            $found=$true
            break
        }
    }
    Start-Sleep -Milliseconds 400
}
if(-not $found){
    $logPath=Join-Path $data 'abertura.log'
    if(Test-Path -LiteralPath $logPath){Get-Content -LiteralPath $logPath -Tail 5}
    throw 'No main Recovery window in Windows smoke test'
}
if(-not $child.CloseMainWindow()){throw 'Cannot request normal shutdown'}
if(-not $native.WaitForExit(30000) -or $native.ExitCode -ne 0){throw 'Native launcher did not exit successfully'}
if((Get-Content -LiteralPath (Join-Path $data 'abertura.log') -Raw) -notmatch 'Interface encerrada normalmente'){throw 'No clean shutdown record'}
Write-Host 'Verified release checksum, actual EXE startup, Windows title and normal shutdown in disposable workspace.'
