# Runs `uv run python -m gatekeeper.final` unattended (ticket #6): after a daily-quota stop (exit 3) it waits an hour
# and starts again; when the run finishes or fails it shows a Windows notification. Start it hidden from the repo root:
#
#   Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','scripts\run_final.ps1'
#
# Progress: data\cache\final.log. The latest state, one line: data\cache\final-status.txt.

$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
$env:PYTHONUNBUFFERED = '1'
$QuotaExit = 3  # gatekeeper.final.QUOTA_EXIT
$WaitSeconds = 3600

function Report([string]$title, [string]$text) {
    "$(Get-Date -Format 'dd MMM HH:mm') $title. $text" | Set-Content -Encoding utf8 data\cache\final-status.txt
    [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null
    $xml = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(
        [Windows.UI.Notifications.ToastTemplateType]::ToastText02)
    $lines = $xml.GetElementsByTagName('text')
    $lines.Item(0).AppendChild($xml.CreateTextNode("Gatekeeper: $title")) > $null  # WinRT lists: Item(), not [0]
    $lines.Item(1).AppendChild($xml.CreateTextNode($text)) > $null
    # PowerShell's own app id, so Windows shows the toast without registering an app.
    $app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
    [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show(
        [Windows.UI.Notifications.ToastNotification]::new($xml))
}

while ($true) {
    "$(Get-Date -Format 'dd MMM HH:mm') running" | Set-Content -Encoding utf8 data\cache\final-status.txt
    cmd /c "uv run python -m gatekeeper.final >> data\cache\final.log 2>> data\cache\final.err.log"
    if ($LASTEXITCODE -eq 0) {
        Report 'final run finished' 'Results are in Supabase. Type resume in Claude Code.'
        break
    }
    if ($LASTEXITCODE -ne $QuotaExit) {
        Report 'final run stopped' "Exit code $LASTEXITCODE, see data\cache\final.err.log. Type resume in Claude Code."
        break
    }
    Report 'daily quota used' 'Nothing lost. Starting again in 1 hour by itself.'
    Start-Sleep -Seconds $WaitSeconds
}
