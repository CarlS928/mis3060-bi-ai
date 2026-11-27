param([string]$MeasureFile, [int]$Port = 50559)
$bin = Split-Path (Get-Process PBIDesktop | Select-Object -First 1).Path  # next to the running Power BI Desktop
Add-Type -Path "$bin\Microsoft.PowerBI.Tabular.dll"
$srv = New-Object Microsoft.AnalysisServices.Tabular.Server
$srv.Connect("localhost:$Port")
$model = $srv.Databases[0].Model
$mt = $model.Tables['_Measures']

# 1. Measures from the DAX file: "MEASURE _Measures[Name] =" headers
$text = Get-Content $MeasureFile -Raw -Encoding UTF8
$parts = [regex]::Split($text, '(?m)^MEASURE _Measures\[(.+?)\] =\s*')
$folders = @{}
for ($i = 1; $i -lt $parts.Length; $i += 2) {
    $name = $parts[$i]; $expr = $parts[$i + 1].Trim()
    $m = $mt.Measures.Find($name)
    if ($m -eq $null) {
        $m = New-Object Microsoft.AnalysisServices.Tabular.Measure
        $m.Name = $name; $mt.Measures.Add($m); $action = 'added'
    } else { $action = 'updated' }
    $m.Expression = $expr
    if ($name -like 'Alt *') { $m.DisplayFolder = 'HW07 Alt text' }
    elseif ($name -like 'Title *') { $m.DisplayFolder = 'HW07 Titles' }
    elseif ($action -eq 'added') { $m.DisplayFolder = 'HW07 Growth' }
    "$action  $name"
}

# 2. Bridge table for the waterfall
if ($model.Tables.Find('Bridge') -eq $null) {
    $t = New-Object Microsoft.AnalysisServices.Tabular.Table; $t.Name = 'Bridge'
    $p = New-Object Microsoft.AnalysisServices.Tabular.Partition; $p.Name = 'Bridge'
    $src = New-Object Microsoft.AnalysisServices.Tabular.CalculatedPartitionSource
    $src.Expression = 'DATATABLE ( "Step", STRING, "Order", INTEGER, { { "Ending AUM LY", 1 }, { "Net Flows", 2 }, { "Market Change", 3 } } )'
    $p.Source = $src; $t.Partitions.Add($p); $model.Tables.Add($t)
    "added   table Bridge"
}

# 3. Hide the placeholder column so _Measures shows as a measure table
$v = $mt.Columns.Find('Value'); if ($v -ne $null) { $v.IsHidden = $true; "hidden  _Measures[Value]" }

# 4. Format strings
$cur = '\$#,0;-\$#,0;\$#,0'
$fmt = @{
    'Ending AUM' = $cur; 'Ending AUM LY' = $cur; 'Net Flows' = $cur; 'Market Change' = $cur; 'AUM Change' = $cur
    'Bridge Value' = $cur; 'Deposit' = $cur; 'Withdraws' = $cur; 'Total Fees' = $cur; 'Avg AUM per Client' = $cur
    'AUM YoY %' = '0.0%;-0.0%;0.0%'; 'Flow Share of Growth' = '0.0%'; 'Market Share of Growth' = '0.0%'
    'Top 10 Client Share' = '0.0%'; 'Organic Growth Rate' = '0.00%;-0.00%;0.00%'; 'AUM-Weighted Alpha' = '0.00%;-0.00%;0.00%'
    'Ending Clients' = '#,0'; 'Fee Yield (bps)' = '0.0'
}
foreach ($k in $fmt.Keys) { $m = $mt.Measures.Find($k); if ($m -ne $null) { $m.FormatString = $fmt[$k] } else { "MISSING $k" } }
"formatted $($fmt.Count) measures"

$model.RequestRefresh([Microsoft.AnalysisServices.Tabular.RefreshType]::Calculate)
$model.SaveChanges() | Out-Null

# 5. Sort Step by Order, hide Order (columns exist only after the table is calculated)
$b = $model.Tables['Bridge']
$step = $b.Columns.Find('Step'); $ord = $b.Columns.Find('Order')
if ($step -ne $null -and $ord -ne $null) {
    $step.SortByColumn = $ord; $ord.IsHidden = $true
    $model.SaveChanges() | Out-Null
    "sorted  Bridge[Step] by Bridge[Order]; hid Order"
} else { "Bridge columns: " + (($b.Columns | ForEach-Object Name) -join ', ') }
$srv.Disconnect()
