param(
    [Parameter(Mandatory=$true)][string]$Deck,
    [Parameter(Mandatory=$true)][string]$OutputFolder,
    [switch]$Strict
)
$ErrorActionPreference='Stop'
$path=(Resolve-Path -LiteralPath $Deck).ProviderPath
if ([IO.Path]::GetExtension($path) -notin @('.pptx','.potx')) {throw 'Choose a macro-free .pptx or .potx file.'}
if (Test-Path -LiteralPath $OutputFolder) {throw 'Choose a new output folder.'}
$app=New-Object -ComObject PowerPoint.Application
$presentation=$null
$script:overflowCount=0
function Test-TextBounds {
    param($Object, [string]$Label)
    if ($Object.HasTextFrame -ne -1 -or $Object.TextFrame.HasText -ne -1) {return}
    $range=$Object.TextFrame.TextRange
    if ($range.BoundHeight -gt $Object.Height+2 -or $range.BoundWidth -gt $Object.Width+2) {
        $script:overflowCount++
        Write-Warning ("{0} text {1:n1}x{2:n1} pt / frame {3:n1}x{4:n1} pt" -f $Label,$range.BoundWidth,$range.BoundHeight,$Object.Width,$Object.Height)
    }
}
try {
    $out=(New-Item -Path $OutputFolder -ItemType Directory).FullName
    $presentation=$app.Presentations.Open($path,-1,0,0)
    $layouts=$presentation.SlideMaster.CustomLayouts
    Write-Output ("{0} slides, {1} layouts" -f $presentation.Slides.Count,$layouts.Count)
    foreach ($layout in $layouts) { Write-Output $layout.Name }
    foreach ($slide in $presentation.Slides) {
        $index=$slide.SlideIndex
        $slide.Export((Join-Path $out ('slide-{0:D2}.png' -f $index)),'PNG',1280,720)
        foreach ($shape in $slide.Shapes) {
            Test-TextBounds $shape "Slide $index $($shape.Name)"
            if ($shape.HasTable -eq -1) {
                $table=$shape.Table
                for ($row=1; $row -le $table.Rows.Count; $row++) {
                    for ($col=1; $col -le $table.Columns.Count; $col++) {
                        Test-TextBounds $table.Cell($row,$col).Shape "Slide $index cell ($row,$col)"
                    }
                }
            }
        }
    }
    if ($Strict -and $script:overflowCount) {throw "$script:overflowCount possible text overflow(s). Inspect the exported slides."}
} finally {
    if ($null -ne $presentation) {$presentation.Close()}
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
