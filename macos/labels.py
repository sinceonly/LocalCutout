"""Localize packaged resources without changing Windows files."""
import sys
from pathlib import Path
for p in (Path(sys.argv[1])/'app/static').iterdir():
    if p.suffix not in ('.js','.html'):continue
    s=p.read_text()
    for a,b in [('Windows x64','macOS · Apple Silicon'),("row('Windows'","row('macOS'"),('托盘','菜单栏'),('安装目录','本机用户目录'),('installation folder','Application Support folder'),('system tray','menu bar'),('tray','menu bar'),('Ctrl+V','⌘V'),('Ctrl + V','⌘ + V')]:
        s=s.replace(a,b)
    s=s.replace("row(t('CCX 文件关联'", "if(report.association!==null)row(t('CCX 文件关联'")
    p.write_text(s)
