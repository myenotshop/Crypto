"""python3 pack.py КУДА.zip — набор для Windows: программа, иконка и файл, который создаёт ярлык на рабочем столе."""
import io, pathlib, sys, zipfile
from PIL import Image, ImageDraw
here = pathlib.Path(__file__).resolve().parent


def icon(n=1024):
    i = Image.new("RGBA", (n, n)); d = ImageDraw.Draw(i); k = n/100
    e = lambda x, y, r, q, c: d.ellipse([(x-r)*k, (y-q)*k, (x+r)*k, (y+q)*k], fill=c)
    p = lambda pts, c: d.polygon([(x*k, y*k) for x, y in pts], fill=c)
    d.rounded_rectangle([0, 0, n-1, n-1], 22*k, fill="#111924")
    for s in (-1, 1):                                   # уши
        e(50+s*27, 25, 14, 15, "#8794a8"); e(50+s*27, 27, 7.5, 8.5, "#223044")
    e(50, 53, 38, 32, "#a9b5c6")                        # голова
    p([(50, 22), (44, 48), (56, 48)], "#5b687c")        # полоса на лбу
    for s in (-1, 1):
        p([(50+s*5, 46), (50+s*22, 38), (50+s*38, 56), (50+s*28, 68), (50+s*10, 62)], "#263246")
        e(50+s*18, 53, 7, 7, "#62e1bc"); e(50+s*18, 53, 3.4, 3.8, "#09131c")
    e(50, 70, 15, 13, "#eef3fb"); e(50, 63, 6, 4.5, "#09131c")
    return i.resize((256, 256), Image.LANCZOS)


esc = lambda t: "".join(f"\\u{ord(c):04x}" for c in t)
# Только ASCII: cmd и PowerShell 5 по-разному читают русские буквы.
steps = [
    "$ErrorActionPreference='Stop'",
    "$t={param($x)[regex]::Unescape($x)}",
    "Add-Type -AssemblyName System.Windows.Forms",
    "try{$src=$env:ENOT_SRC",
    "if(-not(Test-Path -LiteralPath ($src+'Enot.html'))){throw (&$t '" + esc("Сначала распакуй архив: правая кнопка, «Извлечь все».") + "')}",
    "$dir=Join-Path $env:LOCALAPPDATA 'Enot'",
    "[void][IO.Directory]::CreateDirectory($dir)",
    "foreach($f in 'Enot.html','Enot.ico'){Copy-Item -LiteralPath ($src+$f) -Destination $dir -Force}",
    "$desk=[Environment]::GetFolderPath('Desktop')",
    "$tmp=Join-Path $dir 'Enot.lnk'",
    "$l=(New-Object -ComObject WScript.Shell).CreateShortcut($tmp)",
    "$l.TargetPath=Join-Path $dir 'Enot.html'",
    "$l.IconLocation=(Join-Path $dir 'Enot.ico')+',0'",
    "$l.Save()",
    "Move-Item -LiteralPath $tmp -Destination (Join-Path $desk ((&$t '" + esc("Енот") + "')+'.lnk')) -Force",
    "Invoke-Item -LiteralPath (Join-Path $dir 'Enot.html')",
]
script = "; ".join(steps).replace("try{; ", "try{") + "}catch{[void][Windows.Forms.MessageBox]::Show($_.Exception.Message,'Enot')}"
cmd = '@echo off\r\nset "ENOT_SRC=%~dp0"\r\npowershell -NoProfile -Command "' + script + '"\r\n'

if __name__ == "__main__":
    assert cmd.isascii() and '"' not in script and "%" not in script and max(map(len, cmd.split("\r\n"))) < 8000
    ico = io.BytesIO(); icon().save(ico, "ICO", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    with zipfile.ZipFile(sys.argv[1], "w", zipfile.ZIP_DEFLATED) as z:
        z.write(here.parent/"Enot.html", "Enot.html"); z.writestr("Enot.ico", ico.getvalue())
        z.writestr("Создать ярлык.cmd", cmd)
