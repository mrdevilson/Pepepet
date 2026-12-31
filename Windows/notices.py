"""Include notices from the installed Windows runtime wheels when redistributing."""
import importlib.metadata
import shutil
import sys
from pathlib import Path

dest=Path('Build/WinHost/Vision/Licenses')
dest.mkdir(parents=True,exist_ok=True)
for package in ('numpy','opencv-python-headless','onnxruntime','packaging','flatbuffers','protobuf','coloredlogs','humanfriendly'):
    dist=importlib.metadata.distribution(package)
    for entry in dist.files or []:
        if not entry.name.lower().startswith(('license','thirdpartynotices','copying','notice')):continue
        source=Path(dist.locate_file(entry))
        if source.is_file():shutil.copyfile(source,dest/(package+'-'+entry.name))
shutil.copyfile(Path(sys.base_prefix)/'LICENSE.txt',dest/'Python.txt')
