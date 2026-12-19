param([string]$OutputPath)
Add-Type -AssemblyName System.Drawing
$bitmap = [Drawing.Bitmap]::new(128,128)
$canvas = [Drawing.Graphics]::FromImage($bitmap)
$canvas.SmoothingMode = 'AntiAlias'
$cyan = [Drawing.Color]::FromArgb(85,232,255)
$pen = [Drawing.Pen]::new($cyan,5)
$back = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(4,19,36))
$glow = [Drawing.SolidBrush]::new($cyan)
$outline = [Drawing.Point[]]@([Drawing.Point]::new(64,4),[Drawing.Point]::new(116,34),[Drawing.Point]::new(116,94),[Drawing.Point]::new(64,124),[Drawing.Point]::new(12,94),[Drawing.Point]::new(12,34))
$canvas.FillPolygon($back,$outline)
$canvas.DrawPolygon($pen,$outline)
$pen.Width=8
foreach ($angle in @(42,162,282)) { $canvas.DrawArc($pen,30,30,68,68,$angle,102) }
$canvas.FillPolygon($glow,[Drawing.Point[]]@([Drawing.Point]::new(44,52),[Drawing.Point]::new(84,52),[Drawing.Point]::new(64,86)))
$icon=[Drawing.Icon]::FromHandle($bitmap.GetHicon())
$target=[IO.File]::Create($OutputPath)
try { $icon.Save($target) }
finally { $target.Dispose(); $icon.Dispose(); $canvas.Dispose(); $bitmap.Dispose(); $back.Dispose(); $glow.Dispose(); $pen.Dispose() }
