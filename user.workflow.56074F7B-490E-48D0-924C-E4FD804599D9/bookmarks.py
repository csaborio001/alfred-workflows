"""Alfred bookmark manager. Local SQLite storage, no third-party dependencies."""
from html.parser import HTMLParser
import re
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import unicodedata
from urllib.parse import urlsplit, urlunsplit

DATA = Path(os.environ.get('alfred_workflow_data', str(Path.home()/'Library/Application Support/Alfred/Workflow Data/org.csaborio.alfred.bookmarks')))
BROWSERS = {'ff':'/Applications/Firefox.app','ffdev':'/Applications/Firefox Developer Edition.app','chrome':'/Applications/Google Chrome.app'}
LABELS = {'delete':'Delete Bookmark','ff':'Open with FF','ffdev':'Open with FF Dev','chrome':'Open with Chrome'}

def normalize_url(value):
    value=value.strip()
    if not value or any(c.isspace() or ord(c)<32 for c in value):
        raise ValueError('Enter a web URL without spaces, for example https://example.com')
    if '://' not in value:value='https://'+value
    p=urlsplit(value)
    if p.scheme.lower() not in ('http','https') or not p.hostname or p.username is not None or p.password is not None:
        raise ValueError('Use an http:// or https:// URL without embedded credentials.')
    port=p.port
    host=p.hostname.lower()
    if ':' in host:host='['+host+']'
    else:host=host.encode('idna').decode('ascii')
    if port is not None:host+=':'+str(port)
    return urlunsplit((p.scheme.lower(),host,p.path or '/',p.query,p.fragment))

def clean_title(value):
    return ' '.join(value.split())[:500]


def parse_add(value):
    parts=value.strip().split(None,1)
    url=normalize_url(parts[0] if parts else '')
    title=parts[1].strip() if len(parts)>1 else ''
    if len(title)>1 and title[0]==title[-1] and title[0] in ('"', "'"):
        title=title[1:-1]
    return url,clean_title(title)


class TitleParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.active=False
        self.done=False
        self.parts=[]
    def handle_starttag(self, tag, attrs):
        if tag=='title' and not self.done:self.active=True
    def handle_endtag(self, tag):
        if tag=='title' and self.active:self.active=False;self.done=True
    def handle_data(self,data):
        if self.active:self.parts.append(data)


def fetch_title(url):
    # Fetch only when saving, never while filtering or typing. No insecure TLS.
    try:
        response=subprocess.run([
            '/usr/bin/curl','--silent','--show-error','--fail','--location',
            '--max-redirs','5','--max-time','6','--max-filesize','1048576',
            '--proto','=http,https','--proto-redir','=http,https',
            '--user-agent','AlfredBookmarkManager/1.1','--',url,
        ],capture_output=True,timeout=8,check=True)
        data=response.stdout[:1048576]
        charset=re.search(br'charset\s*=\s*["\']?([a-zA-Z0-9_-]+)',data[:8192],re.I)
        encoding=charset[1].decode('ascii') if charset else 'utf-8'
        try:html=data.decode(encoding,errors='replace')
        except LookupError:html=data.decode('utf-8',errors='replace')
        parser=TitleParser();parser.feed(html)
        return clean_title(''.join(parser.parts)) or url
    except (OSError,subprocess.SubprocessError,ValueError):
        return url


def connect():
    DATA.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(str(DATA/'bookmarks.sqlite3'),timeout=10)
    db.row_factory=sqlite3.Row
    db.execute('BEGIN IMMEDIATE')
    db.execute('CREATE TABLE IF NOT EXISTS bookmarks (id INTEGER PRIMARY KEY, url TEXT NOT NULL UNIQUE, title TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)')
    if 'title' not in {row['name'] for row in db.execute('PRAGMA table_info(bookmarks)')}:
        db.execute('ALTER TABLE bookmarks ADD COLUMN title TEXT')
    db.commit()
    return db

def fold(value):
    return ''.join(c for c in unicodedata.normalize('NFKD',value.casefold()) if not unicodedata.combining(c))

