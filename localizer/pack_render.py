"""Full-pack rebuilds are independent of the missing-scan inventory."""
import json
from pathlib import Path
import re
import sys
from bin.workspace_manager import WorkspaceManager
from . import deck_batch as decks
from . import rougarou_art as wolf
from .core_cards import prepare
from .core_render import render_card, save_png
from .card_import import bind_signatures
from .rebuild_cards import link, install, icon_table


def reference(key, scans):
    return key != '60382' and (scans/'zh/cards'/(key+'.avif')).exists()


def render(werewolf, selected=()):
    batch = wolf if werewolf else decks
    output = batch.OUT
    work = output/'workspace'
    for sub in ('workspace', 'cache', 'default', 'render'):
        (output/sub).mkdir(exist_ok=True, parents=True)
    if werewolf:
        from .rougarou import prepare_deck, make_rougarou
        rows = prepare_deck()
        cards = {k: make_rougarou(r, rows) for k,r in rows.items()}
    else:
        rows = decks.records()
        cards,_ = prepare(rows)
    footers = icon_table('footer')
    groups = icon_table('encounter')
    paths = {}
    for k, card in cards.items():
        row = rows[k]
        pack = row['pack_code']
        if werewolf:
            group = row['encounter_code']
            install(work/'encounter_groups'/f'official-encounter-{group}.svg', groups[group]['svg'])
            sub = groups[group]['name']
        else:
            sub = row['pack_name']
        folder = Path(batch.FOLDER)/sub
        title = re.sub(r'<[^>]*>|[*/\\?:"<>|]', '', card['name'])
        paths[k] = (folder/f'{k}-{title}.card').as_posix()
        card['quantity'] = row['quantity']
        svg = (Path(batch.FOLDER) if werewolf else folder)/(pack+'.svg')
        install(work/svg, footers[pack]['svg'])
        for side in [card,card['back']] if row.get('double_sided') else [card]:
            side['footer_icon_path'] = svg.as_posix()
    bind_signatures(cards, paths)
    wm = WorkspaceManager(str(work))
    for k,card in cards.items():
        row = rows[k]
        if selected and k not in selected and row['pack_code'] not in selected:
            continue
        path = work/paths[k]
        folder = path.parent
        folder.mkdir(parents=True, exist_ok=True)
        art_dir = (folder/'插画').relative_to(work)
        for back in ([False,True] if row.get('double_sided') else [False]):
            if row['type_code']=='scenario' or (back and row['type_code'] in ('act','agenda')):
                continue
            key = wolf.BACKS.get(k,k) if back and werewolf else k
            art = art_dir/(key+'.png')
            link(output/'art'/art.name,work/art)
            (card['back'] if back else card)['picture_path'] = art.as_posix()
        if werewolf:
            path.write_text(json.dumps(card,ensure_ascii=False,indent=2))
            pair = wm.generate_double_sided_card_image(json.loads(path.read_text()))
            for back in ([False,True] if row.get('double_sided') else [False]):
                face = k+('b' if back else '')
                rendered = pair['back' if back else 'front']
                save_png(rendered,output/'render'/(face+'.png'))
                (output/'cache'/(face+'.glyphs')).write_text(json.dumps(
                    rendered.get_text_layer_metadata() or [],ensure_ascii=False,default=str))
        else:
            render_card(wm,k,card,row,path,output,decks.SCANS,art_folder=art_dir.as_posix(),use_scan=reference)
        for face in ([k,k+'b'] if row.get('double_sided') else [k]):
            link(output/'render'/(face+'.png'),folder/'卡面'/(face+'.png'))
        print('RENDER',k,flush=True)


if __name__ == '__main__':
    render({'cotr':True,'decks':False}[sys.argv[1]], sys.argv[2:])
