from pathlib import Path

from fastapi.testclient import TestClient

from app import panel_check
from app.server import create_app


def test_preflight_and_contact(tmp_path, monkeypatch):
    monkeypatch.setenv('CUTOUT_DATA_DIR', str(tmp_path))
    panel = Path(__file__).resolve().parents[3]/'LocalCutout-PS-1.8.5.ccx'
    monkeypatch.setattr(panel_check, 'PANEL', panel)
    mock = dict(versions=['24.7.0', '26.0.0'], association=False, cloud=True, running=False)
    monkeypatch.setattr(panel_check, 'windows_probe', lambda: mock)
    with TestClient(create_app(), base_url='http://localhost') as client:
        path = '/api/plugins/photoshop/'
        headers = {'X-LocalCutout':'check'}
        def check():
            return client.post(path+'check', headers=headers).json()
        assert client.post(path+'check').status_code == 403
        assert client.post(path+'check',headers=dict(headers,origin='https://elsewhere.example')).status_code==403
        assert check() == dict(report=mock, minimum='25.0.0', contact=None)
        assert client.get(path+'package').content == panel.read_bytes()
        assert client.get('/api/ps/v1/status').status_code == 401
        assert check()['contact'] is None
        (tmp_path/'ps-pair.txt').write_text('b'*32)
        assert client.post('/api/ps/v1/pair',headers={'x-pair':'b'*32}).is_success
        assert check()['contact'] is not None
        bad = tmp_path/'damaged.ccx'
        bad.write_bytes(b'corrupt')
        monkeypatch.setattr(panel_check,'PANEL',bad)
        assert check()['minimum'] is None
        assert client.get(path+'package').status_code == 409


def test_install_and_releases(tmp_path,monkeypatch):
    from app import panel_release as release
    import hashlib,io,json,zipfile
    monkeypatch.setenv('CUTOUT_DATA_DIR',str(tmp_path))
    panel=Path(__file__).resolve().parents[3]/'LocalCutout-PS-1.8.5.ccx'
    monkeypatch.setattr(panel_check,'PANEL',panel)
    versions=['24.1.0']
    monkeypatch.setattr(panel_check,'windows_probe',lambda:dict(versions=versions))
    opened=[]
    monkeypatch.setattr(release,'open_ccx',lambda data,v,d:opened.append(v))
    buf=io.BytesIO()
    with zipfile.ZipFile(panel) as src,zipfile.ZipFile(buf,'w') as dst:
        for name in src.namelist():
            dst.writestr(name,src.read(name).replace(b'2.0.13',b'2.0.14'))
    data=buf.getvalue()
    asset=dict(id=33,name='LocalCutout-PS-1.8.10.ccx',state='uploaded',digest='sha256:'+hashlib.sha256(data).hexdigest())
    item=dict(draft=False,prerelease=False,assets=[asset],body='zh: 测试更新\nen: Test update')
    def fetch(path,binary=False):
        if binary:
            assert path=='/assets/33'
            return data
        return json.dumps([item,dict(item,prerelease=True,assets=[dict(asset,name='LocalCutout-PS-2.0.0.ccx')])])
    monkeypatch.setattr(release,'fetch',fetch)
    with TestClient(create_app(),base_url='http://localhost') as c:
        install='/api/plugins/photoshop/install?version='
        check='/api/plugins/photoshop/releases?refresh=true'
        assert c.post(install+'1.8.5').status_code==403
        c.headers.update({'x-localcutout':'panel','origin':'http://localhost'})
        assert c.post(install+'1.8.5').json()['detail']=='photoshop'
        versions.append('26.0.1')
        assert c.post(install+'1.8.5').json()['state']=='opened'
        info=c.post(check).json()
        assert info['latest']=='1.8.10' and info['notes']['zh']=='测试更新'
        assert c.post(install+'1.8.10').is_success
        asset['digest']='sha256:bad'
        c.post(check)
        assert c.post(install+'1.8.10').status_code==422
        assert c.post(install+'../../test').status_code==422
        assert opened==['1.8.5','1.8.10']
