"""Prepare one uploaded card entirely in memory. Saving requires explicit editor confirmation."""
from bin.core_print import PORTRAITS, portrait_layout
from .art import materials, native_detail, restore
from .card_import import make_card, text_source, print_profiles, _catalog_text
from .recognition import KINDS, FACTIONS, LANGUAGES, by_title, layout, nearest, read_image, recognize
from .service import _encode, _url, available


def import_face(root, records, raw, options):
    image = read_image(raw)
    lang, target = options.get('language', 'en'), options.get('target', 'zh')
    if lang not in LANGUAGES or target not in ('zh', 'en', 'zh-CHT', 'pl', 'ja', 'ru'):
        raise ValueError('不支持的语言')
    code = options.get('code', '')
    if code and code != 'ocr' and code not in records:
        raise ValueError('该编号不在可用卡库中，请核对编号或选择仅 OCR')
    method = 'manual' if code else 'image'
    match, neighbor = nearest(root, image, records)
    if not code:
        code = match
    record = records.get(code)
    guess = layout(records[neighbor]) if neighbor else {}
    default = layout(record) if record else guess
    kind = options.get('kind') or default.get('kind') or ('investigator' if image.width > image.height else 'asset')
    if kind not in KINDS:
        raise ValueError('不支持的卡型')
    ocr = {'language': lang}
    if not record or text_source(record, ocr, target) != 'catalog':
        ocr = recognize(root, image, kind, lang, options.get('season') or default.get('season'))
        if not code:
            code = by_title(ocr['name'], records)
            record = records.get(code)
            if record:
                method = 'title'
                default = layout(record)
                kind = options.get('kind') or default['kind']
                if text_source(record, ocr, target) != 'catalog':
                    ocr = recognize(root, image, kind, lang, options.get('season') or default.get('season'))
    faction = options.get('faction') or default.get('faction', 'neutral')
    season = options.get('season') or default.get('season', '2.0')
    if faction not in FACTIONS or season not in ('1.0', '2.0'):
        raise ValueError('卡图版本或职阶无效')
    if kind == 'investigator' and faction in ('weakness', 'mythos', 'multiclass'):
        raise ValueError('请为调查员选择单一职阶')
    if (kind == 'investigator') != (image.width > image.height):
        raise ValueError('卡型与图片方向不符，调查员应为横向，其他卡牌应为竖向')
    card = make_card(record, ocr, target, kind, faction)
    card['art_version'] = season
    card['back']['art_version'] = season
    metadata = dict(record or {}, type_code=kind, faction_code=faction, art_version=season,
                    code=code if record else 'OCR', real_name=card.get('name') or '未命名卡牌')
    if faction != 'multiclass':
        metadata.pop('faction2_code', None)
        metadata.pop('faction3_code', None)
    if faction != 'weakness':
        metadata.pop('subtype_code', None)
    if season == '1.0':
        metadata.pop('pack_code', None)
    art, mask, frame, prompt = materials(metadata, image, imported=True)
    model = ''
    if options.get('restore', '1') == '1' and available(root / 'localizer'):
        detail = native_detail(image, frame, kind)
        tone = metadata.get('pack_code') == 'core_2026' and lang == 'en' and target == 'zh'
        stats = print_profiles().get(code, {}).get('colour') if tone else None
        small = min(image.size) < 600
        art = restore(root / 'localizer', art, mask, detail=detail, print_tone=tone,
                      target_stats=stats, small=small)
        model = 'LaMa · 原画细节保留 2×' if tone and not small else 'LaMa + Real-ESRGAN · 2×'
    if code in PORTRAITS and kind == 'investigator' and (season == '2.0' or code.startswith('98')):
        card['back']['picture_layout'] = portrait_layout(code, *art.size)
    card['picture_base64'] = _url(_encode(art, 'WEBP'), 'webp')
    # The translation dialog must not submit fields already supplied by the catalog.
    candidates = {'name':'name', 'subname':'subtitle', 'text':'body', 'flavor':'flavor', 'traits':'traits'}
    missing = [field for key,field in candidates.items()
               if card.get(field) and not _catalog_text(record or {}, key, target)]
    origin = text_source(record, ocr, target)
    if missing and origin == 'catalog' and lang != target:
        origin = 'mixed'
    return dict(card=card, translationFields=missing, mask=_url(_encode(mask)), prompt=prompt, model=model,
                kind=kind, faction=faction, season=season, code=code if record else '',
                method=method if record else 'ocr', textSource=origin)
