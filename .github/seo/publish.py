"""Publishes one page improvement (or one undo) that Agency OS reviewed. Standard library only.

Order: ask Agency OS for the job, apply it with cs_seo_page (same rules as Agency OS), run the site tests, push to main,
wait for the live page and compare. A live page that does not match goes back to the previous version. Safe to run again:
a change that is already committed is only checked and reported."""
import glob
import json
import os
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cs_seo_page as rules

AGENCY = 'https://agency.csservicesfl.com'
WAIT, TRIES = 20, 30  # up to 10 minutes for the deploy


def http(url, token=None, data=None):
    headers = {'User-Agent': 'cs-seo-robot/1.0', 'Cache-Control': 'no-cache'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    if data is not None:
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=None if data is None else json.dumps(data).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8')


def identity():
    """A short-lived token that proves which workflow is calling; asked again for each call because it expires."""
    url = os.environ['ACTIONS_ID_TOKEN_REQUEST_URL'] + '&audience=' + AGENCY + '/cs-seo'
    return json.loads(http(url, os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']))['value']


def git(*args):
    return subprocess.run(['git', *args], check=True, capture_output=True, text=True, encoding='utf-8').stdout.strip()


def site_tests():
    return subprocess.run(['node', '--test', *sorted(glob.glob('tests/*.test.mjs'))]).returncode == 0


def load(file):
    with open(file, encoding='utf-8', newline='') as f:
        return f.read()


def save(file, text):
    with open(file, 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def live_matches(file, fetch, sleep):
    want = rules.read(load(file))
    for n in range(TRIES):
        try:
            if rules.read(fetch(rules.SITE + rules.PAGES[file])) == want:
                return True
        except (OSError, ValueError):
            pass
        if n + 1 < TRIES:
            sleep(WAIT)
    return False


def committed(job_id):
    """The commit of a job that was pushed by an earlier run and is still in force."""
    return git('log', '-1', '--format=%H', '--fixed-strings', '--grep', 'Seo-Change: %d;' % job_id)


def publish(job, fetch, sleep, tests):
    file, change = job['page'], job['change']
    if file not in rules.PAGES:
        return False, '', 'página desconhecida'
    page = load(file)
    sha = committed(job['id'])
    if not (sha and rules.shown(page, change)):
        try:
            save(file, rules.apply(page, change))
        except rules.Refused as e:
            return False, '', str(e)
        if not tests():
            git('checkout', '--', file)
            return False, '', 'os testes do site recusaram a mudança'
        git('add', '--', file)
        git('commit', '-m', 'SEO: improve %s\n\nReviewed by Agency OS.\nSeo-Change: %d;' % (file, job['id']))
        sha = git('rev-parse', 'HEAD')
        git('push', 'origin', 'HEAD:main')
    if live_matches(file, fetch, sleep):
        return True, sha, ''
    git('revert', '--no-edit', sha)
    git('push', 'origin', 'HEAD:main')
    back = live_matches(file, fetch, sleep)
    return False, '', 'a página no ar não mostrou a mudança; ' + ('voltou ao texto anterior' if back else 'a volta foi enviada, mas não foi confirmada no ar')


def undo(job, fetch, sleep, tests):
    file, sha = job['page'], job['commit']
    if file not in rules.PAGES or committed(job['id']) != sha:
        return False, '', 'a publicação original não foi encontrada'
    if rules.shown(load(file), job['change']):
        try:
            git('revert', '--no-edit', sha)
        except subprocess.CalledProcessError:
            git('revert', '--abort')
            return False, '', 'a página mudou depois; precisa de ajuste à mão'
        if not tests():
            git('reset', '--hard', 'origin/main')
            return False, '', 'os testes do site recusaram a volta'
        git('push', 'origin', 'HEAD:main')
    if live_matches(file, fetch, sleep):
        return True, git('rev-parse', 'HEAD'), ''
    return False, '', 'a volta foi enviada, mas não foi confirmada no ar'


def main(call=http, token=identity, fetch=http, sleep=time.sleep, tests=site_tests):
    job = json.loads(call(AGENCY + '/api/cs-seo/next', token()))['job']
    if not job:
        print('Nothing to publish.')
        return 0
    ok, sha, detail = (undo if job['op'] == 'desfazer' else publish)(job, fetch, sleep, tests)
    call(AGENCY + '/api/cs-seo/report', token(), dict(id=job['id'], op=job['op'], ok=ok, commit=sha, detail=detail))
    print(job['op'], job['page'], 'ok' if ok else 'failed: ' + detail)
    return 0 if ok else 1


if __name__ == '__main__':
    git('config', 'user.name', 'github-actions[bot]')
    git('config', 'user.email', '41898282+github-actions[bot]@users.noreply.github.com')
    sys.exit(main())
