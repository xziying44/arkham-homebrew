"""Install verified local CPU model files in the application's config directory."""
import argparse
import hashlib
from pathlib import Path
from tempfile import NamedTemporaryFile

import requests

from localizer.art import MODELS

SOURCES = {
    'lama': 'https://huggingface.co/sapienkit/LaMa-ONNX/resolve/main/lama_fp32.onnx',
    'sr': 'https://huggingface.co/Heliosoph/realesrgan-onnx/resolve/main/realesr-general-x4v3.onnx',
}


OCR_MODELS = {
    'jpn': '1f5de9236d2e85f5fdf4b3c500f2d4926f8d9449f28f5394472d9e8d83b91b4d',
    'rus': 'e16e5e036cce1d9ec2b00063cf8b54472625b9e14d893a169e2b0dedeb4df225',
    'chi_sim': 'a5fcb6f0db1e1d6d8522f39db4e848f05984669172e584e8d76b6b3141e1f730',
    'chi_tra': '529c5b5797d64b126065cd55f2bb4c7fd7b15790798091b1ff259941a829330b',
    'deu': '19d219bbb6672c869d20a9636c6816a81eb9a71796cb93ebe0cb1530e2cdb22d',
    'eng': '7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2',
    'fra': 'ced037562e8c80c13122dece28dd477d399af80911a28791a66a63ac1e3445ca',
    'ita': 'b8f89e1e785118dac4d51ae042c029a64edb5c3ee42ef73027a6d412748d8827',
    'pol': 'c4476cdbc0e33d898d32345122b7be1cbf85ace15f920f06c7714756e1ef79b2',
    'spa': '6f2e04d02774a18f01bed44b1111f2cd7f3ba7ac9dc4373cd3f898a40ea6b464',
}


def install(root):
    target = root / 'localizer'
    target.mkdir(parents=True, exist_ok=True)
    (target / 'tessdata').mkdir(exist_ok=True)
    files = [(target / (name + '.onnx'), url, MODELS[name]) for name, url in SOURCES.items()]
    files.extend((target / 'tessdata' / (name + '.traineddata'),
                  f'https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/{name}.traineddata',
                  digest) for name, digest in OCR_MODELS.items())
    for model, url, checksum in files:
        if model.is_file():
            with model.open('rb') as existing:
                if hashlib.file_digest(existing, 'sha256').hexdigest() == checksum:
                    continue
        with NamedTemporaryFile(dir=target, delete=False) as f:
            path = Path(f.name)
            try:
                digest = hashlib.sha256()
                with requests.get(url, stream=True, timeout=(10, 90)) as response:
                    response.raise_for_status()
                    for chunk in response.iter_content(chunk_size=2**20):
                        f.write(chunk)
                        digest.update(chunk)
                f.close()
                if digest.hexdigest() != checksum:
                    raise ValueError(f'校验未通过 {model.name}')
                path.chmod(0o644)
                path.replace(model)
                print(model)
            finally:
                path.unlink(missing_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=Path, default=Path('data'))
    install(parser.parse_args().config)
