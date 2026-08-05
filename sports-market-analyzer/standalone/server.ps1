[CmdletBinding()]
param(
    [ValidateSet("Start", "Serve", "Stop")]
    [string]$Mode = "Start"
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = "Stop"

$Script:AppName = "SportsMarketAnalyzer"
$Script:BindAddress = "127.0.0.1"
$Script:Port = 3022
$Script:StateDirectory = Join-Path $env:LOCALAPPDATA $Script:AppName
$Script:StatePath = Join-Path $Script:StateDirectory "server-state.json"
$Script:StopPath = Join-Path $Script:StateDirectory "stop-request.json"
$Script:LogPath = Join-Path $Script:StateDirectory "server.log"
$Script:ErrorLogPath = Join-Path $Script:StateDirectory "server-error.log"
$Script:WwwRoot = Join-Path $PSScriptRoot "www"
$Script:ServerVersion = 1

function Ensure-StateDirectory {
    if (-not (Test-Path -LiteralPath $Script:StateDirectory -PathType Container)) {
        New-Item -ItemType Directory -Path $Script:StateDirectory -Force | Out-Null
    }
}

function Read-JsonFile {
    param([Parameter(Mandatory = $true)][string]$Path)

    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        return $null
    }

    try {
        return (Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json)
    }
    catch {
        return $null
    }
}

function Write-JsonFileAtomic {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)]$Value
    )

    $temporaryPath = "$Path.$PID.tmp"
    $json = $Value | ConvertTo-Json -Depth 5 -Compress
    [System.IO.File]::WriteAllText($temporaryPath, $json, (New-Object System.Text.UTF8Encoding($false)))
    Move-Item -LiteralPath $temporaryPath -Destination $Path -Force
}

function Get-ProcessIdentity {
    param([Parameter(Mandatory = $true)][int]$ProcessId)

    try {
        $process = Get-Process -Id $ProcessId -ErrorAction Stop
        return [PSCustomObject]@{
            Process = $process
            StartTimeFileTimeUtc = $process.StartTime.ToUniversalTime().ToFileTimeUtc().ToString([System.Globalization.CultureInfo]::InvariantCulture)
        }
    }
    catch {
        return $null
    }
}

function Test-StateReferencesLiveProcess {
    param($State)

    if ($null -eq $State -or $null -eq $State.Pid -or $null -eq $State.StartTimeFileTimeUtc) {
        return $false
    }

    try {
        $identity = Get-ProcessIdentity -ProcessId ([int]$State.Pid)
        return ($null -ne $identity -and $identity.StartTimeFileTimeUtc -eq [string]$State.StartTimeFileTimeUtc)
    }
    catch {
        return $false
    }
}

function Test-StateOwnsLiveProcess {
    param($State)

    if (-not (Test-StateReferencesLiveProcess -State $State)) {
        return $false
    }

    try {
        return ([string]$State.ScriptPath -eq [System.IO.Path]::GetFullPath($PSCommandPath))
    }
    catch {
        return $false
    }
}

function Test-PortAcceptingConnections {
    param([int]$TimeoutMilliseconds = 250)

    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $pending = $client.BeginConnect($Script:BindAddress, $Script:Port, $null, $null)
        if (-not $pending.AsyncWaitHandle.WaitOne($TimeoutMilliseconds, $false)) {
            return $false
        }
        $client.EndConnect($pending)
        return $true
    }
    catch {
        return $false
    }
    finally {
        $client.Close()
    }
}

function Test-HealthEndpoint {
    param([int]$TimeoutMilliseconds = 700)

    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $pending = $client.BeginConnect($Script:BindAddress, $Script:Port, $null, $null)
        if (-not $pending.AsyncWaitHandle.WaitOne($TimeoutMilliseconds, $false)) {
            return $false
        }
        $client.EndConnect($pending)
        $client.ReceiveTimeout = $TimeoutMilliseconds
        $client.SendTimeout = $TimeoutMilliseconds
        $stream = $client.GetStream()
        $requestBytes = [System.Text.Encoding]::ASCII.GetBytes("GET /__health HTTP/1.1`r`nHost: localhost`r`nConnection: close`r`n`r`n")
        $stream.Write($requestBytes, 0, $requestBytes.Length)
        $buffer = New-Object byte[] 512
        $read = $stream.Read($buffer, 0, $buffer.Length)
        if ($read -le 0) {
            return $false
        }
        $response = [System.Text.Encoding]::ASCII.GetString($buffer, 0, $read)
        return $response.StartsWith("HTTP/1.1 200 ", [System.StringComparison]::Ordinal)
    }
    catch {
        return $false
    }
    finally {
        $client.Close()
    }
}

