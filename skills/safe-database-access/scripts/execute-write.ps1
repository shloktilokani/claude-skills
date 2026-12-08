param(
    [Parameter(Mandatory = $true)][string]$Sql
)

# WRITE-capable wrapper around the mysql client for ONE database target (INSERT/UPDATE/DELETE/DDL).
# Same target configuration, port discovery, instance check and in-memory credentials as
# query-readonly.ps1; it drops only the statement filter, the READ ONLY session and the row cap.
# Put it under "ask" in the agent's permission settings so the user approves every call.
# --verbose echoes each statement with its rows-affected result.
# A target that is read-only by policy gets NO copy of this file.
# Exit codes: 2 config, 3 empty SQL, 4 nothing listening, 5 credential fetch, 6 wrong instance.

# ---- Target configuration (committed; the agent never edits it) --------------------------------
$TargetName       = '<target-name>'          # letters/digits/_ only; port override env is <TARGET>_DB_PORT
$DbHost           = '127.0.0.1'
$DefaultPort      = '<LOCAL_PORT>'           # used when the env override is unset and no matching proxy runs
$ExpectedInstance = '<db-instance>'          # tunnel target the listener must name; '' = local server, no check
$CredentialSource = 'secret-manager'         # 'secret-manager' (Application Default Credentials) or 'cnf'
$CredentialFile   = 'mysql-credentials.cnf'  # 'cnf' only; relative to this script; git-ignored, agent-denied
$SecretsProject   = '<project-id>'           # 'secret-manager' only
$UserSecret       = '<user-secret-name>'
$PasswordSecret   = '<password-secret-name>'
# -------------------------------------------------------------------------------------------------

$me = Split-Path -Leaf $PSCommandPath
$onWindows = ($PSVersionTable.PSEdition -eq 'Desktop') -or $IsWindows
$needed = @($TargetName, $DbHost, $ExpectedInstance)
if ($CredentialSource -eq 'secret-manager') { $needed += @($SecretsProject, $UserSecret, $PasswordSecret) }
if ($needed | Where-Object { $_ -match '^<.*>$' }) { Write-Output "ERROR: $me has unfilled placeholders in its target configuration block."; exit 2 }

# 1. No statement filter: anything may run, which is why this script sits under "ask".
$stmt = $Sql.Trim()
if (-not $stmt) { Write-Output 'ERROR: empty SQL.'; exit 3 }

$mysql = (Get-Command mysql -ErrorAction SilentlyContinue).Source
if (-not $mysql) { Write-Output 'ERROR: the mysql client is not on PATH.'; exit 2 }

# The command line of the process listening on $port (never printed: it may hold a key file path).
function Get-ListenerCommandLine([int]$port) {
    try {
        if ($onWindows) {
            $owner = (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction Stop | Select-Object -First 1).OwningProcess
            return (Get-CimInstance Win32_Process -Filter "ProcessId=$owner" -ErrorAction Stop).CommandLine
        }
        $owner = (& lsof -nP "-iTCP:$port" -sTCP:LISTEN -t 2>$null | Select-Object -First 1)
        if (-not $owner) { return $null }
        return ((& ps -o command= -p $owner 2>$null) -join ' ')
    } catch { return $null }
}

function Get-AllCommandLines {
    try {
        if ($onWindows) { return @(Get-CimInstance Win32_Process -ErrorAction Stop | ForEach-Object { $_.CommandLine } | Where-Object { $_ }) }
        return @(& ps -axo command= 2>$null)
    } catch { return @() }
}

# 2. Port: <TARGET>_DB_PORT, else the --port of a running tunnel to the expected instance, else the default.
# The instance must match exactly (a "-replica" or other suffix is a different instance).
$pattern = ":$([regex]::Escape($ExpectedInstance))(\s|$|=|\?)"
$port = [Environment]::GetEnvironmentVariable("$($TargetName.ToUpper())_DB_PORT")
if (-not $port -and $ExpectedInstance) {
    foreach ($line in Get-AllCommandLines) {
        if ($line -match $pattern -and $line -match '--port[= ](\d+)') { $port = $Matches[1]; break }
    }
}
if (-not $port) { $port = $DefaultPort }
if ($port -notmatch '^\d+$') { Write-Output "ERROR: no port for '$TargetName'. Set $($TargetName.ToUpper())_DB_PORT or fill DefaultPort."; exit 2 }
$port = [int]$port

# 3. Tunnel checks, before any credential is fetched. Starting a tunnel is the user's job.
if ($ExpectedInstance) {
    $tcp = New-Object System.Net.Sockets.TcpClient
    try { $listening = $tcp.BeginConnect($DbHost, $port, $null, $null).AsyncWaitHandle.WaitOne(3000) -and $tcp.Connected }
    catch { $listening = $false } finally { $tcp.Close() }
    if (-not $listening) { Write-Output "ERROR: nothing is listening on ${DbHost}:${port}. Ask the user to start the '$TargetName' tunnel."; exit 4 }

    $listener = Get-ListenerCommandLine $port
    if (-not $listener -or $listener -notmatch $pattern) {
        $target = 'an unidentified process'
        if ($listener -and $listener -match '[\w-]+:[\w-]+:([\w-]+)') { $target = "a tunnel to $($Matches[1])" }
        Write-Output "ERROR: ${DbHost}:${port} leads to $target, not $ExpectedInstance. Nothing was sent. Start the right tunnel or set the port override."
        exit 6
    }
}

# 4. Credentials, in memory only.
$authArgs = @()
$pass = $null
if ($CredentialSource -eq 'cnf') {
    $cnf = Join-Path $PSScriptRoot $CredentialFile
    if (-not (Test-Path $cnf)) { Write-Output "ERROR: credentials file for '$TargetName' not found. Create it from the .example.cnf."; exit 2 }
    $authArgs = @("--defaults-extra-file=$cnf")   # must be the first mysql option
} else {
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
        $token = (& gcloud auth application-default print-access-token 2>$null | Select-Object -First 1)
        if (-not $token) { throw 'no ADC token' }
        $headers = @{ Authorization = "Bearer $token" }
        $base = "https://secretmanager.googleapis.com/v1/projects/$SecretsProject/secrets"
        $u = Invoke-RestMethod -Uri "$base/$UserSecret/versions/latest:access" -Headers $headers -ErrorAction Stop
        $p = Invoke-RestMethod -Uri "$base/$PasswordSecret/versions/latest:access" -Headers $headers -ErrorAction Stop
        $user = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($u.payload.data))
        $pass = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($p.payload.data))
    } catch {
        Write-Output "ERROR: could not fetch the '$TargetName' credentials from Secret Manager project '$SecretsProject' ($($_.Exception.GetType().Name)). Run 'gcloud auth application-default login' and check secretAccessor on that project."
        exit 5
    }
    $authArgs = @('-u', $user)
}

# 5. Run. Report the rows-affected numbers --verbose prints.
$ErrorActionPreference = 'Continue'
if ($pass) { $env:MYSQL_PWD = $pass }
try {
    $out = $stmt | & $mysql @authArgs -h $DbHost -P $port --batch --raw --verbose --show-warnings 2>&1 | ForEach-Object { "$_" }
    $code = $LASTEXITCODE
} finally {
    Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue
    $pass = $null
}

$out
exit $code
