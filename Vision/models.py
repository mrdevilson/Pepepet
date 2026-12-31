"""Download model sources only at build time. No network code in the analyzer."""
import hashlib, subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1] / 'Build/vision'
releases = {
    'rf': ('Roboflow/rf-detr-seg-nano','472badbc863609789ce1f69311244c670bdfd2b9','769bf8c0d180f3a4d0dc7fedfbfe561023d1b00754e669b6aac16d713b8c4050'),
    'tiny': ('wkcn/TinyCLIP-ViT-8M-16-Text-3M-YFCC15M','a2a8c6eaa2549ad66eb7c31b85022bf58273a26c','9339ee3d736344d0ddcaa6c03edc9f89688f08caaea5401220885233da726fcc'),
    'depth': ('depth-anything/Depth-Anything-V2-Small-hf','5426e4f0f36572d16453bbda7a8389317b1bef99','3152477ce0d8d6978d76b995120de97cb5b928701fd0f817769f59e249a16b70')
}
def fetch(url,path):
    temp=path.with_suffix('.part')
    subprocess.run(['curl','-fLsS','--retry','2',url,'-o',str(temp)],check=True)
    temp.replace(path)

if __name__=='__main__':
    for d,(repo,rev,sha) in releases.items():
        folder=root/d
        folder.mkdir(parents=True,exist_ok=True)
        files=['config.json','preprocessor_config.json','README.md','model.safetensors']
        if d=='tiny': files.insert(0,'tokenizer.json')
        for f in files:
            path=folder/f
            if not path.exists():fetch(f'https://huggingface.co/{repo}/resolve/{rev}/{f}',path)
        with (folder/'model.safetensors').open('rb') as weights:
            if hashlib.file_digest(weights,'sha256').hexdigest()!=sha: raise ValueError(d)
        print(d,'verified',flush=True)
