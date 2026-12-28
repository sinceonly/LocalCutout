import base64, hashlib, json, os, time, urllib.request, zipfile
from pathlib import Path

parts = json.loads(Path('parts.json').read_text())
repo = os.environ['GITHUB_REPOSITORY']
def read_blob(sha):
    request = urllib.request.Request(f'https://api.github.com/repos/{repo}/git/blobs/{sha}',
        headers={'Authorization': 'Bearer '+os.environ['GH_TOKEN'], 'Accept':'application/vnd.github+json'})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                blob=json.load(response)
            data=base64.b64decode(blob['content'])
            if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=sha:
                raise ValueError('Blob digest mismatch')
            return data
        except OSError:
            if attempt==3: raise
            time.sleep(2**attempt)
for path, ids in parts.items():
    print(path, len(ids), flush=True)
    with open(path,'wb') as out:
        for sha in ids:
            out.write(read_blob(sha))
    with zipfile.ZipFile(path) as archive:
        if archive.testzip(): raise ValueError('Bad ZIP')
