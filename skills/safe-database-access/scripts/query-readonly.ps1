param(
    [Parameter(Mandatory = $true)][string]$Sql,
    [int]$MaxRows = 200
)

# READ-ONLY wrapper around the mysql client for ONE database target.
# Accepts a single SELECT / SHOW / DESCRIBE / EXPLAIN, rejects everything else, runs the session
# READ ONLY and caps the rows returned. Output: tab-separated, header row first.
# It never starts a tunnel. Credentials stay in memory: the password reaches mysql only through
# MYSQL_PWD of this process (or the git-ignored .cnf file) and is never printed or put in argv.
# Copy this file once per target (query-local.ps1, query-dev.ps1, ...) and fill in the block below.
# Exit codes: 2 config, 3 rejected, 4 nothing listening, 5 credential fetch, 6 wrong instance.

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

# 1. Statement filter: cheap, and runs before anything touches the network.
$stmt = $Sql.Trim().TrimEnd(';').Trim()
$reject = $null
if ($stmt -notmatch '^(select|show|describe|desc|explain)\b') { $reject = 'only SELECT, SHOW, DESCRIBE, EXPLAIN are allowed' }
elseif ($stmt -match ';')                                      { $reject = 'multiple statements are not allowed' }
elseif ($stmt.Contains('\'))                                   { $reject = 'backslashes are not allowed (mysql client commands such as \! run shell commands)' }
elseif ($stmt -match '/\*|--|#')                               { $reject = 'SQL comments are not allowed' }
elseif ($stmt -match '\binto\s+(outfile|dumpfile)\b')          { $reject = 'INTO OUTFILE/DUMPFILE is not allowed' }
elseif ($stmt -match '\bload_file\s*\(')                       { $reject = 'LOAD_FILE is not allowed' }
elseif ($stmt -match '\bfor\s+(update|share)\b|\block\s+in\s+share\s+mode\b') { $reject = 'locking reads are not allowed' }
if ($reject) { Write-Output "REJECTED by ${me}: $reject. Writes go through the write wrapper, if this target has one."; exit 3 }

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

# 5. Run, read-only session, capped output.
$ErrorActionPreference = 'Continue'
if ($pass) { $env:MYSQL_PWD = $pass }
try {
    $out = $stmt | & $mysql @authArgs -h $DbHost -P $port --batch --raw --show-warnings "--init-command=SET SESSION TRANSACTION READ ONLY" 2>&1 | ForEach-Object { "$_" }
    $code = $LASTEXITCODE
} finally {
    Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue
    $pass = $null
}

$lines = @($out)
if ($code -eq 0 -and $lines.Count -gt ($MaxRows + 1)) {
    $lines[0..$MaxRows]
    "-- truncated: showing $MaxRows of $($lines.Count - 1) rows. Narrow the query or pass -MaxRows."
} else {
    $lines
}
exit $code
