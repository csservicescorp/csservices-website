"""python .github/seo/test_publish.py : the publisher against a throwaway repository, no network."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

import publish as p

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
FILE = 'pressure-cleaning.html'


class Publisher(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.old = os.getcwd()
        self.origin, work = os.path.join(self.tmp, 'o.git'), os.path.join(self.tmp, 'w')
        subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', self.origin], check=True)
        subprocess.run(['git', 'clone', '-q', self.origin, work], check=True, capture_output=True)
        os.chdir(work)
        for k, v in (('user.name', 't'), ('user.email', 't@t.test'), ('core.autocrlf', 'false')):
            p.git('config', k, v)
        p.git('checkout', '-B', 'main')
        p.save(FILE, p.load(os.path.join(ROOT, FILE)).replace('\r\n', '\n'))  # a Windows checkout adds \r
        p.git('add', '.'); p.git('commit', '-m', 'start'); p.git('push', 'origin', 'HEAD:main')
        self.first = p.load(FILE)
        self.change = {'title': 'Pressure Washing in Delray Beach, Florida'}
        self.stuck, self.reports = False, []

    def tearDown(self):
        os.chdir(self.old)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def live(self, url):
        return self.first if self.stuck else p.git('--git-dir', self.origin, 'show', 'main:' + FILE)

    def run_job(self, op='publicar', commit='', tests=True, change=None):
        job = dict(id=7, op=op, page=FILE, change=change or self.change, commit=commit)
        def call(url, token, data=None):
            if data is None:
                return json.dumps({'job': job})
            self.reports.append(data)
        p.main(call, lambda: 't', self.live, lambda s: None, lambda: tests)
        return self.reports[-1]

    def title(self):
        return p.rules.read(p.git('--git-dir', self.origin, 'show', 'main:' + FILE))['title']

    def test_publish_repeat_and_undo(self):
        r = self.run_job()
        self.assertTrue(r['ok']); self.assertEqual(self.title(), self.change['title'])
        self.assertEqual(self.run_job()['commit'], r['commit'])  # the report was lost: same commit, nothing new
        self.assertEqual(p.git('rev-list', '--count', 'HEAD'), '2')
        self.assertTrue(self.run_job('desfazer', r['commit'])['ok'])
        self.assertEqual(p.load(FILE), self.first)

    def test_failed_tests_and_refused_change_publish_nothing(self):
        self.assertFalse(self.run_job(tests=False)['ok'])
        self.assertFalse(self.run_job(change={'title': 'Best Pressure Washing in Delray Beach'})['ok'])
        self.assertEqual(p.git('rev-list', '--count', 'origin/main'), '1')

    def test_live_page_wrong_goes_back(self):
        self.stuck = True
        self.assertFalse(self.run_job()['ok'])
        self.assertEqual(self.title(), p.rules.read(self.first)['title'])

    def test_undo_needs_the_robots_own_commit(self):
        self.assertFalse(self.run_job('desfazer', p.git('rev-parse', 'HEAD'))['ok'])


if __name__ == '__main__':
    unittest.main()
