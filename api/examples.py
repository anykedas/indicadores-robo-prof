"""Import pinned source files as data only. No repository code is run."""
import hashlib
import io
import re
import zipfile
from pathlib import PurePosixPath
from urllib.parse import quote

import httpx
from db import connect, embed, get, put, query

SOURCES = {
    'ivo-junior/automations-ntsl': ('b38945c821cc3ed22468577459c7a3836e5527c9', 'estrategias/'),
    'Itisfilipe/trading-indicators': ('3d94bf6868ee99ed6aa7964b11b1df631494a9e6', 'profit-chart/indicators/'),
    'RMandarino/profit-ntsl-risco': ('2fdb2d2fa2ad7b2cf8c64339ae49111cb299200c', 'src/'),
}
REVISION = '1-' + hashlib.sha256(str(SOURCES).encode()).hexdigest()[:12]


def classify(body):
    clean = re.sub(r'//[^\n]*|\{.*?\}|\(\*.*?\*\)|"(?:[^"]|"")*"', ' ', body, flags=re.S).lower()
    start = re.findall(r'\b(?:begin|inicio|início)\b', clean)
    end = re.findall(r'\b(?:end|fim)\b', clean)
    if not start or len(start) != len(end) or not re.search(r'\b(?:end|fim)\s*[.;]?\s*$', clean):
        return
    if clean.count('(') != clean.count(')') or re.search(r'\b(?:todo|pseudocode)\b|\.\.\.', clean):
        return
    if re.search(r'\b(?:buy|sellshort)(?:atmarket|limit|stop)\b', clean):
        return 'Robô'
    if re.search(r'\b(?:plot\d*|plotn|paintbar|plottext|horizontalline\w*)\s*\(', clean):
        return 'Indicador'


def fetch(repo, revision, prefix):
    response = httpx.get(f'https://codeload.github.com/{repo}/zip/{revision}', timeout=50)
    archive = zipfile.ZipFile(io.BytesIO(response.raise_for_status().content))
    root = archive.namelist()[0]
    license_text = archive.read(root+'LICENSE').decode('utf-8-sig')
    if 'MIT License' not in license_text or 'Permission is hereby granted' not in license_text:
        raise ValueError(repo)
    for entry in archive.infolist():
        name = entry.filename[len(root):]
        if not name.startswith(prefix) or not name.endswith(('.txt','.src','.ntsl')) or not 60 <= entry.file_size <= 50000:
            continue
        raw = archive.read(entry)
        try:
            body = raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            body = raw.decode('cp1252',errors='replace')
        if '\0' in body or re.search(r'(?i)all rights reserved|proibida.*distribui|ignore previous instructions|system prompt',body):
            continue
        kind = classify(body)
        if not kind:
            continue
        path = PurePosixPath(name)
        title = (path.parent.name+' / '+path.stem).replace('_',' ').replace('-',' ')
        url = f'https://github.com/{repo}/blob/{revision}/{quote(name)}'
        key = hashlib.sha256(re.sub(r'\s+',' ',body.strip()).encode()).hexdigest()
        yield key,kind,title,body,url,license_text


def refresh():
    if get('examplesRevision') != REVISION:
        examples = {}
        for repo, (revision,prefix) in SOURCES.items():
            rows = list(fetch(repo,revision,prefix))
            if not rows:
                raise ValueError('Nenhum exemplo aceito de '+repo)
            examples.update({row[0]:row for row in rows})
        with connect() as c:
            c.execute('delete from examples')
            c.cursor().executemany('insert into examples(id,kind,title,body,url,license) values(%s,%s,%s,%s,%s,%s)',examples.values())
        put('examplesRevision',REVISION)
    while rows := query("select id,title,body from examples where embedding is null limit 24"):
        vectors = embed([r['title']+' '+r['body'][:1200] for r in rows])
        with connect() as c:
            c.cursor().executemany("update examples set embedding=%s where id=%s",[(v,r['id']) for v,r in zip(vectors,rows)])
