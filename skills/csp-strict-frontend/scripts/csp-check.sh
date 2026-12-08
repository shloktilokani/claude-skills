#!/usr/bin/env bash
# Repo-wide linter for screens written to a strict Content-Security-Policy.
# Run from anywhere in the repo:  bash <path>/csp-check.sh
# Exits 0 when clean, 1 when any check reports a finding.
#
# Configure with environment variables (defaults suit a server-rendered web app):
#   CSP_VIEW_DIR     templates/markup folder              (default: src/main/webapp/WEB-INF/view)
#   CSP_VIEW_GLOB    markup file pattern                  (default: *.jsp; use *.html, *.erb, *.php, ...)
#   CSP_JS_DIR       first-party script folder            (default: src/main/webapp/assets/js)
#   CSP_VENDOR_RE    extended regex of third-party bundles to skip, matched against "path/name.js"
#                    (default: minified files and common library names)
#   CSP_NONCE_ATTR   text that must appear in an inline <script> tag  (default: nonce=)
#   CSP_SHARED_JS    shared helper (basename without .js) that must load before page scripts that
#                    bind the selectors in CSP_SHARED_BINDS; empty disables check 7
#   CSP_SHARED_BINDS regex of selectors that the shared helper rebinds  (default: \.card-header)
#
# A clean run is not a substitute for opening the page with DevTools: a real CSP violation always
# prints "Refused to ..." in the console naming the directive that blocked it.
set -uo pipefail
ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$ROOT" || exit 1

VIEWS="${CSP_VIEW_DIR:-src/main/webapp/WEB-INF/view}"
GLOB="${CSP_VIEW_GLOB:-*.jsp}"
JS="${CSP_JS_DIR:-src/main/webapp/assets/js}"
NONCE="${CSP_NONCE_ATTR:-nonce=}"
SHARED="${CSP_SHARED_JS:-}"
BINDS="${CSP_SHARED_BINDS:-\.card-header}"
VENDOR_NAMES="${CSP_VENDOR_RE:-(datatables|jquery[.-]|moment|pdfmake|highcharts|jszip|bootstrap|popper|chart)}"
VENDOR="/${VENDOR_NAMES}[^/]*\.js:|[.-]min\.js:"
VENDOR_PATH="/${VENDOR_NAMES}[^/]*\.js\$|[.-]min\.js\$"
NOCOMMENT='^[^:]*:[0-9]+:[[:space:]]*(//|\*|/\*)'   # drop whole-line comments

# A wrong default would make every check pass on an empty search, so refuse to run.
for d in "$VIEWS" "$JS"; do
  [ -d "$d" ] || { echo "csp-check: folder '$d' does not exist. Set CSP_VIEW_DIR / CSP_JS_DIR for this project." >&2; exit 2; }
done

fails=0
report() { # name, findings
  if [ -n "$2" ]; then printf '\n[FAIL] %s\n%s\n' "$1" "$2"; fails=$((fails + 1)); else printf '[ ok ] %s\n' "$1"; fi
}

# 1. Inline event-handler attributes in markup. A nonce never authorises an attribute.
h1=$(grep -rniE '(^|[[:space:]])on(click|change|submit|load|keyup|keydown|keypress|focus|blur|input|mouseover|mouseout|error)[[:space:]]*=[[:space:]]*["'"'"']' \
      --include="$GLOB" "$VIEWS" 2>/dev/null | grep -vE "$NOCOMMENT")
report "no inline event-handler attributes in markup" "$h1"

# 2. The same, built inside JS strings: blocked once inserted into the DOM.
h2=$(grep -rniE "on(click|change|submit|keyup|keydown|focus|blur|error)\s*=\s*\\?[\"'][^\"']" \
      --include='*.js' "$JS" 2>/dev/null | grep -vE "$VENDOR" | grep -vE "$NOCOMMENT")
report "no inline event handlers built in JS strings" "$h2"

