#!/usr/bin/env bash
# WRITE-capable wrapper around the mysql client for ONE database target (bash port of
# execute-write.ps1, for Linux/macOS; on Windows use the .ps1). INSERT/UPDATE/DELETE/DDL.
# Same target configuration, port discovery, instance check and in-memory credentials as
# query-readonly.sh; it drops only the statement filter, the READ ONLY session and the row cap.
# Put it under "ask" in the agent's permission settings so the user approves every call.
# --verbose echoes each statement with its rows-affected result.
# A target that is read-only by policy gets NO copy of this file.
# Usage:  bash <dir>/execute-write.sh "<sql>"
# Exit codes: 2 config, 3 empty SQL, 4 nothing listening, 5 credential fetch, 6 wrong instance.
set -uo pipefail

# ---- Target configuration (committed; the agent never edits it) --------------------------------
TARGET_NAME='<target-name>'          # letters/digits/_ only; port override env is <TARGET>_DB_PORT
DB_HOST='127.0.0.1'
DEFAULT_PORT='<LOCAL_PORT>'          # used when the env override is unset and no matching proxy runs
EXPECTED_INSTANCE='<db-instance>'    # tunnel target the listener must name; '' = local server, no check
CREDENTIAL_SOURCE='secret-manager'   # 'secret-manager' (Application Default Credentials) or 'cnf'
CREDENTIAL_FILE='mysql-credentials.cnf'  # 'cnf' only; relative to this script; git-ignored, agent-denied
SECRETS_PROJECT='<project-id>'       # 'secret-manager' only
USER_SECRET='<user-secret-name>'
PASSWORD_SECRET='<password-secret-name>'
# -------------------------------------------------------------------------------------------------

me=$(basename "$0")
here=$(cd "$(dirname "$0")" && pwd)
sql=${1:-}

needed=("$TARGET_NAME" "$DB_HOST" "$EXPECTED_INSTANCE")
[ "$CREDENTIAL_SOURCE" = secret-manager ] && needed+=("$SECRETS_PROJECT" "$USER_SECRET" "$PASSWORD_SECRET")
for v in "${needed[@]}"; do
  case "$v" in '<'*'>') echo "ERROR: $me has unfilled placeholders in its target configuration block."; exit 2 ;; esac
done

# 1. No statement filter: anything may run, which is why this script sits under "ask".
stmt="${sql#"${sql%%[![:space:]]*}"}"
[ -n "$stmt" ] || { echo 'ERROR: empty SQL.'; exit 3; }

command -v mysql >/dev/null 2>&1 || { echo 'ERROR: the mysql client is not on PATH.'; exit 2; }

# The command line of the process listening on $1 (never printed: it may hold a key file path).
listener_cmdline() {
  local pid=''
  if command -v lsof >/dev/null 2>&1; then
    pid=$(lsof -nP -iTCP:"$1" -sTCP:LISTEN -t 2>/dev/null | head -1)
  elif command -v ss >/dev/null 2>&1; then
    pid=$(ss -ltnp 2>/dev/null | awk -v p=":$1\$" '$4 ~ p' | sed -n 's/.*pid=\([0-9]*\).*/\1/p' | head -1)
  fi
  [ -n "$pid" ] && ps -o command= -p "$pid" 2>/dev/null
}

# 2. Port: <TARGET>_DB_PORT, else the --port of a running tunnel to the expected instance, else the default.
# The instance must match exactly (a "-replica" or other suffix is a different instance).
inst_re=":${EXPECTED_INSTANCE}"'([[:space:]]|$|=|\?)'
port_var="$(printf '%s' "$TARGET_NAME" | tr '[:lower:]' '[:upper:]')_DB_PORT"
port="${!port_var:-}"
if [ -z "$port" ] && [ -n "$EXPECTED_INSTANCE" ]; then
  port=$(ps -axo command= 2>/dev/null | grep -E -- "$inst_re" | grep -oE -- '--port[= ][0-9]+' | head -1 | grep -oE '[0-9]+$')
fi
[ -n "$port" ] || port=$DEFAULT_PORT
case "$port" in '' | *[!0-9]*) echo "ERROR: no port for '$TARGET_NAME'. Set $port_var or fill DEFAULT_PORT."; exit 2 ;; esac

# 3. Tunnel checks, before any credential is fetched. Starting a tunnel is the user's job.
if [ -n "$EXPECTED_INSTANCE" ]; then
  t=(); command -v timeout >/dev/null 2>&1 && t=(timeout 3)
  if ! ${t[@]+"${t[@]}"} bash -c 'exec 3<>"/dev/tcp/$0/$1"' "$DB_HOST" "$port" 2>/dev/null; then
    echo "ERROR: nothing is listening on $DB_HOST:$port. Ask the user to start the '$TARGET_NAME' tunnel."; exit 4
  fi
  listener=$(listener_cmdline "$port")
  if [ -z "$listener" ] || ! printf '%s' "$listener" | grep -qE -- "$inst_re"; then
    target='an unidentified process'
    other=$(printf '%s' "$listener" | grep -oE '[[:alnum:]_-]+:[[:alnum:]_-]+:[[:alnum:]_-]+' | head -1)
    [ -n "$other" ] && target="a tunnel to ${other##*:}"
    echo "ERROR: $DB_HOST:$port leads to $target, not $EXPECTED_INSTANCE. Nothing was sent. Start the right tunnel or set $port_var."
    exit 6
  fi
fi

# 4. Credentials, in memory only.
pass=''
if [ "$CREDENTIAL_SOURCE" = cnf ]; then
  cnf="$here/$CREDENTIAL_FILE"
  [ -f "$cnf" ] || { echo "ERROR: credentials file for '$TARGET_NAME' not found. Create it from the .example.cnf."; exit 2; }
  auth=("--defaults-extra-file=$cnf")   # must be the first mysql option
else
  token=$(gcloud auth application-default print-access-token 2>/dev/null | head -1)
  fetch() { # the token goes to curl on stdin, not argv
    printf 'Authorization: Bearer %s\n' "$token" \
      | curl -sf -H @- "https://secretmanager.googleapis.com/v1/projects/$SECRETS_PROJECT/secrets/$1/versions/latest:access" \
      | tr -d '\n ' | sed -n 's/.*"data":"\([^"]*\)".*/\1/p' | base64 --decode
  }
  if [ -z "$token" ] || ! user=$(fetch "$USER_SECRET") || ! pass=$(fetch "$PASSWORD_SECRET") || [ -z "$user" ] || [ -z "$pass" ]; then
    echo "ERROR: could not fetch the '$TARGET_NAME' credentials from Secret Manager project '$SECRETS_PROJECT'. Run 'gcloud auth application-default login' and check secretAccessor on that project."
    exit 5
  fi
  auth=(-u "$user")
fi
run_mysql() { if [ -n "$pass" ]; then MYSQL_PWD="$pass" mysql "$@"; else mysql "$@"; fi; }

# 5. Run. Report the rows-affected numbers --verbose prints.
printf '%s\n' "$stmt" | run_mysql "${auth[@]}" -h "$DB_HOST" -P "$port" --batch --raw --verbose --show-warnings 2>&1
code=$?
pass=''
exit "$code"