function Remove-StaleState {
    if (Test-Path -LiteralPath $Script:StatePath -PathType Leaf) {
        Remove-Item -LiteralPath $Script:StatePath -Force -ErrorAction SilentlyContinue
    }
    if (Test-Path -LiteralPath $Script:StopPath -PathType Leaf) {
        Remove-Item -LiteralPath $Script:StopPath -Force -ErrorAction SilentlyContinue
    }
}

function Start-ServerProcess {
    Ensure-StateDirectory
    $state = Read-JsonFile -Path $Script:StatePath
    $launchedProcess = $null

    if (Test-StateOwnsLiveProcess -State $state) {
        if (Test-HealthEndpoint) {
            Write-Host "Aplicatia ruleaza deja la http://localhost:$($Script:Port)."
            return
        }
        Write-Host "Instanta proprie porneste deja. Astept readiness..."
    }
    else {
        if ($null -ne $state) {
            if (Test-StateReferencesLiveProcess -State $state) {
                throw "Exista deja o instanta Sports Market Analyzer pornita din alta locatie. Opreste acea instanta cu stop.bat din folderul ei."
            }
            Remove-StaleState
        }

        if (Test-PortAcceptingConnections) {
            throw "Portul $($Script:Port) este ocupat de alt proces. Inchide procesul respectiv sau elibereaza portul, apoi incearca din nou."
        }

        if (-not (Test-Path -LiteralPath $Script:WwwRoot -PathType Container)) {
            throw "Directorul aplicatiei offline lipseste: $($Script:WwwRoot)"
        }

        $powershellPath = Join-Path $PSHOME "powershell.exe"
        if (-not (Test-Path -LiteralPath $powershellPath -PathType Leaf)) {
            $powershellPath = (Get-Process -Id $PID).Path
        }

        Remove-Item -LiteralPath $Script:LogPath, $Script:ErrorLogPath -Force -ErrorAction SilentlyContinue
        $quotedScriptPath = '"{0}"' -f $PSCommandPath.Replace('"', '\"')
        $arguments = "-NoProfile -ExecutionPolicy Bypass -File $quotedScriptPath -Mode Serve"
        $launchedProcess = Start-Process -FilePath $powershellPath -ArgumentList $arguments -WindowStyle Hidden -WorkingDirectory $PSScriptRoot -RedirectStandardOutput $Script:LogPath -RedirectStandardError $Script:ErrorLogPath -PassThru
        Write-Host "Serverul local a fost lansat (PID $($launchedProcess.Id)). Astept readiness..."
    }

    $deadline = [DateTime]::UtcNow.AddSeconds(15)
    while ([DateTime]::UtcNow -lt $deadline) {
        Start-Sleep -Milliseconds 150
        $currentState = Read-JsonFile -Path $Script:StatePath
        if (Test-StateOwnsLiveProcess -State $currentState) {
            if (Test-HealthEndpoint) {
                Write-Host "Serverul este pregatit la http://localhost:$($Script:Port)."
                return
            }
        }
        elseif ($null -ne $launchedProcess) {
            # Procesul nou poate ocupa portul cu putin timp inainte sa scrie fisierul
            # de stare. Cat timp exact procesul lansat de noi ruleaza, readiness-ul
            # continua in loc sa il confunde cu un proces strain.
            $launchedProcess.Refresh()
            if ($launchedProcess.HasExited) {
                $details = ""
                if (Test-Path -LiteralPath $Script:ErrorLogPath -PathType Leaf) {
                    $errorContent = Get-Content -LiteralPath $Script:ErrorLogPath -Raw -ErrorAction SilentlyContinue
                    if (-not [string]::IsNullOrWhiteSpace([string]$errorContent)) {
                        $details = " Detalii: $(([string]$errorContent).Trim())"
                    }
                }
                throw "Procesul server s-a inchis inainte sa devina disponibil.$details"
            }
            continue
        }
        elseif (-not (Test-PortAcceptingConnections)) {
            continue
        }
        else {
            throw "Portul $($Script:Port) a fost ocupat de alt proces in timpul pornirii."
        }
    }

    $details = ""
    if (Test-Path -LiteralPath $Script:ErrorLogPath -PathType Leaf) {
        $errorContent = Get-Content -LiteralPath $Script:ErrorLogPath -Raw -ErrorAction SilentlyContinue
        if (-not [string]::IsNullOrWhiteSpace([string]$errorContent)) {
            $details = " Detalii: $(([string]$errorContent).Trim())"
        }
    }
    throw "Serverul local nu a devenit disponibil in 15 secunde.$details"
}

