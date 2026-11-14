$ErrorActionPreference = 'Stop'
$workspace = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$repositories = @(@('ceos_mensageria', 'main'), @('LoginAPICeos', 'master'), @('MathAPI', 'master'), @('Ceos', 'main'), @('CeosApp', 'main'))
foreach ($entry in $repositories) {
    $repository = Join-Path $workspace $entry[0]
    $trustedPath = $repository.Replace('\', '/')
    $base = "origin/$($entry[1])"
    Write-Output "## $($entry[0]) - base $base"
    & git -c "safe.directory=$trustedPath" -C $repository status --short
    $branches = & git -c "safe.directory=$trustedPath" -C $repository for-each-ref '--format=%(refname:short)' refs/heads refs/remotes/origin
    foreach ($branch in $branches) {
        if ($branch -eq 'origin') { continue }
        $counts = & git -c "safe.directory=$trustedPath" -C $repository rev-list --left-right --count "${base}...${branch}"
        Write-Output "### $branch (behind / exclusive: $counts)"
        & git -c "safe.directory=$trustedPath" -C $repository log --oneline "${base}..${branch}"
        & git -c "safe.directory=$trustedPath" -C $repository diff --stat "${base}...${branch}"
    }
}
