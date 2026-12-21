param(
    [string]$src = "P:\AI_Blockchain\_work\ModelSentinel_Final_Report.docx",
    [string]$out = "P:\AI_Blockchain\_work\ModelSentinel_Final_Report.pdf"
)
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$word.AutomationSecurity = 3
try {
    $doc = $word.Documents.Open($src, $false, $false)
    $doc.ExportAsFixedFormat($out, 17, $false, 0, 0, 0, 0, 0, $true, $true, 0, $true, $true, $false)
    $doc.Close(0)
    Write-Output "EXPORTED $out"
} finally {
    $word.Quit()
}
