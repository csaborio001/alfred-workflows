import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('bookmarks',ROOT/'bookmarks.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)

class BookmarkTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.data=patch.object(b,'DATA',Path(self.temp.name));self.data.start()
  self.show=patch.object(b,'show');self.show.start()
 def tearDown(self):self.show.stop();self.data.stop();self.temp.cleanup()
 def test_add_search_duplicate_delete(self):
  b.perform('add','Example.com','Example');b.perform('add','https://example.com/','Example')
  self.assertEqual(len(b.listing('')),1)
  self.assertEqual(b.listing('example')[0]['action'],{'url':'https://example.com/'})
  row=b.listing('')[0];menu=b.listing(row['autocomplete'])
  self.assertEqual([i['title'] for i in menu],list(b.LABELS.values()))
  b.perform('delete','https://example.com/')
  self.assertFalse(b.listing('')[0]['valid'])
  with self.assertRaises(ValueError):b.perform('delete','https://example.com/')
 def test_url_validation(self):
  for value in ['', 'javascript:alert(1)','file:///tmp/file','https://user:pass@example.com','https://example.com/a b','https://example.com:bad']:
   with self.subTest(value=value),self.assertRaises(ValueError):b.normalize_url(value)
  self.assertEqual(b.normalize_url('example.com?a=1&b=2'),'https://example.com/?a=1&b=2')
 def test_browser_routes(self):
  url='https://example.com/?q=$(literal)&a=1'
  with patch.object(b.subprocess,'run') as run:
   b.perform('open',url);self.assertEqual(run.call_args.args[0],['/usr/bin/open',url])
   for mode,path in b.BROWSERS.items():
    b.perform(mode,url);self.assertEqual(run.call_args.args[0],['/usr/bin/open','-a',path,url])
 def test_titles(self):
  url,title=b.parse_add('example.com My Favourite Website')
  self.assertEqual(title,'My Favourite Website')
  with patch.object(b,'fetch_title') as fetch:
   b.perform('add',url,title);fetch.assert_not_called()
   self.assertEqual(b.listing('favourite')[0]['title'],title)
  with patch.object(b,'fetch_title',return_value='Automatic Title') as fetch:
   b.perform('add',url);fetch.assert_called_once_with(url)
  self.assertEqual(b.listing('automatic')[0]['title'],'Automatic Title')
  with patch.object(b,'fetch_title',return_value=url):b.perform('add',url)
  self.assertEqual(b.listing('automatic')[0]['title'],'Automatic Title')
  self.assertEqual(len(b.listing('')),1)
  with patch.object(b,'fetch_title') as fetch:
   payload=json.loads(b.listing('add example.com "A quoted title"')[0]['arg'])
   self.assertEqual(payload['title'],'A quoted title');fetch.assert_not_called()
 def test_fetch(self):
  with patch.object(b.subprocess,'run') as run:
   run.return_value.stdout=b'<html><title>  Example &amp; Test \n Page </title></html>'
   self.assertEqual(b.fetch_title('https://example.com/'),'Example & Test Page')
   run.return_value.stdout=b'<html>No title</html>'
   self.assertEqual(b.fetch_title('https://example.com/'),'https://example.com/')
   run.side_effect=b.subprocess.TimeoutExpired('curl',8)
   self.assertEqual(b.fetch_title('https://example.com/'),'https://example.com/')
 def test_migration(self):
  import sqlite3
  with sqlite3.connect(str(b.DATA/'bookmarks.sqlite3')) as db:
   db.execute('CREATE TABLE bookmarks (id INTEGER PRIMARY KEY, url TEXT UNIQUE, created TEXT DEFAULT CURRENT_TIMESTAMP)')
   db.execute('INSERT INTO bookmarks(url) VALUES (?)',('https://legacy.example/',))
  row=b.listing('legacy')[0]
  self.assertEqual(row['title'],'https://legacy.example/')
  b.perform('add','https://legacy.example/','Legacy title')
  self.assertEqual(b.listing('legacy')[0]['uid'],row['uid'])

 def test_graph(self):
  import plistlib
  d=plistlib.loads((ROOT/'info.plist').read_bytes());ids={o['uid'] for o in d['objects']}
  for uid,edges in d['connections'].items():
   self.assertIn(uid,ids)
   for edge in edges:self.assertIn(edge['destinationuid'],ids)
  self.assertEqual(sum(o['type'].endswith('trigger.universalaction') for o in d['objects']),4)

if __name__=='__main__':unittest.main()