def item(title,subtitle,arg=None,**extra):
    return dict(title=title,subtitle=subtitle,valid=arg is not None,**({'arg':json.dumps(arg)} if arg is not None else {}),**extra)

def listing(query):
    with connect() as db:
        if query=='add' or query.startswith('add '):
            try:
                url,title=parse_add(query[3:])
                existing=db.execute('SELECT id FROM bookmarks WHERE url=?',(url,)).fetchone()
                return [item(('Update bookmark title' if title else 'Refresh bookmark title') if existing else 'Add bookmark', (title+' · '+url) if title else url+' · Fetch page title on Return', {'mode':'add','url':url,'title':title})]
            except (ValueError,UnicodeError) as e:return [item('Add a bookmark',str(e))]
        if query.startswith('@'):
            row=db.execute('SELECT * FROM bookmarks WHERE id=?',(query[1:].strip(),)).fetchone()
            if not row:return [item('Bookmark no longer exists','Type bk to return to your bookmarks.')]
            return [item(label,row['url'],{'mode':mode,'url':row['url']} if mode=='delete' or Path(BROWSERS[mode]).exists() else None) for mode,label in LABELS.items()]
        rows=db.execute("SELECT * FROM bookmarks ORDER BY COALESCE(NULLIF(title,''),url) COLLATE NOCASE").fetchall()
        tokens=fold(query).split()
        results=[]
        for row in rows:
            if not all(token in fold((row['title'] or '')+' '+row['url']) for token in tokens):continue
            url=row['url']
            results.append(item(row['title'] or url,url+' · →: actions · Tab: options',{'mode':'open','url':url},uid=str(row['id']),autocomplete='@'+str(row['id']),action={'url':url},text={'copy':url}))
        return results or [item('No matching bookmarks' if rows else 'No bookmarks yet','Save one with bk add https://example.com')]

def show(query=''):
    script='on run argv\ntell application "Alfred 5" to search ("bk " & item 1 of argv)\nend run'
    subprocess.run(['/usr/bin/osascript','-e',script,query],check=True,capture_output=True,timeout=10)

def perform(mode,value,title=None):
    url=normalize_url(value)
    if mode=='add':
        resolved=clean_title(title or '') or fetch_title(url)
        with connect() as db:
            existing=db.execute('SELECT title FROM bookmarks WHERE url=?',(url,)).fetchone()
            if existing:
                # Keep a useful old title if a refresh failed.
                if resolved!=url or not existing['title']:
                    db.execute('UPDATE bookmarks SET title=? WHERE url=?',(resolved,url))
            else:
                db.execute('INSERT INTO bookmarks(url,title) VALUES (?,?)',(url,resolved))
        show()
    elif mode=='delete':
        with connect() as db:
            result=db.execute('DELETE FROM bookmarks WHERE url=?',(url,))
            if not result.rowcount:raise ValueError('This URL is not a saved bookmark. Nothing was deleted.')
        show()
    elif mode=='open' or mode in BROWSERS:
        command=['/usr/bin/open']
        if mode in BROWSERS:
            if not Path(BROWSERS[mode]).exists():raise ValueError('Browser is not installed: '+BROWSERS[mode])
            command+=['-a',BROWSERS[mode]]
        subprocess.run(command+[url],check=True,capture_output=True,timeout=15)
    else:raise ValueError('Unknown bookmark action.')

def main():
    mode=sys.argv[1] if len(sys.argv)>1 else 'list'
    value=' '.join(sys.argv[2:])
    try:
        if mode=='list':
            items=listing(value)
            error=DATA/'error.txt'
            if error.exists():
                items.insert(0,item('Bookmark action failed',error.read_text()))
                error.unlink()
            print(json.dumps({'items':items},ensure_ascii=False))
        elif mode=='action':
            request=json.loads(value);perform(request['mode'],request['url'],request.get('title'))
        else:perform(mode,value)
    except Exception as e:
        if mode=='list':print(json.dumps({'items':[item('Cannot read bookmarks',str(e))]}))
        else:
            DATA.mkdir(parents=True,exist_ok=True)
            (DATA/'error.txt').write_text(str(e))
            show()
            sys.exit(1)

if __name__=='__main__':main()
