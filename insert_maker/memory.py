"""Episode-local pointers. A render does not imply editorial approval."""
import json
import os
import tempfile
from pathlib import Path


def read(path,default=None):
    return json.loads(path.read_text()) if path.exists() else default


def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as f:
        json.dump(obj,f,ensure_ascii=False,indent=2)
    os.replace(f.name,path)


def remember(root,dest,c,tag,notes=None):
    import fcntl
    if 'versions' not in dest.parts or root/'work/versions' not in dest.parents:
        raise ValueError('Укажи папку версии')
    state = root/'work/state'/(c['episode']+'.json')
    state.parent.mkdir(parents=True,exist_ok=True)
    with state.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        data = read(state,{'episode':c['episode'],'scenes':{}})
        item = data['scenes'].setdefault(c['name'],{})
        item[tag] = str(dest.relative_to(root))
        item['type'] = c['type']
        data['last_'+tag] = c['name']
        if notes:
            item['note'] = notes
        write(state,data)
    return state


def ident(s):
    if not s or s in ('.','..') or Path(s).name!=s:
        raise ValueError('Ожидается имя без пути')
    return s
