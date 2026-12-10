"""Xếp loại ảnh tại chỗ bằng CLIP ViT-B/32 (ONNX, chạy CPU). Hình không rời máy."""
import os
import time

import numpy as np

KHO = "Xenova/clip-vit-base-patch32"
NHAN = {
    "mat_dat": "a photo of the ground, floor or shoes, camera pointing down",
    "phong_canh": "a photo of a landscape or scenery",
    "co_nguoi": "a photo of people",
    "tre_con": "a photo of a child playing",
    "mon_an": "a photo of food on a table",
    "trong_xe": "a photo taken inside a car",
    "trong_nha": "a photo of a room inside a house",
}


def nap(tep_mo_hinh="onnx/model_quantized.onnx"):
    import onnxruntime as ort
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer
    t = time.time()
    mh = hf_hub_download(KHO, tep_mo_hinh)
    tk = Tokenizer.from_file(hf_hub_download(KHO, "tokenizer.json"))
    tai = time.time() - t
    phien = ort.InferenceSession(mh, providers=["CPUExecutionProvider"])
    ids = np.full((len(NHAN), 77), 49407, dtype=np.int64)
    mat_na = np.zeros((len(NHAN), 77), dtype=np.int64)
    for i, cau in enumerate(NHAN.values()):
        m = tk.encode(cau).ids[:77]
        ids[i, :len(m)] = m
        mat_na[i, :len(m)] = 1
    return {"phien": phien, "ids": ids, "mat_na": mat_na, "tai": tai, "mb": os.path.getsize(mh) / 1e6}


def chuan_bi(anh):
    """Ảnh PIL -> mảng 3x224x224 theo chuẩn CLIP."""
    from PIL import Image
    anh = anh.convert("RGB")
    r, c = anh.size
    ti = 224 / min(r, c)
    anh = anh.resize((max(224, round(r * ti)), max(224, round(c * ti))), Image.BICUBIC)
    r, c = anh.size
    x, y = (r - 224) // 2, (c - 224) // 2
    a = np.asarray(anh.crop((x, y, x + 224, y + 224)), dtype=np.float32) / 255
    a = (a - [0.48145466, 0.4578275, 0.40821073]) / [0.26862954, 0.26130258, 0.27577711]
    return a.transpose(2, 0, 1).astype(np.float32)


def xep_loai(mo, ds_anh):
    """Trả về [(nhãn, độ chắc)] cho từng ảnh."""
    kq = []
    ten = list(NHAN)
    vao = {i.name for i in mo["phien"].get_inputs()}
    for anh in ds_anh:
        d = {"input_ids": mo["ids"], "pixel_values": chuan_bi(anh)[None]}
        if "attention_mask" in vao:
            d["attention_mask"] = mo["mat_na"]
        diem = mo["phien"].run(["logits_per_image"], d)[0][0]
        p = np.exp(diem - diem.max())
        p /= p.sum()
        kq.append((ten[int(p.argmax())], float(p.max())))
    return kq
