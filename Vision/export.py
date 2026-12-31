"""Convert the pinned RF-DETR checkpoint to an offline, fixed-resolution ONNX graph."""
from pathlib import Path
import hashlib
import os
import numpy as np

os.environ["HF_HUB_OFFLINE"] = "1"
import torch
from transformers import RfDetrForInstanceSegmentation
import onnxruntime as ort

root = Path(__file__).resolve().parents[1] / "Build/vision"
checkpoint = root / "rf"
destination = root / "nano.onnx"
digest = hashlib.file_digest((checkpoint / "model.safetensors").open("rb"), "sha256").hexdigest()
assert digest == "769bf8c0d180f3a4d0dc7fedfbfe561023d1b00754e669b6aac16d713b8c4050"

class Masks(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.net = RfDetrForInstanceSegmentation.from_pretrained(
            checkpoint, local_files_only=True, attn_implementation="eager")
    def forward(self, image):
        result = self.net(pixel_values=image)
        return result.logits.sigmoid(), result.pred_masks

torch.set_num_threads(4)
torch.manual_seed(5)
net = Masks().eval()
image = torch.randn(1, 3, 312, 312)
with torch.no_grad():
    expected = net(image)
    print([t.shape for t in expected], flush=True)
    # The positional grid depends only on input size. Freeze it instead of tracing
    # PyTorch's antialiased bicubic resize (unsupported by the legacy exporter).
    block = next(m for m in net.modules() if hasattr(m, "interpolate_pos_encoding"))
    grid = block.interpolate_pos_encoding(block.position_embeddings, 312, 312)
    block.register_buffer("fixed_grid", grid.detach().clone())
    original = block.interpolate_pos_encoding
    block.interpolate_pos_encoding = lambda *_: block.fixed_grid
    torch.onnx.export(net, image, str(destination), opset_version=18, dynamo=False,
                      input_names=["image"], output_names=["scores","masks"])
session = ort.InferenceSession(str(destination), providers=["CPUExecutionProvider"])
actual = session.run(None, {"image": image.numpy()})
# A numerical check independent of the traced input.
with torch.no_grad():
    block.interpolate_pos_encoding = original
    image = torch.randn_like(image)
    expected = net(image)
    actual = session.run(None, {"image": image.numpy()})
    for tensor, array in zip(expected, actual):
        print("mean absolute error", np.abs(tensor.numpy()-array).mean())
        np.testing.assert_allclose(tensor.numpy(), array, atol=.005, rtol=.005)