function Stop-ServerProcess {
    Ensure-StateDirectory
    $state = Read-JsonFile -Path $Script:StatePath
    if ($null -eq $state) {
        Write-Host "Aplicatia nu ruleaza (nu exista stare locala)."
        return
    }

    if (-not (Test-StateOwnsLiveProcess -State $state)) {
        if (Test-StateReferencesLiveProcess -State $state) {
            throw "Starea locala apartine unei instante pornite din alta locatie. Niciun proces si niciun fisier de stare nu au fost modificate."
        }
        Remove-StaleState
        throw "Starea locala era expirata sau nu corespundea procesului. Niciun proces nu a fost oprit."
    }

    if ($null -eq $state.Token) {
        throw "Starea locala nu contine tokenul instantei. Niciun proces nu a fost oprit."
    }

    $request = [ordered]@{
        Pid = [int]$state.Pid
        StartTimeFileTimeUtc = [string]$state.StartTimeFileTimeUtc
        Token = [string]$state.Token
        RequestedAtUtc = [DateTime]::UtcNow.ToString("o")
    }
    Write-JsonFileAtomic -Path $Script:StopPath -Value $request

    $deadline = [DateTime]::UtcNow.AddSeconds(6)
    while ([DateTime]::UtcNow -lt $deadline) {
        Start-Sleep -Milliseconds 150
        $identity = Get-ProcessIdentity -ProcessId ([int]$state.Pid)
        if ($null -eq $identity) {
            Remove-StaleState
            Write-Host "Aplicatia a fost oprita."
            return
        }
        if ($identity.StartTimeFileTimeUtc -ne [string]$state.StartTimeFileTimeUtc) {
            Remove-StaleState
            throw "PID-ul a fost reutilizat de alt proces. Noul proces nu a fost oprit."
        }
    }

    $finalIdentity = Get-ProcessIdentity -ProcessId ([int]$state.Pid)
    if ($null -ne $finalIdentity -and $finalIdentity.StartTimeFileTimeUtc -eq [string]$state.StartTimeFileTimeUtc) {
        Stop-Process -Id ([int]$state.Pid) -Force -ErrorAction Stop
        Start-Sleep -Milliseconds 200
        Remove-StaleState
        Write-Host "Aplicatia a fost oprita fortat, dupa validarea PID-ului si a timpului de pornire."
        return
    }

    Remove-StaleState
    Write-Host "Aplicatia a fost oprita."
}

function Get-ReasonPhrase {
    param([int]$StatusCode)

    switch ($StatusCode) {
        200 { return "OK" }
        400 { return "Bad Request" }
        403 { return "Forbidden" }
        404 { return "Not Found" }
        405 { return "Method Not Allowed" }
        414 { return "URI Too Long" }
        415 { return "Unsupported Media Type" }
        431 { return "Request Header Fields Too Large" }
        500 { return "Internal Server Error" }
        default { return "Error" }
    }
}

