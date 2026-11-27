param(
    [int]$Port,                                                     # the open model's port (see README)
    [string]$Query = "$PSScriptRoot\..\dashboard\export_powerbi_values.dax",
    [string]$Out = "$PSScriptRoot\..\reports\powerbi_values.csv"
)
# Runs the Part D export query against an open Power BI Desktop model and writes measure,slice,value.
# WindowsApps cannot be listed, so find the client library next to the running Power BI Desktop
$bin = Split-Path (Get-Process PBIDesktop | Select-Object -First 1).Path
Add-Type -Path "$bin\Microsoft.PowerBI.AdomdClient.dll"
$c = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection "Data Source=localhost:$Port"
$c.Open()
$cmd = $c.CreateCommand(); $cmd.CommandText = Get-Content $Query -Raw -Encoding UTF8
$r = $cmd.ExecuteReader()
$rows = while ($r.Read()) { [pscustomobject]@{ measure = "$($r.GetValue(0))"; slice = "$($r.GetValue(1))"; value = "$($r.GetValue(2))" } }
$r.Close(); $c.Close()
New-Item -ItemType Directory -Force (Split-Path $Out) | Out-Null
$rows | Export-Csv $Out -NoTypeInformation -Encoding UTF8
"$(@($rows).Count) rows -> $Out"