# 3. Inline <script> blocks must carry the nonce. Opening tags span lines, so flatten each file.
h3=""
while IFS= read -r f; do
  bad=$(tr '\n\r\t' '   ' < "$f" | grep -oE '<script[^>]*>' | grep -v 'src=' | grep -v -- "$NONCE")
  [ -n "$bad" ] && h3="${h3}  ${f}: ${bad}
"
done < <(find "$VIEWS" -name "$GLOB" 2>/dev/null)
report "every inline <script> carries the nonce" "$h3"

# 4. style="..." attributes in markup (style-src-attr 'none'). Commented-out markup is ignored.
h4=$(grep -rnE '(^|[[:space:]])style[[:space:]]*=[[:space:]]*["'"'"']' --include="$GLOB" "$VIEWS" 2>/dev/null | grep -vE '<!--.*style[[:space:]]*=')
report "no style= attributes in markup" "$h4"

# 5. Runtime writes to the style attribute. Use .css() or element.style.* (CSSOM is not policed).
h5=$(grep -rnE "\.attr\(\s*['\"]style['\"]\s*,|setAttribute\(\s*['\"]style['\"]\s*," \
      --include='*.js' "$JS" 2>/dev/null | grep -vE "$VENDOR" | grep -vE "$NOCOMMENT")
report "no .attr('style') / setAttribute('style') writes" "$h5"

# 6. Duplicate delegated handlers in one file: each registration fires, so a toggle bound twice
#    cancels itself out and looks dead with no console error.
h6=""
while IFS= read -r f; do
  dup=$(grep -oE "\\$\(document\)\.on\(\s*['\"][a-z]+['\"]\s*,\s*['\"][^'\"]+['\"]" "$f" 2>/dev/null \
        | tr -d " " | sort | uniq -c | awk '$1 > 1')
  [ -n "$dup" ] && h6="${h6}  ${f}:
${dup}
"
done < <(find "$JS" -name '*.js' 2>/dev/null | grep -vE "$VENDOR_PATH")
report "no duplicate delegated handler registrations" "$h6"

# 7. A shared helper that rebinds a selector (e.g. calls .off("click") on it) must load before the
#    page scripts that bind the same selector, or it wipes their handlers.
h7=""
if [ -n "$SHARED" ]; then
  SCREEN_JS=$(grep -rlE "\\$\(\s*['\"]($BINDS)['\"]\s*\)\.(on|click)" --include='*.js' "$JS" 2>/dev/null \
               | sed -E 's#.*/([^/]+)\.js$#\1#' | grep -vx "$SHARED" | sort -u | tr '\n' ' ')
  h7=$(grep -rn 'src="[^"]*\.js"' --include="$GLOB" "$VIEWS" 2>/dev/null \
    | sed -E 's#^([^:]+):([0-9]+):.*/([^"/]+)\.js".*#\1 \2 \3#' \
    | awk -v shared="$SHARED" -v screens="$SCREEN_JS" '
        BEGIN { n = split(screens, S, " "); for (i = 1; i <= n; i++) T[S[i]] = 1 }
        { if ($3 == shared) h[$1] = $2
          else if (($3 in T) && !(($1 "|" $3) in seen)) { seen[$1 "|" $3] = 1; m++; F[m] = $1; L[m] = $2; N[m] = $3 } }
        END { for (i = 1; i <= m; i++) if ((F[i] in h) && L[i] + 0 < h[F[i]] + 0)
                print "  " F[i] ": " N[i] ".js@" L[i] " loads before " shared ".js@" h[F[i]] }')
  report "$SHARED.js loads before page scripts that bind $BINDS" "$h7"
fi

printf '\n'
if [ "$fails" -eq 0 ]; then
  echo "CSP check passed. Still open the page with DevTools: a real violation prints 'Refused to ...'."
  exit 0
fi
echo "CSP check FAILED: $fails check(s) reported findings."
exit 1
