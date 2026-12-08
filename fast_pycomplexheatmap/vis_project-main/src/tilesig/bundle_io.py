"""Bounded passive JSON/ZIP integrity and atomic publication helpers."""
import hashlib
import json
import math
import os
from pathlib import PurePosixPath, Path
import stat
import zipfile


def positive(value,name):
    if isinstance(value,bool) or not isinstance(value,int) or value<1:raise ValueError(name+' must be a positive integer')
    return value


def write_json(path,value,budget):
    path.parent.mkdir(parents=True,exist_ok=True)
    remaining=budget[0]
    with path.open('wb') as out:
        for part in json.JSONEncoder(ensure_ascii=False,allow_nan=False,indent=2).iterencode(value):
            encoded=part.encode('utf-8');remaining-=len(encoded)
            if remaining<0:raise MemoryError('metadata exceeds max_metadata_bytes')
            out.write(encoded)
    budget[0]=remaining


def digest(path):
    result=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024**2),b''):result.update(block)
    return result.hexdigest()


def publish(stage,destination,overwrite):
    archive=stage/'bundle.zip'
    members=sorted(p for p in stage.rglob('*') if p.is_file() and p!=archive)
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in members:z.write(p,p.relative_to(stage).as_posix())
    if overwrite:os.replace(archive,destination)
    else:os.link(archive,destination)  # atomic no-clobber, sibling filesystem


def verify_bundle(path,*,max_bytes=1024**3,max_members=10000):
    """Validate inventory and streamed SHA256 without extraction or code loading."""
    positive(max_bytes,'max_bytes');positive(max_members,'max_members')
    def invalid_constant(value):raise ValueError('nonfinite JSON constant '+value)
    def finite_float(value):
        result=float(value)
        if not math.isfinite(result):raise ValueError('nonfinite JSON number '+value)
        return result
    def unique_keys(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError('duplicate JSON key '+key)
            result[key]=value
        return result
    with zipfile.ZipFile(path) as z:
        infos=z.infolist();names=[i.filename for i in infos]
        if len(infos)>max_members:raise MemoryError('bundle exceeds max_members')
        if sum(i.file_size for i in infos)>max_bytes:raise MemoryError('bundle exceeds max_bytes')
        if len(set(names))!=len(names):raise ValueError('duplicate archive member')
        for info in infos:
            name=info.filename;parts=PurePosixPath(name).parts
            if not name or '\\' in name or ':' in name or name.startswith('/') or any(p in ('..','.','') for p in name.split('/')) or info.is_dir() or stat.S_ISLNK(info.external_attr>>16):
                raise ValueError('unsafe archive member '+name)
        if 'manifest.json' not in names:raise ValueError('missing manifest.json')
        manifest=json.loads(z.read('manifest.json'),parse_constant=invalid_constant,parse_float=finite_float,object_pairs_hook=unique_keys)
        if not isinstance(manifest,dict) or type(manifest.get('schema_version')) is not int or manifest.get('schema_version')!=1:raise ValueError('unsupported bundle schema_version')
        inventory=manifest.get('files')
        if not isinstance(inventory,dict) or set(inventory)!=set(names)-{'manifest.json'}:raise ValueError('manifest inventory differs from archive')
        required={'README.md','versions.json','resources.json'}
        panels=manifest.get('panels');reproduction=manifest.get('reproduction')
        if type(manifest.get('data_included')) is not bool or not isinstance(panels,list) or not panels or not isinstance(reproduction,dict) or reproduction.get('automatic_reconstruction') is not False or not isinstance(reproduction.get('requirements'),list):
            raise ValueError('invalid required bundle schema fields')
        if not any('images/heatmap.'+f in names for f in ('png','pdf','svg')):raise ValueError('bundle requires native image artifacts')
        for i,panel in enumerate(panels):
            prefix=f'panels/{i:04d}'
            if not isinstance(panel,dict) or type(panel.get('index')) is not int or panel['index']!=i or panel.get('path')!=prefix:
                raise ValueError('invalid panel schema')
            required.update(prefix+'/'+f+'.json' for f in ('config','order','palette','transforms','source','algorithms'))
            if manifest['data_included']:required.update(prefix+'/data/'+f+'.npy' for f in ('retained_numeric','display_values'))
        if not required.issubset(inventory):raise ValueError('missing required bundle members')
        for info in infos:
            if info.filename=='manifest.json':continue
            entry=inventory[info.filename]
            if not isinstance(entry,dict) or entry.get('bytes')!=info.file_size:raise ValueError('member size mismatch '+info.filename)
            h=hashlib.sha256()
            with z.open(info) as stream:
                for block in iter(lambda:stream.read(1024**2),b''):h.update(block)
            if h.hexdigest()!=entry.get('sha256'):raise ValueError('member checksum mismatch '+info.filename)
    manifest['integrity_verified']=True
    return manifest
