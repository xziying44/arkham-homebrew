from .core_batch import DATA, SCANS, predict, finish
from .rebuild_catalog import read_catalog, simplified
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

from .seasons import PACKS
OUT = DATA / 'investigator-2026'
FOLDER = '第二季调查员扩展-全卡重制'


def records():
    return {k: dict(r, art_version='2.0') for k, r in simplified(read_catalog()).items()
            if r.get('pack_code') in PACKS}


def extract(item):
    code, row = item
    predict((code, row, SCANS, OUT/'cache'))
    return finish((code, row, SCANS, OUT))


def extract_all():
    for name in ('cache', 'art'):
        (OUT/name).mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(3, mp_context=get_context('spawn')) as pool:
        jobs = {k:pool.submit(extract, (k, row)) for k, row in records().items()}
        errors = []
        for k, job in jobs.items():
            try:
                print(k, job.result()[0], flush=True)
            except Exception as e:
                print('FAILED', k, repr(e), flush=True)
                errors.append(k)
        if errors:
            raise ValueError(errors)


if __name__ == '__main__':
    extract_all()
