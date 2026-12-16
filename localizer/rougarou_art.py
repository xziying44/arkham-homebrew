"""Use the larger Chinese scan only for the art window, never its lettering."""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from .core_batch import DATA, SCANS
from .rebuild_art import restore_one
from .rebuild_catalog import simplified, read_catalog

OUT = DATA / 'rougarou'
FOLDER = '狼人诅咒-POD重制'


BACKS = {f'810{n:02}': f'810{base:02}b' for base in (8, 11, 14, 17) for n in (base, base+1)}


def run(backs_only=False):
    for name in ('cache', 'art'):
        (OUT/name).mkdir(parents=True, exist_ok=True)
    deck = simplified(read_catalog())
    # Four districts each have a shared, distinct unrevealed illustration.
    with ProcessPoolExecutor(2, mp_context=get_context('spawn')) as pool:
        keys = sorted(set(BACKS.values()))
        if not backs_only:
            keys += [k for k,r in deck.items() if r.get('pack_code') == 'cotr' and r['type_code'] != 'scenario']
        jobs = [pool.submit(restore_one, (k, deck[k.rstrip('b')], dict(face=k, en=k, back=k.endswith('b'))),
                            output=OUT, scans=SCANS/'zh/cards')
                for k in keys]
        for job in jobs:
            print(*job.result(), flush=True)


if __name__ == '__main__':
    run()
