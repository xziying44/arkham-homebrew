"""First-season special frames for The Midwinter Gala (story cards & faction encounter assets)."""

STORY_VARIANTS = ('guardian', 'seeker', 'rogue', 'mystic', 'survivor')

_FACTION_TO_SLUG = {
    '守护者': 'guardian',
    '守卫者': 'guardian',
    '探求者': 'seeker',
    '流浪者': 'rogue',
    '潜修者': 'mystic',
    '生存者': 'survivor',
}

# Measured from the native 80x80 asset-card-encounter.png medallion at (695, 50).
STORY_ASSET_ENCOUNTER_SLOT = {'center': (695, 47), 'default_size': (46, 46)}


def story_variant(data):
    """Return the faction slug for a Season 1 story card, or None for default/Season 2."""
    style = data.get('s1_variant')
    if (data.get('type') == '故事卡' and str(data.get('art_version', '1.0')) == '1.0'
            and style in STORY_VARIANTS):
        return style
    return None


def faction_asset_header(data):
    """Return header slug for a Season 1 faction story/encounter asset."""
    if (data.get('type') == '支援卡' and str(data.get('art_version', '1.0')) == '1.0'
            and not data.get('use_external_image')
            and (data.get('s1_variant') == 'story_asset' or data.get('encounter_group'))):
        return _FACTION_TO_SLUG.get(data.get('class'))
    return None
