"""Export TinyCLIP with a fixed scene vocabulary plus Depth Anything V2 Small."""
import json, os, sys
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1'
import numpy as np
import torch
import torch.nn.functional as F
import onnxruntime as ort
from transformers import CLIPModel, CLIPTokenizer, AutoModelForDepthEstimation
from models import root

scenes = {
    'Гостиная':'a living room with a sofa', 'Спальня':'a bedroom', 'Кухня':'a kitchen',
    'Рабочее место':'an office with a computer desk', 'Спортзал':'a gym with exercise equipment',
    'Пляж':'a sandy beach by the sea', 'Горы':'a mountain landscape', 'Лес':'a forest',
    'Зима':'a snowy winter landscape', 'Под водой':'an underwater scene with fish',
    'Космос':'outer space with stars and planets', 'Город':'a city skyline',
    'Пейзаж':'a countryside landscape', 'Животные':'a pet animal', 'Портрет':'a portrait of a person',
    'Иллюстрация':'a cartoon or anime drawing', 'Абстракция':'an abstract background with colorful shapes'
}
class Scene(torch.nn.Module):
    def __init__(self):
        super().__init__()
        clip=CLIPModel.from_pretrained(root/'tiny',attn_implementation='eager',local_files_only=True).eval()
        tok=CLIPTokenizer.from_pretrained(root/'tiny',local_files_only=True)
        objects=json.loads((Path(__file__).parent/'objects.json').read_text())
        words=list(scenes.values())+[o['prompt'] for o in objects]+['abstract pattern','plain background','blank wall','indoor room','empty space','a landscape']
        texts=[prefix+x for x in words for prefix in ('a photo of ','a picture of ','')]
        batch=tok(texts,padding=True,return_tensors='pt')
        text=clip.text_model(**batch).pooler_output
        vectors=F.normalize(clip.text_projection(text)).view(len(words),3,-1).mean(1)
        self.register_buffer('bank',F.normalize(vectors).T*clip.logit_scale.exp().detach())
        self.vision=clip.vision_model
        self.projection=clip.visual_projection
    def forward(self,image):
        return F.normalize(self.projection(self.vision(image).pooler_output)) @ self.bank

class Depth(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.net=AutoModelForDepthEstimation.from_pretrained(root/'depth',attn_implementation='eager',local_files_only=True)
    def forward(self,image):
        return self.net(image).predicted_depth

def export(module,name,n):
    path=root/(name+'.onnx')
    module.eval()
    x=torch.randn(1,3,n,n)
    torch.onnx.export(module,x,str(path),opset_version=18,dynamo=False,input_names=['image'],output_names=['result'])
    ss=ort.InferenceSession(str(path),providers=['CPUExecutionProvider'])
    x=torch.randn_like(x)
    got=ss.run(None,{'image':x.numpy()})[0]
    goal=module(x).numpy()
    print(name,'mean absolute error',np.abs(got-goal).mean(),flush=True)
    np.testing.assert_allclose(got,goal,atol=.005,rtol=.005)

torch.set_num_threads(4)
torch.manual_seed(5)
with torch.no_grad():
    export(Scene(),'scene',224)
    (root/'scenes.json').write_text(json.dumps(list(scenes),ensure_ascii=False))
    if '--only-scene' not in sys.argv:export(Depth(),'depth',392)
