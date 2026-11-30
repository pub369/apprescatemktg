import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from html.parser import HTMLParser
from pathlib import Path


FACTORY = Path(__file__).resolve().parents[1]


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'href' in attrs:
            self.links.append((tag, attrs))


class BuildTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=FACTORY, prefix='.test-')
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.root = self.repo / 'factory'
        self.product = self.root / 'products' / 'psicologia'
        self.product.mkdir(parents=True)
        if (FACTORY / 'build.py').exists():
            shutil.copyfile(FACTORY / 'build.py', self.root / 'build.py')
        (self.repo / 'style.css').write_text('body{}')
        self.names = ['index.html', 'README.md', 'LICENSE']
        for name in self.names:
            (self.product / name).write_bytes(b'Example\n')
        self.item = dict(id='psicologia', type='standalone-html', title='Clínica & salud',
                         description='Ejemplo local.', files=self.names)
        self.manifest = dict(schema_version=1, products=[self.item])
        self.dist = self.root / 'dist'

    def run_build(self, raw=None):
        (self.root / 'manifest.json').write_bytes((json.dumps(self.manifest) if raw is None else raw).encode())
        return subprocess.run([sys.executable, '-B', str(self.root / 'build.py')], cwd=self.repo,
                              capture_output=True, text=True, encoding='utf-8', errors='replace')

    def ok(self):
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_builds_verifiable_local_candidate(self):
        self.ok()
        package = self.dist / 'psicologia.zip'
        with zipfile.ZipFile(package) as z:
            self.assertEqual(z.namelist(), sorted(self.names))
            self.assertIsNone(z.testzip())
        catalog = json.loads((self.dist / 'catalog.json').read_bytes())
        entry, = catalog['products']
        self.assertEqual(catalog['status'], 'candidate')
        self.assertEqual(entry['sha256'], hashlib.sha256(package.read_bytes()).hexdigest())
        self.assertEqual(entry['bytes'], package.stat().st_size)
        self.assertEqual(entry['download'], package.name)
        html = (self.dist / 'catalog.html').read_text(encoding='utf-8')
        for expected in ('Candidato', 'Clínica &amp; salud', 'recursos-grid', 'recurso-card', 'btn-sm-primary'):
            self.assertIn(expected, html)
        parser = Links(); parser.feed(html)
        self.assertIn(('link', {'rel':'stylesheet', 'href':'../../style.css'}), parser.links)
        self.assertTrue(any(a['href'] == package.name and 'download' in a for _, a in parser.links))
        self.assertTrue(all((self.dist / a['href']).is_file() for _, a in parser.links))

    def test_rebuild_identical_across_checkout_endings_and_order(self):
        self.ok()
        first = {f.name: f.read_bytes() for f in self.dist.iterdir()}
        self.item['files'].reverse()
        for path in self.product.iterdir():
            path.write_bytes(path.read_bytes().replace(b'\n', b'\r\n'))
        self.ok()
        self.assertEqual(first, {f.name: f.read_bytes() for f in self.dist.iterdir()})

    def rejected(self, raw=None):
        result = self.run_build(raw)
        self.assertNotEqual(result.returncode, 0, 'unsafe input accepted')
        self.assertIn('Build refused:', result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        return result.stderr

    def test_rejects_ambiguous_or_unsafe_manifests(self):
        original = json.dumps(self.manifest)
        for change in [lambda m,p: m['products'].append(dict(p)),
                       lambda m,p: m.update(schema_version=True), lambda m,p: m.update(products=[]),
                       lambda m,p: p.update(source='../../'), lambda m,p: p.update(type='other'),
                       lambda m,p: p.update(id='../psicologia'), lambda m,p: p.update(id='con'),
                       lambda m,p: p.update(title=''), lambda m,p: p['files'].remove('LICENSE'),
                       lambda m,p: p['files'].append('README.md')]:
            m = json.loads(original); change(m,m['products'][0]); self.rejected(json.dumps(m))
        for name in ('../other.md', '/LICENSE', 'a\\b.md', 'C:/x.md', '.env', 'file:stream',
                     'CON.txt', 'file.', 'a//b.md', 'unknown.exe', 'config.yaml'):
            m = json.loads(original); m['products'][0]['files'].append(name)
            with self.subTest(name=name): self.rejected(json.dumps(m))
        for raw in ('{', original.replace('"schema_version":', '"schema_version": 1, "schema_version":')):
            self.rejected(raw)
        self.assertFalse(self.dist.exists())

    def test_standalone_rejects_active_or_external_html(self):
        for html in ('<script>alert(1)</script>', '<form></form>', '<base href="https://example.test">',
                     '<img src="other.png">', '<a href="//example.test">A</a>', '<svg onload="x()"/>',
                     '<meta http-equiv="refresh" content="0;url=x">', '<style>@import "a.css";</style>',
                     '<style>body{background:url(https://example.test/a)}</style>'):
            with self.subTest(html=html):
                (self.product / 'index.html').write_text(html); self.rejected()
        self.assertFalse(self.dist.exists())

    def test_agent_rejects_sensitive_named_text(self):
        (self.product / 'index.html').unlink(); self.names.remove('index.html')
        name = 'skills/agenda/SKILL.md'; (self.product / name).parent.mkdir(parents=True)
        (self.product / name).write_text('Agenda'); self.names.append(name)
        self.item.update(type='hermes-agent', entrypoint=name)
        self.names.append('credentials.txt'); (self.product / 'credentials.txt').write_text('private text')
        self.rejected()

    def test_unlisted_or_binary_product_input_yields_no_catalog(self):
        hidden = self.product / '.env'; hidden.write_text('test')
        self.rejected(); hidden.unlink()
        (self.product / 'index.html').write_bytes(b'abc\x00def')
        self.rejected(); self.assertFalse(self.dist.exists())

    def test_scans_contents_and_metadata_without_echoing_secrets(self):
        for value in ('ghp_' + 'x'*36, '-----BEGIN PRIVATE KEY-----', 'api_key = "demo-not-a-key"',
                      'AKIA' + 'A'*16, 'github_pat_' + 'X'*60, 'sk-proj-' + 'A'*36):
            for field in ('title', 'file'):
                with self.subTest(field=field, value=value[:4]):
                    if field == 'title': self.item['title'] = value
                    else: (self.product / 'LICENSE').write_text(value)
                    self.assertNotIn(value, self.rejected())
                    self.item['title'] = 'Test'; (self.product / 'LICENSE').write_text('Example')
        self.assertFalse(self.dist.exists())

    def test_versioned_candidate_has_local_source_preview(self):
        self.item['version'] = '1.0.0'; self.ok()
        row, = json.loads((self.dist / 'catalog.json').read_bytes())['products']
        self.assertEqual(row['version'], '1.0.0')
        parser = Links(); parser.feed((self.dist / 'catalog.html').read_text(encoding='utf-8'))
        self.assertTrue(any((self.dist / a['href']).resolve() == self.product / 'index.html' for _, a in parser.links))
        self.item['version'] = '../../bad'; self.rejected()

    def test_refuses_unmanaged_dist_and_hard_links(self):
        self.dist.mkdir(); note = self.dist / 'personal.md'; note.write_text('retain')
        self.rejected(); self.assertEqual(list(self.dist.iterdir()), [note]); note.unlink()
        target = self.repo / 'external.txt'; target.write_text('retain')
        (self.dist / 'catalog.json').hardlink_to(target)
        self.rejected(); self.assertEqual(target.read_text(), 'retain')
        (self.dist / 'catalog.json').unlink()
        (self.product / 'LICENSE').unlink(); (self.product / 'LICENSE').hardlink_to(target)
        self.rejected()

    def test_directory_links_do_not_redirect_reads_or_writes(self):
        import os
        def link_at(link, target):
            if os.name == 'nt':
                subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)], capture_output=True, check=True)
            else:
                link.symlink_to(target, target_is_directory=True)
        elsewhere = self.repo / 'outside'; elsewhere.mkdir()
        link_at(self.dist, elsewhere); self.rejected(); self.assertEqual(list(elsewhere.iterdir()), [])
        if os.name == 'nt': self.dist.rmdir()
        else: self.dist.unlink()
        elsewhere.rmdir(); self.product.rename(elsewhere); link_at(self.product, elsewhere); self.rejected()

    def test_rebuild_removes_retired_archives(self):
        other = dict(self.item, id='second'); self.manifest['products'].append(other)
        shutil.copytree(self.product, self.product.parent / 'second'); self.ok()
        self.manifest['products'].remove(other); self.ok()
        self.assertFalse((self.dist / 'second.zip').exists())

    def test_missing_second_product_preserves_previous_dist(self):
        self.ok()
        before = {f.name:f.read_bytes() for f in self.dist.iterdir()}
        self.manifest['products'].append(dict(self.item, id='second'))
        self.rejected()
        self.assertEqual(before, {f.name:f.read_bytes() for f in self.dist.iterdir()})

    def test_agent_with_nested_skill_only_packages_reviewed_text(self):
        (self.product / 'index.html').unlink(); self.names.remove('index.html')
        name = 'skills/agenda/SKILL.md'
        (self.product / name).parent.mkdir(parents=True)
        (self.product / name).write_text('# Agenda\n')
        self.names.append(name); self.item.update(type='hermes-agent', entrypoint=name)
        self.ok()
        with zipfile.ZipFile(self.dist / 'psicologia.zip') as z:
            self.assertEqual(z.namelist(), sorted(self.names))
        item, = json.loads((self.dist / 'catalog.json').read_bytes())['products']
        self.assertEqual(item['entrypoint'], name)
        for bad in ('../outside.md', 'skills/missing/SKILL.md', 'README.md'):
            self.item['entrypoint'] = bad; self.rejected()


if __name__ == '__main__':
    unittest.main()
