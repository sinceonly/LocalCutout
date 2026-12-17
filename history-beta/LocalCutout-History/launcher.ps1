$script:pref=Join-Path $PSScriptRoot 'data\language.txt'
$script:zh=$false
try { $script:zh=([IO.File]::ReadAllText($script:pref).Trim() -eq 'zh') } catch {}
function LocalText($en,$cn) { if ($script:zh) {return $cn}; return $en }
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()
$mutex = New-Object System.Threading.Mutex($false, 'Local\LocalCutoutGPUBetaLauncher')
try { $acquired = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $acquired = $true }
if (-not $acquired) {
    try {
        $existing = [System.Threading.EventWaitHandle]::OpenExisting('Local\LocalCutoutGPUBetaShow')
        $existing.Set() | Out-Null
        $existing.Dispose()
    } catch {
        [System.Windows.Forms.MessageBox]::Show((LocalText 'LocalCutout is starting. Check the system tray.' 'LocalCutout正在启动，请稍候并查看右下角托盘图标。'),(LocalText 'LocalCutout' 'LocalCutout')) | Out-Null
    }
    $mutex.Dispose()
    exit
}
$showEvent = New-Object System.Threading.EventWaitHandle($false, [System.Threading.EventResetMode]::AutoReset, 'Local\LocalCutoutGPUBetaShow')
$root = $PSScriptRoot
$data = Join-Path $root 'data'
try { New-Item -ItemType Directory -Force -Path $data | Out-Null }
catch {
    [System.Windows.Forms.MessageBox]::Show((LocalText 'Choose a writable installation folder and reinstall.' '安装目录无法写入，请重新安装到当前用户可写入的位置，例如 D:\Apps\LocalCutout。'),(LocalText 'LocalCutout' 'LocalCutout')) | Out-Null
    $showEvent.Dispose(); $mutex.ReleaseMutex(); $mutex.Dispose(); exit
}
$env:CUTOUT_DATA_DIR = $data
$statusPath = Join-Path $data 'status.json'
$stopPath = Join-Path $data 'stop'
$python = Join-Path $root 'runtime\python.exe'
$url = 'http://127.0.0.1:8769'
$script:process = $null
$script:opened = $false
$script:lastPhase = ''
$script:startedAt = Get-Date
$script:quitting = $false
$script:balloonShown = $false
$form = New-Object System.Windows.Forms.Form
$form.Text = (LocalText 'LocalCutout · CPU' 'LocalCutout · CPU')
$form.Opacity = 0
$form.ClientSize = New-Object System.Drawing.Size(720,444)
$form.StartPosition = 'CenterScreen'
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false
$form.BackColor = [System.Drawing.ColorTranslator]::FromHtml('#F6FAFF')
$form.Font = New-Object System.Drawing.Font('Microsoft YaHei UI',10)
$icon = New-Object System.Drawing.Icon((Join-Path $root 'cutout.ico'))
$form.Icon = $icon
function Label($text,$x,$y,$width,$height,$size,$colour) {
    $label = New-Object System.Windows.Forms.Label
    $label.Text = $text
    $label.Location = New-Object System.Drawing.Point($x,$y)
    $label.Size = New-Object System.Drawing.Size($width,$height)
    $label.Font = New-Object System.Drawing.Font('Microsoft YaHei UI',$size)
    $label.ForeColor = [System.Drawing.ColorTranslator]::FromHtml($colour)
    $form.Controls.Add($label)
    return $label
}
$title = Label (LocalText 'LocalCutout  /  by plxsd' 'LocalCutout  /  by plxsd') 36 28 640 42 21 '#14243B'
$subtitle = Label (LocalText 'Local processing · 1.8.3 · CPU' '后台常驻 · 本机处理 · 1.8.3 · CPU') 38 79 640 28 10 '#617087'
$heading = Label (LocalText 'Getting started' '准备开始') 38 132 640 34 15 '#14243B'
$detail = Label (LocalText 'Checking the runtime and model cache.' '检查内置环境。首次需要准备约 973 MB 模型，可复用旧版缓存。') 38 175 640 66 10 '#516884'
$bar = New-Object System.Windows.Forms.ProgressBar
$bar.Location = New-Object System.Drawing.Point(40,248)
$bar.Size = New-Object System.Drawing.Size(640,18)
$bar.Style = 'Marquee'
$form.Controls.Add($bar)
$elapsed = Label (LocalText 'Elapsed: 0 s' '已用时 0 秒') 38 278 640 25 9 '#617087'
function Button($text,$x,$width) {
    $button = New-Object System.Windows.Forms.Button
    $button.Text = $text
    $button.Location = New-Object System.Drawing.Point($x,321)
    $button.Size = New-Object System.Drawing.Size($width,42)
    $button.FlatStyle = 'Flat'
    $button.FlatAppearance.BorderSize = 0
    $button.BackColor = [System.Drawing.ColorTranslator]::FromHtml('#E6F1FA')
    $button.ForeColor = [System.Drawing.ColorTranslator]::FromHtml('#14243B')
    $form.Controls.Add($button)
    return $button
}
$open = Button (LocalText 'Open workspace' '打开抠图网页') 40 190
$open.Enabled = $false
$open.BackColor = [System.Drawing.ColorTranslator]::FromHtml('#2675B9')
$open.ForeColor = [System.Drawing.Color]::White
$retry = Button (LocalText 'Retry' '重试准备') 242 125
$retry.Enabled = $false
$logs = Button (LocalText 'View logs' '查看日志') 379 125
$hide = Button (LocalText 'Minimize' '收起到托盘') 516 164
$footer = Label (LocalText 'Closing this window keeps LocalCutout running. Right-click the tray icon to quit.' '点右上角 × 也会收起。需要停止时，请右键右下角LocalCutout图标 → 退出。') 38 384 640 40 9 '#617087'
$tray = New-Object System.Windows.Forms.NotifyIcon
$trayIcon = New-Object System.Drawing.Icon((Join-Path $root 'tray.ico'))
$tray.Icon = $trayIcon
$tray.Text = (LocalText 'LocalCutout · Starting' 'LocalCutout · 正在准备')
$menu = New-Object System.Windows.Forms.ContextMenuStrip
$menuOpen = $menu.Items.Add((LocalText 'Open workspace' '打开抠图网页'))
$menuOpen.Enabled = $false
$menuPanel = $menu.Items.Add((LocalText 'Show panel' '显示启动面板'))
$pairMenu = $menu.Items.Add((LocalText 'Copy Photoshop pairing code' '复制 Photoshop 配对码'))
$pairMenu.Add_Click({
    try {
        $secret = [Guid]::NewGuid().ToString('N')
        [IO.File]::WriteAllText((Join-Path $data 'ps-pair.txt'), $secret)
        [System.Windows.Forms.Clipboard]::SetText($secret)
        $tray.ShowBalloonTip(3000,(LocalText 'LocalCutout' 'LocalCutout'),(LocalText 'Code copied. Paste it in Photoshop within 5 minutes.' '配对码已复制，请在 5 分钟内粘贴到 PS 面板。'),[System.Windows.Forms.ToolTipIcon]::Info)
    } catch { [System.Windows.Forms.MessageBox]::Show((LocalText 'Copy failed. Try again.' '复制失败，请重试。')) | Out-Null }
})
$menuLogs = $menu.Items.Add((LocalText 'Open logs folder' '查看日志文件夹'))
$menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator)) | Out-Null
$script:localized=@{
    'Cannot save startup status. Check permissions.'='无法写入启动状态，请检查文件权限'
    'Verifying model'='校验模型文件'
    'Model verification failed. See the log for its path. The original is unchanged.'='已有模型校验失败，请查看日志中的路径。原文件未修改。'
    'Using the cached model'='已复用本机模型，无需重新下载'
    'Existing download verified'='已完成的下载通过校验，无需重新下载'
    'Connecting to the model server'='连接模型下载服务器'
    'Invalid resume position. Model not written.'='服务器返回了不匹配的断点位置，未写入模型'
    'Unexpected response from the model server'='模型服务器响应异常'
    'Incomplete download. Restart to resume.'='下载不完整，已保留断点；重新启动可重试'
    'Download verification failed. Try again.'='下载文件校验失败，请重试'
    'Model downloaded and verified'='模型下载并校验完成'
    'Copying and verifying your existing model'='复制并校验已有模型到所选安装盘'
    'Starting the local service. The engine loads on first use.'='正在启动网页服务；推理库会在首次抠图时按需加载'
    'Startup failed. Check service-error.log'='网页服务启动失败，请查看 service-error.log'
    'Startup timed out. Check the logs.'='网页启动超时，请查看日志'
    'You can select files and view history while the default model is being checked.'='网页已就绪，可查看历史与选择图片；正在后台确认默认模型'
    'Local service stopped. Check the logs.'='本地服务已退出，请查看日志'
    'Ready. The first cutout loads the model. Later images reuse it.'='已就绪。模型计算将在首次抠图时加载，后续图片复用会话。'
    'Stopped. Download progress and history saved.'='已停止；模型下载断点和已保存历史会保留'
}
$langMenu=$menu.Items.Add((LocalText 'Language: English / 中文' '语言：中文 / English'))
$langMenu.Add_Click({
    $script:zh = -not $script:zh
    try { [IO.File]::WriteAllText($script:pref,(LocalText 'en' 'zh')) } catch {}
    $langMenu.Text=(LocalText 'Language: English / 中文' '语言：中文 / English')
    $form.Text=(LocalText 'LocalCutout · CPU' 'LocalCutout · CPU')
    $subtitle.Text=(LocalText 'Local processing · 1.8.3 · CPU' '后台常驻 · 本机处理 · 1.8.3 · CPU')
    $open.Text=(LocalText 'Open workspace' '打开抠图网页')
    $retry.Text=(LocalText 'Retry' '重试准备')
    $logs.Text=(LocalText 'View logs' '查看日志')
    $hide.Text=(LocalText 'Minimize' '收起到托盘')
    $footer.Text=(LocalText 'Closing this window keeps LocalCutout running. Right-click the tray icon to quit.' '点右上角 × 也会收起。需要停止时，请右键右下角LocalCutout图标 → 退出。')
    $menuOpen.Text=(LocalText 'Open workspace' '打开抠图网页')
    $menuPanel.Text=(LocalText 'Show panel' '显示启动面板')
    $pairMenu.Text=(LocalText 'Copy Photoshop pairing code' '复制 Photoshop 配对码')
    $menuLogs.Text=(LocalText 'Open logs folder' '查看日志文件夹')
    $menuQuit.Text=(LocalText 'Quit LocalCutout' '退出LocalCutout')
})
$menuQuit = $menu.Items.Add((LocalText 'Quit LocalCutout' '退出LocalCutout'))
$tray.ContextMenuStrip = $menu
$tray.Visible = $true
function ShowPanel {
    $form.Opacity = 1
    $form.Show()
    $form.WindowState = 'Normal'
    $form.Activate()
}
function HidePanel {
    $form.Hide()
    if (-not $script:balloonShown) {
        $tray.BalloonTipTitle = (LocalText 'LocalCutout is still running' 'LocalCutout仍在后台运行')
        $tray.BalloonTipText = (LocalText 'Double-click to open the workspace. Right-click for options.' '抠图不会中断。双击此图标打开网页；右键可显示面板或退出。')
        $tray.ShowBalloonTip(4000)
        $script:balloonShown = $true
    }
}
function StartWorker {
    if ($script:process -and -not $script:process.HasExited) { return }
    if (-not (Test-Path $python)) {
        $heading.Text = (LocalText 'Missing files' '文件不完整')
        $detail.Text = (LocalText 'Runtime not found. Run the full installer again.' '未找到内置运行环境，请重新运行安装包。')
        ShowPanel
        return
    }
    Remove-Item $statusPath -ErrorAction SilentlyContinue
    Remove-Item $stopPath -ErrorAction SilentlyContinue
    $script:opened = $false
    $script:lastPhase = ''
    $script:startedAt = Get-Date
    $retry.Enabled = $false
    $open.Enabled = $false
    $menuOpen.Enabled = $false
    $heading.Text = (LocalText 'Getting ready' '正在准备')
    $detail.Text = (LocalText 'Checking runtime. The first launch may take longer.' '检查内置环境。首次初始化可能较久，后续会复用缓存。')
    $bar.Style = 'Marquee'
    try {
        $arguments = @('-X','utf8','-u', ('"' + (Join-Path $root 'portable_bootstrap.py') + '"'))
        $script:process = Start-Process -FilePath $python -ArgumentList $arguments -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $data 'bootstrap-out.log') -RedirectStandardError (Join-Path $data 'bootstrap-error.log')
    } catch {
        $heading.Text = (LocalText 'Unable to start' '无法启动')
        $detail.Text = $_.Exception.Message
        $retry.Enabled = $true
        ShowPanel
    }
}
function RequestQuit {
    if ($script:quitting) { return }
    $message = (LocalText 'Quit LocalCutout? Saved originals and results will stay in history.' '退出将停止后台服务；已完成的原图与结果保留在历史中。确定退出LocalCutout吗？')
    if ($open.Enabled) {
        try {
            $health = Invoke-RestMethod -Uri ($url + '/api/health') -TimeoutSec 2
            if ($health.version -ne '1.8.3') { throw (LocalText 'Service status unavailable' '无法确认服务状态') }
            if (($health.active_batches -gt 0) -or ($health.active_downloads -gt 0)) {
                $message = (LocalText 'Processing or downloads are active. Quit and interrupt them?' '当前仍有抠图任务或结果下载，退出会中断。确定退出吗？')
            } elseif ($script:lastPhase -ne 'ready') {
                $message = (LocalText 'Model download in progress. Quit and resume later?' '默认模型仍在后台准备，退出会停止准备，下载断点与已保存历史会保留。确定退出吗？')
            }
        } catch { $message = (LocalText 'Could not check active jobs. Quit anyway? Saved history will be kept.' '暂时无法确认任务状态。退出可能中断处理；已保存的历史结果会保留。确定退出吗？') }
    } elseif ($script:lastPhase -in @('retrying','downloading','verifying','migrating','checking','starting')) {
        $message = (LocalText 'Setup in progress. Quit and resume later?' '当前仍在准备运行环境或模型。退出会停止准备；模型下载断点会保留。确定退出吗？')
    }
    $answer = [System.Windows.Forms.MessageBox]::Show($message,(LocalText 'Quit LocalCutout' '退出LocalCutout'),[System.Windows.Forms.MessageBoxButtons]::YesNo,[System.Windows.Forms.MessageBoxIcon]::Question,[System.Windows.Forms.MessageBoxDefaultButton]::Button2)
    if ($answer -eq [System.Windows.Forms.DialogResult]::Yes) {
        $script:quitting = $true
        $form.Close()
    }
}
$open.Add_Click({ Start-Process ($url + "/?v=18r2") })
$logs.Add_Click({ Start-Process -FilePath explorer.exe -ArgumentList ('"' + $data + '"') })
$retry.Add_Click({ if ($script:process -and -not $script:process.HasExited) { Set-Content -Path (Join-Path $data 'retry-model') -Value 'retry' -Encoding ASCII; $retry.Enabled = $false } else { StartWorker } })
$hide.Add_Click({ HidePanel })
$menuOpen.Add_Click({ Start-Process ($url + "/?v=18r2") })
$menuPanel.Add_Click({ ShowPanel })
$menuLogs.Add_Click({ Start-Process -FilePath explorer.exe -ArgumentList ('"' + $data + '"') })
$menuQuit.Add_Click({ RequestQuit })
$tray.Add_DoubleClick({ if ($open.Enabled) { Start-Process ($url + "/?v=18r2") } else { ShowPanel } })
$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 500
$timer.Add_Tick({
    if ($showEvent.WaitOne(0)) { if ($open.Enabled) { Start-Process ($url + "/?v=18r2") } else { ShowPanel } }
    $seconds = [int]((Get-Date) - $script:startedAt).TotalSeconds
    if ($script:lastPhase -eq 'ready') { $elapsed.Text = (LocalText 'Running in the background. Closing the browser will not stop the service.' '后台运行中 · 关闭网页或收起面板不会停止服务') }
    else { $elapsed.Text = (LocalText "Elapsed: $seconds s" "已用时 $seconds 秒") }
    if (Test-Path $statusPath) {
        try {
            $state = Get-Content -Raw -Encoding UTF8 $statusPath | ConvertFrom-Json
            $script:lastPhase = [string]$state.phase
            $detail.Text = [string]$state.message
            if ($script:zh) {
                if ($script:localized.ContainsKey($detail.Text)) {$detail.Text=$script:localized[$detail.Text]}
                else {$detail.Text=$detail.Text.Replace('Downloading model: ','下载模型：').Replace('About ','预计剩余 ').Replace(' s left',' 秒').Replace('Download interrupted. Retrying','下载中断，正在重试').Replace('from the last checkpoint','续传').Replace('Model download failed after five attempts. Check your connection and retry to resume. Details: ','下载失败，请检查网络后重试。')}
            }
            $names = @{web_ready=(LocalText 'Workspace ready' '网页已就绪');retrying=(LocalText 'Reconnecting' '下载中断，自动重连');checking=(LocalText 'Checking runtime' '检查运行环境');verifying=(LocalText 'Verifying model' '校验模型');migrating=(LocalText 'Importing model' '复用旧版模型');downloading=(LocalText 'Downloading model' '下载抠图模型');cached=(LocalText 'Model ready' '模型已就绪');starting=(LocalText 'Starting service' '启动本地服务');ready=(LocalText 'Running' '已在后台运行');error=(LocalText 'Setup failed' '准备失败');cancelled=(LocalText 'Stopped' '已停止')}
            $heading.Text = $names[[string]$state.phase]
            $tray.Text = (LocalText 'LocalCutout · ' 'LocalCutout · ') + $heading.Text
            if ($null -eq $state.percent) { $bar.Style = 'Marquee' }
            else { $bar.Style = 'Continuous'; $bar.Value = [Math]::Max(0,[Math]::Min(100,[int]$state.percent)) }
            if ($state.web_available -or $state.phase -eq 'ready') {
                $open.Enabled = $true
                $menuOpen.Enabled = $true
                if (-not $script:opened) {
                    # Photoshop mode: keep browser closed until requested.
                    $script:opened = $true
                    HidePanel
                }
            }
            if ($state.phase -eq 'error') { $retry.Enabled = $true; if (-not $state.web_available -and -not $form.Visible) { ShowPanel } }
        } catch { }
    }
    if ($script:process -and $script:process.HasExited) {
        $retry.Enabled = $true
        $open.Enabled = $false
        $menuOpen.Enabled = $false
        if ($script:lastPhase -notin @('error','cancelled')) {
            $heading.Text = (LocalText 'Service stopped' '后台服务已停止')
            $detail.Text = (LocalText 'Open logs and check bootstrap-error.log and service-error.log.' '请点击查看日志，发送 bootstrap-error.log 和 service-error.log。')
        }
    }
})
$form.Add_Shown({ $form.Hide(); StartWorker; $timer.Start() })
$form.Add_FormClosing({
    param($sender,$e)
    if (-not $script:quitting -and $e.CloseReason -eq [System.Windows.Forms.CloseReason]::UserClosing) {
        $e.Cancel = $true
        HidePanel
        return
    }
    $timer.Stop()
    $tray.Text = (LocalText 'LocalCutout · Quitting' 'LocalCutout · 正在退出')
    Set-Content -Path $stopPath -Value 'stop' -Encoding ASCII
    if ($script:process -and -not $script:process.HasExited) {
        if (-not $script:process.WaitForExit(16000)) {
            Start-Process taskkill.exe -ArgumentList @('/PID', [string]$script:process.Id, '/T', '/F') -WindowStyle Hidden -Wait
        }
    }
})
try { [System.Windows.Forms.Application]::Run($form) }
finally {
    $timer.Dispose()
    $tray.Visible = $false
    $tray.Dispose()
    $trayIcon.Dispose()
    $icon.Dispose()
    $showEvent.Dispose()
    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