function Send-Response {
    param(
        [Parameter(Mandatory = $true)][System.Net.Sockets.NetworkStream]$Stream,
        [Parameter(Mandatory = $true)][int]$StatusCode,
        [Parameter(Mandatory = $true)][string]$ContentType,
        [Parameter(Mandatory = $true)][byte[]]$Body,
        [Parameter(Mandatory = $true)][bool]$IncludeBody,
        [hashtable]$AdditionalHeaders = @{}
    )

    $reason = Get-ReasonPhrase -StatusCode $StatusCode
    $headers = New-Object System.Collections.Generic.List[string]
    $headers.Add("HTTP/1.1 $StatusCode $reason")
    $headers.Add("Content-Type: $ContentType")
    $headers.Add("Content-Length: $($Body.Length)")
    $headers.Add("Connection: close")
    $headers.Add("Cache-Control: no-store")
    $headers.Add("Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'none'; font-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
    $headers.Add("X-Content-Type-Options: nosniff")
    $headers.Add("Referrer-Policy: no-referrer")
    foreach ($headerName in $AdditionalHeaders.Keys) {
        $headers.Add("$headerName`: $($AdditionalHeaders[$headerName])")
    }
    $headerBytes = [System.Text.Encoding]::ASCII.GetBytes(($headers -join "`r`n") + "`r`n`r`n")
    $Stream.Write($headerBytes, 0, $headerBytes.Length)
    if ($IncludeBody -and $Body.Length -gt 0) {
        $Stream.Write($Body, 0, $Body.Length)
    }
    $Stream.Flush()
}

function Send-TextError {
    param(
        [Parameter(Mandatory = $true)][System.Net.Sockets.NetworkStream]$Stream,
        [Parameter(Mandatory = $true)][int]$StatusCode,
        [Parameter(Mandatory = $true)][string]$Message,
        [bool]$IncludeBody = $true,
        [hashtable]$AdditionalHeaders = @{}
    )

    $bytes = [System.Text.Encoding]::UTF8.GetBytes("$Message`r`n")
    Send-Response -Stream $Stream -StatusCode $StatusCode -ContentType "text/plain; charset=utf-8" -Body $bytes -IncludeBody $IncludeBody -AdditionalHeaders $AdditionalHeaders
}

function Read-RequestHeaders {
    param([Parameter(Mandatory = $true)][System.Net.Sockets.NetworkStream]$Stream)

    $maximumHeaderBytes = 16384
    $headerDeadlineMilliseconds = 4000
    $pollIntervalMilliseconds = 10
    $bytes = New-Object System.Collections.Generic.List[byte]
    $buffer = New-Object byte[] 1024
    $matched = 0
    $stopwatch = [System.Diagnostics.Stopwatch]::StartNew()

    while ($bytes.Count -lt $maximumHeaderBytes) {
        $remainingMilliseconds = $headerDeadlineMilliseconds - [int]$stopwatch.ElapsedMilliseconds
        if ($remainingMilliseconds -le 0) {
            return [PSCustomObject]@{ Complete = $false; TooLarge = $false; TimedOut = $true; Bytes = $bytes.ToArray() }
        }

        if (-not $Stream.DataAvailable) {
            [System.Threading.Thread]::Sleep([Math]::Min($pollIntervalMilliseconds, $remainingMilliseconds))
            continue
        }

        $bytesToRead = [Math]::Min($buffer.Length, $maximumHeaderBytes - $bytes.Count)
        $read = $Stream.Read($buffer, 0, $bytesToRead)
        if ($read -le 0) {
            break
        }

        for ($index = 0; $index -lt $read; $index++) {
            $value = [int]$buffer[$index]
            $bytes.Add([byte]$value)
            switch ($matched) {
                0 { if ($value -eq 13) { $matched = 1 } }
                1 { if ($value -eq 10) { $matched = 2 } elseif ($value -ne 13) { $matched = 0 } }
                2 { if ($value -eq 13) { $matched = 3 } else { $matched = 0 } }
                3 {
                    if ($value -eq 10) {
                        return [PSCustomObject]@{ Complete = $true; TooLarge = $false; TimedOut = $false; Bytes = $bytes.ToArray() }
                    }
                    $matched = 0
                }
            }
        }
    }

    return [PSCustomObject]@{
        Complete = $false
        TooLarge = ($bytes.Count -ge $maximumHeaderBytes)
        TimedOut = $false
        Bytes = $bytes.ToArray()
    }
}

function Resolve-StaticFile {
    param([Parameter(Mandatory = $true)][string]$RequestPath)

    try {
        $decodedPath = [System.Uri]::UnescapeDataString($RequestPath)
    }
    catch {
        return [PSCustomObject]@{ StatusCode = 400; Path = $null; ContentType = $null }
    }

    if ($decodedPath.IndexOf([char]0) -ge 0) {
        return [PSCustomObject]@{ StatusCode = 400; Path = $null; ContentType = $null }
    }

    $rootFull = [System.IO.Path]::GetFullPath($Script:WwwRoot)
    $trimCharacters = [char[]]@([char]47, [char]92)
    $rootPrefix = $rootFull.TrimEnd($trimCharacters) + [System.IO.Path]::DirectorySeparatorChar
    $relativePath = $decodedPath.TrimStart($trimCharacters).Replace([char]47, [System.IO.Path]::DirectorySeparatorChar)
    if ([string]::IsNullOrWhiteSpace($relativePath)) {
        $relativePath = "index.html"
    }

    try {
        $candidate = [System.IO.Path]::GetFullPath((Join-Path $rootFull $relativePath))
    }
    catch {
        return [PSCustomObject]@{ StatusCode = 403; Path = $null; ContentType = $null }
    }

    if (-not $candidate.StartsWith($rootPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
        return [PSCustomObject]@{ StatusCode = 403; Path = $null; ContentType = $null }
    }

    $extension = [System.IO.Path]::GetExtension($candidate).ToLowerInvariant()
    if ([string]::IsNullOrEmpty($extension)) {
        $candidate = Join-Path $rootFull "index.html"
        $extension = ".html"
    }

    $mimeTypes = @{
        ".html" = "text/html; charset=utf-8"
        ".css" = "text/css; charset=utf-8"
        ".js" = "application/javascript; charset=utf-8"
    }
    if (-not $mimeTypes.ContainsKey($extension)) {
        return [PSCustomObject]@{ StatusCode = 415; Path = $null; ContentType = $null }
    }

    if (-not (Test-Path -LiteralPath $candidate -PathType Leaf)) {
        return [PSCustomObject]@{ StatusCode = 404; Path = $null; ContentType = $null }
    }

    return [PSCustomObject]@{ StatusCode = 200; Path = $candidate; ContentType = $mimeTypes[$extension] }
}

function Handle-Client {
    param([Parameter(Mandatory = $true)][System.Net.Sockets.TcpClient]$Client)

    $Client.ReceiveTimeout = 5000
    $Client.SendTimeout = 5000
    $stream = $Client.GetStream()
    try {
        $headerResult = Read-RequestHeaders -Stream $stream
        if ($headerResult.TimedOut) {
            return
        }
        if (-not $headerResult.Complete) {
            if ($headerResult.TooLarge) {
                Send-TextError -Stream $stream -StatusCode 431 -Message "Request headers too large."
            }
            else {
                Send-TextError -Stream $stream -StatusCode 400 -Message "Incomplete request."
            }
            return
        }

        $headerText = [System.Text.Encoding]::ASCII.GetString($headerResult.Bytes)
        $lines = $headerText -split "`r`n"
        if ($lines.Count -lt 1 -or $lines[0].Length -gt 2048) {
            Send-TextError -Stream $stream -StatusCode 414 -Message "Request target too long."
            return
        }

        $requestParts = $lines[0].Split(' ')
        if ($requestParts.Count -ne 3 -or $requestParts[2] -notin @("HTTP/1.0", "HTTP/1.1")) {
            Send-TextError -Stream $stream -StatusCode 400 -Message "Malformed request line."
            return
        }

        $method = $requestParts[0].ToUpperInvariant()
        $includeBody = $method -ne "HEAD"
        if ($method -notin @("GET", "HEAD")) {
            Send-TextError -Stream $stream -StatusCode 405 -Message "Only GET and HEAD are supported." -IncludeBody $includeBody -AdditionalHeaders @{ "Allow" = "GET, HEAD" }
            return
        }

        $target = $requestParts[1]
        if ($target.Length -gt 2048) {
            Send-TextError -Stream $stream -StatusCode 414 -Message "Request target too long." -IncludeBody $includeBody
            return
        }
        if (-not $target.StartsWith("/", [System.StringComparison]::Ordinal)) {
            Send-TextError -Stream $stream -StatusCode 400 -Message "Only origin-form request targets are supported." -IncludeBody $includeBody
            return
        }

        $questionMark = $target.IndexOf('?')
        $requestPath = if ($questionMark -ge 0) { $target.Substring(0, $questionMark) } else { $target }
        if ($requestPath -eq "/__health") {
            $healthBody = [System.Text.Encoding]::UTF8.GetBytes('{"status":"ok","service":"sports-market-analyzer-standalone"}')
            Send-Response -Stream $stream -StatusCode 200 -ContentType "application/json; charset=utf-8" -Body $healthBody -IncludeBody $includeBody
            return
        }

        $resolved = Resolve-StaticFile -RequestPath $requestPath
        if ($resolved.StatusCode -ne 200) {
            Send-TextError -Stream $stream -StatusCode $resolved.StatusCode -Message (Get-ReasonPhrase -StatusCode $resolved.StatusCode) -IncludeBody $includeBody
            return
        }

        $body = [System.IO.File]::ReadAllBytes($resolved.Path)
        Send-Response -Stream $stream -StatusCode 200 -ContentType $resolved.ContentType -Body $body -IncludeBody $includeBody
    }
    catch [System.IO.IOException] {
        # Clientul a inchis conexiunea sau a depasit timeout-ul.
    }
    catch {
        try {
            Send-TextError -Stream $stream -StatusCode 500 -Message "Internal server error."
        }
        catch {
            # Conexiunea nu mai poate primi un raspuns.
        }
    }
    finally {
        $stream.Dispose()
        $Client.Close()
    }
}

function Test-StopRequested {
    param(
        [Parameter(Mandatory = $true)][string]$Token,
        [Parameter(Mandatory = $true)][string]$StartTimeFileTimeUtc
    )

    $request = Read-JsonFile -Path $Script:StopPath
    if ($null -eq $request) {
        return $false
    }

    return ([int]$request.Pid -eq $PID -and
        [string]$request.StartTimeFileTimeUtc -eq $StartTimeFileTimeUtc -and
        [string]$request.Token -eq $Token)
}

function Start-Serving {
    Ensure-StateDirectory
    if (-not (Test-Path -LiteralPath $Script:WwwRoot -PathType Container)) {
        throw "Directorul web lipseste: $($Script:WwwRoot)"
    }

    $localAddress = [System.Net.IPAddress]::Parse($Script:BindAddress)
    $listener = New-Object System.Net.Sockets.TcpListener -ArgumentList $localAddress, $Script:Port
    try {
        $listener.Start()
    }
    catch [System.Net.Sockets.SocketException] {
        throw "Nu se poate lega exclusiv la $($Script:BindAddress):$($Script:Port). Portul este ocupat sau indisponibil."
    }

    $identity = Get-ProcessIdentity -ProcessId $PID
    if ($null -eq $identity) {
        $listener.Stop()
        throw "Nu s-a putut valida identitatea procesului server."
    }

    $token = [Guid]::NewGuid().ToString("N")
    $state = [ordered]@{
        Version = $Script:ServerVersion
        Pid = $PID
        StartTimeFileTimeUtc = $identity.StartTimeFileTimeUtc
        Token = $token
        ScriptPath = [System.IO.Path]::GetFullPath($PSCommandPath)
        RootPath = [System.IO.Path]::GetFullPath($PSScriptRoot)
        Address = $Script:BindAddress
        Port = $Script:Port
        ReadyAtUtc = [DateTime]::UtcNow.ToString("o")
    }
    Remove-Item -LiteralPath $Script:StopPath -Force -ErrorAction SilentlyContinue
    Write-JsonFileAtomic -Path $Script:StatePath -Value $state
    Write-Output "Listening on http://$($Script:BindAddress):$($Script:Port)"

    try {
        while (-not (Test-StopRequested -Token $token -StartTimeFileTimeUtc $identity.StartTimeFileTimeUtc)) {
            if ($listener.Pending()) {
                $client = $listener.AcceptTcpClient()
                Handle-Client -Client $client
            }
            else {
                Start-Sleep -Milliseconds 75
            }
        }
    }
    finally {
        $listener.Stop()
        $currentState = Read-JsonFile -Path $Script:StatePath
        if ($null -ne $currentState -and [int]$currentState.Pid -eq $PID -and [string]$currentState.StartTimeFileTimeUtc -eq $identity.StartTimeFileTimeUtc) {
            Remove-StaleState
        }
    }
}

try {
    switch ($Mode) {
        "Start" { Start-ServerProcess }
        "Serve" { Start-Serving }
        "Stop" { Stop-ServerProcess }
    }
    exit 0
}
catch {
    Write-Error $_.Exception.Message
    exit 1
}
