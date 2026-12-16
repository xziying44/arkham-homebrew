"""Compile the cost dial's vector drawing for the desktop/Android card renderer.

Run python -m bin.build_dreaming_cost after changing dreaming-cost.svg.
The frame and pips are separate so all levels use the same artwork.
"""
from pathlib import Path
from xml.etree import ElementTree as ET

from resvg_py import svg_to_bytes

ROOT = Path(__file__).resolve().parents[1]
SVG = 'http://www.w3.org/2000/svg'


def build():
    ET.register_namespace('', SVG)
    source = ET.parse(ROOT / 'arkham-app/src/assets/dreaming-cost.svg').getroot()
    for name, layer, box in (
        ('cost', 'orb', (6, 6, 46, 46)),
        ('mount', 'mount', (0, 41, 58, 23)),
        ('pip', 'unlit', (-3, -3, 6, 6)),
        ('pip-lit', 'lit', (-3, -3, 6, 6)),
    ):
        _, _, width, height = box
        root = ET.Element(f'{{{SVG}}}svg', viewBox=' '.join(map(str, box)),
                          width=str(width * 6), height=str(height * 6))
        root.append(source.find(f'{{{SVG}}}defs'))
        if layer in ('lit', 'unlit'):
            ET.SubElement(root, f'{{{SVG}}}use', href='#' + layer)
        else:
            element = source.find(f"./*[@id='{layer}']")
            element.attrib.pop('display', None)
            root.append(element)
        data = svg_to_bytes(svg_string=ET.tostring(root, encoding='unicode'), skip_system_fonts=True)
        (ROOT / 'images' / f'dreaming-{name}.png').write_bytes(data)


if __name__ == '__main__':
    build()
