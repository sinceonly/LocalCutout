from pathlib import Path
import portable_bootstrap as boot

def test_setup_finishes_without_waiting_for_network():
    installer=Path(__file__).resolve().parents[3]/'installer/localcutout-upgrade.nsi'
    source=installer.read_text()
    install=source.split('Section "LocalCutout and runtime"',1)[1].split('SectionEnd',1)[0]
    assert 'ShowInstDetails hide' in source
    assert 'MUI_FINISHPAGE_RUN_FUNCTION LaunchApp' in source
    assert 'Launch.vbs' in source.split('Function LaunchApp')[1].split('FunctionEnd')[0]
    for command in ('--prepare-only','ExecWait','nsExec::','Finishing LocalCutout setup','SetDetailsView show'):
        assert command not in install
    assert not hasattr(boot,'prepare_install')

def test_no_automatic_panel():
    source=(Path(__file__).resolve().parents[1]/'launcher.ps1').read_text('utf-8-sig')
    timer=source.split('$timer.Add_Tick({')[1].split('$form.Add_Shown')[0]
    for token in ('ShowPanel','HidePanel','BalloonTip','MessageBox','.Show('):
        assert token not in timer
    assert '$menuPanel.Add_Click({ ShowPanel })' in source
    assert '$form.Opacity = 0' in source and '$form.ShowInTaskbar = $false' in source
