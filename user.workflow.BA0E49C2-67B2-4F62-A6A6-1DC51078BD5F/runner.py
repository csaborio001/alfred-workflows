"""Browse and run Script Editor documents without shell interpolation."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unicodedata

ROOT = Path('/Users/csaborio/Library/Mobile Documents/com~apple~ScriptEditor2/Documents')
CACHE = Path(os.environ.get('alfred_workflow_cache',str(Path.home()/'Library/Caches/org.csaborio.alfred.script-runner')))
FILES = {'.scpt','.applescript','.js'}
PACKAGES = {'.scptd','.app'}

def fold(text):
    return ''.join(c for c in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(c))

def discover(root=ROOT):
    if not root.is_dir():raise OSError('Script folder unavailable. Open it in Finder and check iCloud downloads: '+str(root))
    result=[]
    def failed(error):raise error
    for current,dirs,files in os.walk(root,onerror=failed,followlinks=False):
        for name in list(dirs):
            path=Path(current)/name
            if name.startswith('.') or path.is_symlink():dirs.remove(name)
            elif path.suffix.lower() in PACKAGES:
                result.append(path);dirs.remove(name)
        for name in files:
            path=Path(current)/name
            if not name.startswith('.') and not path.is_symlink() and path.suffix.lower() in FILES:
                result.append(path)
    return sorted(result,key=lambda p:fold(str(p.relative_to(root))))

def listing(query):
    try:
        terms=fold(query).split()
        items=[{'uid':str(p),'title':p.name,'subtitle':str(p.relative_to(ROOT))+' · Return to run',
                'arg':str(p),'valid':True,'icon':{'type':'fileicon','path':str(p)},'text':{'copy':str(p)}}
               for p in discover(ROOT) if all(t in fold(str(p.relative_to(ROOT))) for t in terms)]
        return {'items':items or [{'title':'No matching scripts' if query else 'No scripts found','subtitle':str(ROOT),'valid':False}]}
    except OSError as error:
        return {'items':[{'title':'Cannot list scripts','subtitle':str(error),'valid':False}]}

def run_script(value,root=ROOT):
    path=Path(value)
    resolved=path.resolve(strict=True)
    resolved.relative_to(root.resolve())
    suffix=resolved.suffix.lower()
    if suffix not in FILES|PACKAGES:raise ValueError('Unsupported script type.')
    if suffix=='.app':command=['/usr/bin/open',str(resolved)]
    else:
        command=['/usr/bin/osascript']
        if suffix=='.js':command+=['-l','JavaScript']
        command.append(str(resolved))
    # No arbitrary timeout: user-selected automations may be long-running.
    return subprocess.run(command,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True,check=True)

def main():
    if len(sys.argv)<2 or sys.argv[1]=='list':
        print(json.dumps(listing(' '.join(sys.argv[2:])),ensure_ascii=False));return
    try:
        run_script(sys.argv[2])
    except (OSError,ValueError,subprocess.CalledProcessError) as error:
        detail=(getattr(error,'stderr',None) or str(error)).strip()
        CACHE.mkdir(parents=True,exist_ok=True)
        (CACHE/'last-error.txt').write_text(detail)
        message='The script failed. Details: '+str(CACHE/'last-error.txt')
        notify='on run argv\ndisplay notification (item 1 of argv) with title "Script Runner"\nend run'
        subprocess.run(['/usr/bin/osascript','-e',notify,message],capture_output=True)
        print(detail,file=sys.stderr)
        sys.exit(1)

if __name__=='__main__':main()
