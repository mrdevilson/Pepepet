"""Assemble a portable Windows folder from a compiled host and the shared exports."""
import argparse
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Mac'))
from check_frames import sequences

def assemble(host,with_vision):
    target=root/'Build'/'Windows'/'Pepepet'
    tmp=target.parent/'Pepepet.staging'
    if tmp.exists():shutil.rmtree(tmp)
    tmp.mkdir(exist_ok=True,parents=True)
    def copy(src,rel):
        out=tmp/rel
        out.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(src,out)
    copy(host/'Pepepet.exe','Pepepet.exe')
    copy(root/'Model/actions.json','actions.json')
    copy(root/'Mac/Strings.txt','Strings.txt')
    copy(root/'Vision/objects.json','Vision/objects.json')
    for path in ('LICENSE','LICENSE-ASSETS.md','LICENSES/CC-BY-NC-4.0.txt'):
        copy(root/path,path)
    for path in (root/'Vision').glob('*.txt'):
        copy(path,Path('Vision/Licenses')/path.name)
    if with_vision:
        helper=host/'Vision'/'PepepetVision'
        if not (helper/'PepepetVision.exe').is_file():raise FileNotFoundError('Run Windows/helper.ps1 first')
        shutil.copytree(helper,tmp/'Vision'/'PepepetVision')
        shutil.copytree(host/'Vision'/'Licenses',tmp/'Vision'/'Licenses',dirs_exist_ok=True)
        for name in ('depth.onnx','scene.onnx','nano.onnx','scenes.json'):
            copy(root/'Build/vision'/name,Path('Vision')/name)
    total=0
    for mint in (True,False):
        folder=Path('Frames/Mint' if mint else 'Frames')
        for prefix,n in sequences(mint):
            for index in range(n):
                path=folder/f'{prefix}{index:03}.png'
                copy(root/path,path)
                total+=1
    assert len(json.loads((tmp/'actions.json').read_text(encoding='utf-8')))==41
    assert len(json.loads((tmp/'Vision/objects.json').read_text(encoding='utf-8')))==160
    (tmp/'Start here.txt').write_text(
        'Pepepet for Windows x64\n\nExtract the complete folder before starting Pepepet.exe.\n'
        'Right-click the cat or click its tray icon. Settings > Language switches languages.\n'
        'Drag the cat above a window to drop it there. Choose Windows > Climb a window to watch the climb.\n'
        'Settings > Wallpaper map lets you draw a path. Right-click the picture to label an object.\n'
        + ('Wallpaper analysis runs on this PC.\n' if with_vision else 'This build includes manual mapping only.\n')
        + 'Guide: https://github.com/mrdevilson/Pepepet/blob/main/Docs/Windows.md\n',
        encoding='utf-8')
    if target.exists():
        if not (target/'Pepepet.exe').is_file():raise RuntimeError('Unexpected build folder')
        shutil.rmtree(target)
    tmp.rename(target)
    print('Packaged',total,'frames in',target)
    return target

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--host',type=Path,default=root/'Build/WinHost')
    p.add_argument('--without-vision',action='store_true')
    p.add_argument('--zip',action='store_true')
    options=p.parse_args()
    folder=assemble(options.host,not options.without_vision)
    if options.zip:
        archive=root/'Build'/('Pepepet-Windows-x64'+('-manual' if options.without_vision else '')+'.zip')
        with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=2) as z:
            for path in sorted(folder.rglob('*')):
                if path.is_file():z.write(path,path.relative_to(folder.parent))
        with ZipFile(archive) as z:
            assert z.testzip() is None
            print(archive,len(z.namelist()),'entries checked')
