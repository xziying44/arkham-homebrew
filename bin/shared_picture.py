"""Resolve a shared illustration without modifying the editor's saved reverse."""
from copy import deepcopy


def inherit_picture(front, back):
    # An investigator portrait has its own crop on the dossier side.
    same_frame = front.get('type') == back.get('type')
    for key in ('picture_path', 'picture_base64'):
        if front.get(key):
            back[key] = front[key]
        else:
            back.pop(key, None)
    if same_frame:
        for key in ('picture_layout', 'image_mode'):
            if key in front:
                back[key] = deepcopy(front[key])
            else:
                back.pop(key, None)
    elif front.get('picture_layout') and not back.get('picture_layout'):
        back['picture_layout'] = deepcopy(front['picture_layout'])
    if not back.get('image_filter'):
        back['image_filter'] = 'normal' if same_frame else 'grayscale'
