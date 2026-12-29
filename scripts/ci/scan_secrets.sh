#!/usr/bin/env bash
# S00-T03. Do not expose scanner output or reports containing detected values.
set -euo pipefail
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
curl --fail --silent --show-error --location --retry 2 \
  https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz \
  -o "$tmp/gitleaks.tar.gz"
echo "551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb  $tmp/gitleaks.tar.gz" | sha256sum --check
tar -xzf "$tmp/gitleaks.tar.gz" -C "$tmp" gitleaks
gitleaks="$tmp/gitleaks"
"$gitleaks" version
# Verify the scanner actually rejects a synthetic token, created only in runner temp space.
mkdir "$tmp/probe"
printf 'token = "ghp_%s"\n' "$(openssl rand -hex 18)" > "$tmp/probe/example.txt"
set +e
"$gitleaks" dir "$tmp/probe" --redact=100 --no-banner --exit-code 23 > "$tmp/probe.log" 2>&1
probe_status=$?
set -e
if [ "$probe_status" -ne 23 ]; then
  echo "ERROR: secret scanner self-test did not return detection exit code 23."
  exit 1
fi
echo "Secret scanner self-test: detected synthetic credential."
rm -rf "$tmp/probe" "$tmp/probe.log"
# Scan Git history and current tracked snapshot; do not upload reports.
mkdir "$tmp/snapshot"
git archive HEAD | tar -xf - -C "$tmp/snapshot"
failed=0
for scope in history snapshot; do
  set +e
  if [ "$scope" = history ]; then
    "$gitleaks" git . --log-opts="--all" --redact=100 --no-banner --report-format json --report-path "$tmp/$scope.json" --exit-code 23 > "$tmp/$scope.log" 2>&1
  else
    "$gitleaks" dir "$tmp/snapshot" --redact=100 --no-banner --report-format json --report-path "$tmp/$scope.json" --exit-code 23 > "$tmp/$scope.log" 2>&1
  fi
  status=$?
  set -e
  if [ "$status" -eq 0 ]; then
    echo "$scope: no findings."
  elif [ "$status" -eq 23 ]; then
    echo "ERROR: $scope: scanner detected potential secret(s). Do not publish secret values; investigate and rotate through a secure channel."
    failed=1
  else
    echo "ERROR: $scope: scanner execution failed (exit $status)."
    failed=1
  fi
done
exit "$failed"
