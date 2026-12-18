"""Transition release: move the update channel from GitHub to the Central GMJ server.

Publicado em 18/12/2026 com a area /recovery da Central GMJ ja no ar e
validada com o manifesto da v1.1.0 (pre-condicoes cumpridas).

Escopo deliberadamente minimo (ultima release via GitHub): so o canal muda.
Sem retomada de download e sem botao de rollback nesta versao - ver README.
O servidor emula o JSON da API de releases do GitHub em
https://centralgmj.pp.ua/recovery/versao.json, entao o parser, a validacao
de SHA-256 obrigatoria, a troca com helper, o .bak e a reabertura nao mudam.
"""
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

base, output = map(Path, sys.argv[1:3])

CHANNEL_BASE = 'https://centralgmj.pp.ua/recovery'
CHANNEL_HOST = 'centralgmj.pp.ua'
OLD_REPO = 'rikardo1990-a11y/GMJ-Recovery-Pro'


def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Unexpected number of matches for ' + old[:65])
    return text.replace(old, new, 1)


def edit_one_of(text, candidates, make_new):
    """Replace the single candidate that occurs exactly once; fail otherwise.

    Used only where the exact quoting in the 1.1.0 file was not confirmed
    byte a byte (base 0.8.0 code, untouched by every later patch read).
    Failing loudly in CI is intended: never guess silently.
    """
    hits = [c for c in candidates if text.count(c) == 1]
    if len(hits) != 1:
        raise ValueError('Expected exactly one candidate once, got %r' % (hits,))
    return text.replace(hits[0], make_new(hits[0]), 1)


def migrate_channel(text):
    # 0. Nothing may point at the new channel yet.
    if CHANNEL_HOST in text:
        raise ValueError('Channel host already present before migration')

    # 1. Allowlist in GMJReleaseRequest: add the Central host, keep the
    #    GitHub hosts (removing them is not needed for the transition and
    #    would be one more change in the last GitHub-delivered release).
    #    Anchor on the last known host literal; quoting style unconfirmed.
    for host in ('api.github.com', 'github.com',
                 'release-assets.githubusercontent.com',
                 'objects.githubusercontent.com'):
        if host not in text:
            raise ValueError('Allowlist host not found: ' + host)
    text = edit_one_of(
        text,
        ["'objects.githubusercontent.com'", '"objects.githubusercontent.com"'],
        lambda old: old + ',' + old[0] + CHANNEL_HOST + old[0],
    )

    # 2. Channel constant, place 1 of 2: script-scope constant from the
    #    0.8.0 base. Renamed to $script:gmjUpdateBase; the count guard makes
    #    the rename fail in CI if anything else still references the old
    #    name (no other reference is known - see README pendencies).
    if text.count('gmjReleaseRepo') != 1:
        raise ValueError('gmjReleaseRepo referenced more than once; review rename')
    text = edit_one_of(
        text,
        ["$script:gmjReleaseRepo='" + OLD_REPO + "'",
         '$script:gmjReleaseRepo="' + OLD_REPO + '"'],
        lambda old: "$script:gmjUpdateBase='" + CHANNEL_BASE + "'",
    )

    # 3. Channel constant, place 2 of 2: hardcoded repo inside the
    #    background-worker string (patch 0.9.1, confirmed verbatim).
    text = edit(text,
                " $repo='" + OLD_REPO + "'\n",
                " $base='" + CHANNEL_BASE + "'\n")

    # 4. Version endpoint: GitHub API -> manifesto emulating its JSON.
    text = edit(text,
                '$raw=GMJReleaseRequest "https://api.github.com/repos/$repo/releases/latest" 2097152',
                '$raw=GMJReleaseRequest "$base/versao.json" 2097152')

    # 5. Expected EXE URL (browser_download_url must match this exactly).
    #    The .sha256 URL is derived as $url+'.sha256' since patch 0.9.5,
    #    so it follows automatically; digest/size/MZ/SHA-256 checks stay.
    text = edit(text,
                '$asset=$assets[0];$url="https://github.com/$repo/releases/download/$($release.tag_name)/GMJ-Recovery-Pro.exe"',
                '$asset=$assets[0];$url="$base/GMJ-Recovery-Pro.exe"')

    # 6. User-facing/log texts that name GitHub (both confirmed verbatim:
    #    log line and digest error came from patch 0.9.5).
    text = edit(text,
                "GMJUpdateLog 'Consultando release estável no GitHub.'",
                "GMJUpdateLog 'Consultando release estável no servidor da Central GMJ.'")
    text = edit(text,
                "throw 'Digest do GitHub inválido.'",
                "throw 'Digest do manifesto inválido.'")

    # 7. Final guards: no old channel left, new channel exactly where
    #    expected (allowlist + two constants).
    if OLD_REPO in text or 'api.github.com/repos' in text or '$repo' in text:
        raise ValueError('Old GitHub channel reference left in GMJ-Update.ps1')
    if text.count(CHANNEL_HOST) != 3 or text.count('versao.json') != 1:
        raise ValueError('Unexpected number of new-channel references')
    return text


with ZipFile(base) as original, ZipFile(output, 'w', ZIP_DEFLATED) as dest:
    for name in original.namelist():
        data = original.read(name)
        if name.endswith(('.ps1', '.c', '.cs', '.txt', '.yml', '.py')) and '/GMJ-Fido' not in name:
            text = data.decode('utf-8').replace('1.1.0', '1.2.0').replace('GMJ-110-', 'GMJ-120-')
            if name == 'branding.py':
                # Native FileVersion 1.2.0.0, same pattern as 1.1.0.py
                # (which asserted 2 occurrences of the previous value).
                assert text.count('(1<<16)|1,0') == 2
                text = text.replace('(1<<16)|1,0', '(1<<16)|2,0')
            elif name == 'payload/GMJ-Update.ps1':
                text = migrate_channel(text)
            data = text.encode('utf-8')
        dest.writestr(name, data)

print('1.2.0: update channel moved to centralgmj.pp.ua/recovery (GitHub-shaped manifesto). Download, SHA-256, swap and boot policies unchanged.')
