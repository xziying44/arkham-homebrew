"""
卡牌自动编号模块

负责为内容包中的卡牌自动分配编号，包括：
1. 卡牌分组（无遭遇组/各遭遇组）
2. 卡牌排序（遭遇组排序 + 类型排序）
3. 遭遇组编号计算
4. 卡牌序号计算
"""

import os
import subprocess
import sys
from datetime import datetime
from typing import List, Dict, Any


# 卡牌类型排序优先级
CARD_TYPE_ORDER = {
    '调查员': 0,
    '支援卡': 1,
    '事件卡': 2,
    '技能卡': 3,
    '冒险参考卡': 4,
    '场景卡': 5,
    '密谋卡': 6,
    '地点卡': 7,
    '敌人卡': 8,
    '诡计卡': 9,
    '故事卡': 10,
}

DEFAULT_SORT = ('class', 'type', 'level')
SORT_FIELDS = {'class', 'type', 'created', 'level', 'name'}


def parse_sort(options):
    """未配置时按职阶、类型、等级排序，保留包内相同键的原始次序。"""
    if options is None:
        options = {}
    if not isinstance(options, dict):
        raise ValueError('无效的排序配置')
    keys = options.get('keys', list(DEFAULT_SORT))
    if (not isinstance(keys, list) or not keys or
            any(not isinstance(k, str) or k not in SORT_FIELDS for k in keys) or
            len(set(keys)) != len(keys)):
        raise ValueError('排序条件不能为空、重复或包含未知字段')
    descending = options.get('newest_first', False)
    linked = options.get('keep_related', True)
    if not isinstance(descending, bool) or not isinstance(linked, bool):
        raise ValueError('排序选项格式不正确')
    return keys, descending, linked


def file_birth_times(paths):
    """返回文件系统创建时间。Linux ctime 是元数据变更时间，不能用作创建时间。"""
    times = {}
    if sys.platform.startswith('linux'):
        # Python 在 Linux 上没有 st_birthtime，批量调用 GNU stat 读取 statx btime。
        for i in range(0, len(paths), 128):
            batch = paths[i:i + 128]
            try:
                result = subprocess.run(
                    ['stat', '-c', '%.9W', '--', *batch], capture_output=True, text=True,
                    timeout=5, env={**os.environ, 'LC_ALL': 'C'}, check=True)
                for path, value in zip(batch, result.stdout.splitlines()):
                    timestamp = float(value)
                    if timestamp > 0:
                        times[path] = timestamp
            except (OSError, ValueError, subprocess.SubprocessError):
                continue
    else:
        for path in paths:
            try:
                info = os.stat(path)
                stamp = getattr(info, 'st_birthtime', None)
                if stamp is None and os.name == 'nt':
                    stamp = info.st_ctime
                if stamp:
                    times[path] = stamp
            except OSError:
                continue
    return times


def stored_creation_time(value):
    """无文件创建时间时兼容旧卡的 ISO 日期和秒、毫秒时间戳。"""
    try:
        text = str(value).strip()
        if text.replace('.', '', 1).isdigit():
            seconds = float(text)
            if 0 < seconds < 1e14:
                return seconds / 1000 if seconds >= 1e11 else seconds
            return None
        return datetime.fromisoformat(text.replace('Z', '+00:00')).timestamp()
    except (ValueError, OverflowError, OSError):
        return None


PLAYER_CLASS_ORDER = {
    '守护者': 0, '守卫者': 0,
    '探求者': 1,
    '潜修者': 2,
    '流浪者': 3,
    '生存者': 4, '求生者': 4,
    '多职阶': 1000,
    '中立': 11,
    '弱点': 12,
}


def normalize_card_path(path: str) -> str:
    """统一卡牌相对路径格式，便于跨平台匹配。"""
    if not isinstance(path, str):
        return ''
    normalized = path.replace('\\', '/').strip()
    while normalized.startswith('./'):
        normalized = normalized[2:]
    return normalized


def normalize_card_type_for_sort(card_type: str) -> str:
    """将大画卡类型归一化为基础类型后再参与排序。"""
    if not isinstance(card_type, str):
        return ''
    if card_type.startswith('大画-'):
        return card_type[3:]
    return card_type


def get_card_type_priority(card_type: str) -> int:
    """
    获取卡牌类型的排序优先级

    Args:
        card_type: 卡牌类型

    Returns:
        int: 优先级数字，越小越靠前
    """
    normalized_type = normalize_card_type_for_sort(card_type)
    return CARD_TYPE_ORDER.get(normalized_type, 999)  # 其他类型排在最后


def get_player_class_priority(card_class: str) -> int:
    """获取玩家卡职阶优先级。"""
    return PLAYER_CLASS_ORDER.get(card_class, 999)


def get_card_level_for_sort(card: Dict[str, Any]) -> int:
    """用于排序的等级值，未知或无等级统一排在最后。"""
    level = card.get('level', -1)
    if isinstance(level, bool):
        return 999
    if isinstance(level, int):
        return level if level >= 0 else 999
    if isinstance(level, str):
        try:
            parsed = int(level)
            return parsed if parsed >= 0 else 999
        except ValueError:
            return 999
    return 999


def extract_card_reference_values(card: Dict[str, Any]) -> List[str]:
    """提取可用于建立卡牌关联的稳定标识。"""
    values = []

    filename = normalize_card_path(card.get('filename', ''))
    if filename:
        values.append(filename)

    tts_config = card.get('tts_config') or {}
    if isinstance(tts_config, dict):
        script_id = tts_config.get('script_id')
        if isinstance(script_id, str) and script_id:
            values.append(script_id)

    for key in ('id', 'code'):
        value = card.get(key)
        if isinstance(value, str) and value:
            values.append(value)

    result = []
    seen = set()
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def build_card_reference_map(cards: List[Dict[str, Any]]) -> Dict[str, str]:
    """建立各种稳定标识到文件名的映射。"""
    reference_map = {}

    for card in cards:
        filename = normalize_card_path(card.get('filename', ''))
        if not filename:
            continue
        for value in extract_card_reference_values(card):
            reference_map[value] = filename
            normalized_value = normalize_card_path(value)
            if normalized_value:
                reference_map[normalized_value] = filename

    return reference_map


def resolve_related_card_filename(reference: Any, reference_map: Dict[str, str]) -> str:
    """将路径或稳定标识解析为对应卡牌文件名。"""
    if not isinstance(reference, str) or not reference:
        return ''

    normalized_reference = normalize_card_path(reference)
    if normalized_reference in reference_map:
        return reference_map[normalized_reference]
    if reference in reference_map:
        return reference_map[reference]
    return ''


def build_player_card_relations(cards: List[Dict[str, Any]]) -> tuple[Dict[str, str], Dict[str, str], Dict[str, int]]:
    """构建签名卡和 Bonded 卡的父子关系。"""
    reference_map = build_card_reference_map(cards)
    investigators = {normalize_card_path(c.get('filename')) for c in cards if c.get('type') == '调查员'}
    signature_parent_map: Dict[str, str] = {}
    child_relation_map: Dict[str, str] = {}
    child_order_map: Dict[str, int] = {}

    # 共用签名卡优先归属普通调查员，避免平行调查员重复带入同一张卡。
    for card in sorted(cards, key=lambda c: bool(c.get('duplicate_of'))):
        filename = normalize_card_path(card.get('filename', ''))
        if not filename or card.get('type') != '调查员':
            continue

        tts_config = card.get('tts_config') or {}
        signatures = tts_config.get('signatures') if isinstance(tts_config, dict) else None
        if not isinstance(signatures, list):
            continue

        for index, item in enumerate(signatures):
            if not isinstance(item, dict):
                continue
            child_filename = resolve_related_card_filename(item.get('path'), reference_map)
            if not child_filename or child_filename in investigators or child_filename in signature_parent_map:
                continue
            signature_parent_map[child_filename] = filename
            child_relation_map[child_filename] = 'signature'
            child_order_map[child_filename] = index

    parent_map = dict(signature_parent_map)

    bonded_reference_keys = (
        'bonded_to',
        'bonded_parent',
        'bonded_parent_id',
        'bonded_parent_path',
    )
    for card in cards:
        child_filename = normalize_card_path(card.get('filename', ''))
        if not child_filename or child_filename in parent_map or card.get('type') == '调查员':
            continue

        base = resolve_related_card_filename(card.get('signature_base'), reference_map)
        if base and base != child_filename:
            parent_map[child_filename] = base
            child_relation_map[child_filename] = 'variant'
            child_order_map[child_filename] = 0
            continue

        for key in bonded_reference_keys:
            parent_reference = card.get(key)
            parent_filename = resolve_related_card_filename(parent_reference, reference_map)
            if parent_filename and parent_filename != child_filename:
                parent_map[child_filename] = parent_filename
                child_relation_map[child_filename] = 'bonded'
                child_order_map[child_filename] = 0
                break

    return parent_map, child_relation_map, child_order_map


def sort_cards_in_group(cards, sort_options=None, group_rank=None):
    """仅将用户指定的排序条件用于主卡。关联卡按主卡位置整体移动。"""
    keys, newest_first, keep_related = parse_sort(sort_options)

    def sort_key(card):
        stamp = card.get('file_created')
        values = {
            'class': get_player_class_priority(card.get('class')),
            'type': get_card_type_priority(card.get('type')),
            'level': get_card_level_for_sort(card),
            'name': str(card.get('name') or '').casefold(),
            'created': (stamp is None, (-1 if newest_first else 1) * (stamp or 0)),
        }
        return tuple(values[k] for k in keys)

    def root_key(card):
        # 调查员优先级高于职阶、遭遇组和全部可选排序条件。
        if card.get('type') == '调查员':
            return (0, 0, sort_key(card))
        return (1, group_rank(card) if group_rank else 0, sort_key(card))

    ordered = sorted(cards, key=root_key)
    parents, relations, child_order = build_player_card_relations(cards)
    if not keep_related:
        parents = {child: parent for child, parent in parents.items() if relations[child] != 'bonded'}
    by_path = {normalize_card_path(c['filename']): c for c in cards}
    children = {}
    for child, parent in parents.items():
        children.setdefault(parent, []).append(child)

    def child_key(path):
        card = by_path[path]
        return (relations[path] == 'bonded', get_card_type_priority(card.get('type')),
                child_order[path], sort_key(card))

    # 检测循环绑定，避免排序时漏掉整组卡牌。
    result = []
    seen = set()
    for card in ordered:
        root = normalize_card_path(card['filename'])
        if root in parents:
            continue
        stack = [root]
        while stack:
            path = stack.pop()
            if path in seen:
                raise ValueError(f'卡牌路径重复：{path}')
            seen.add(path)
            result.append(by_path[path])
            stack.extend(sorted(children.get(path, []), key=child_key, reverse=True))
    if len(result) != len(cards):
        raise ValueError('存在循环绑定或重复路径，请检查签名卡和关联卡')
    return result


def group_cards_by_encounter(cards: List[Dict[str, Any]], encounter_sets: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """
    将卡牌按遭遇组分组

    Args:
        cards: 卡牌列表，每张卡牌应包含 filename 和 encounter_group 等字段
        encounter_sets: 遭遇组列表，包含 name 和 order 字段

    Returns:
        Dict: {遭遇组名称: [卡牌列表]}，包含特殊键 '_no_encounter' 表示无遭遇组卡牌
    """
    groups = {'_no_encounter': []}

    # 初始化所有遭遇组
    for encounter_set in encounter_sets:
        groups[encounter_set['name']] = []

    # 分组卡牌
    for card in cards:
        encounter_group = card.get('encounter_group')
        if not encounter_group or encounter_group not in groups:
            groups['_no_encounter'].append(card)
        else:
            groups[encounter_group].append(card)

    return groups


def sort_encounter_groups(encounter_sets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    对遭遇组按 order 字段排序

    Args:
        encounter_sets: 遭遇组列表

    Returns:
        List: 排序后的遭遇组列表
    """
    return sorted(encounter_sets, key=lambda es: es.get('order', 0))


def calculate_encounter_group_number(cards: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    为一个遭遇组中的卡牌计算遭遇组编号

    Args:
        cards: 已排序的卡牌列表

    Returns:
        List: 添加了 encounter_group_number 字段的卡牌列表
    """
    # 计算总数量
    total_quantity = sum(card.get('quantity', 1) for card in cards)

    # 当前位置
    current_position = 0

    result = []
    for card in cards:
        quantity = card.get('quantity', 1)
        card_copy = card.copy()

        if quantity == 1:
            # 数量为1，只显示位置
            card_copy['encounter_group_number'] = f"{current_position + 1}/{total_quantity}"
        else:
            # 数量大于1，显示范围
            start = current_position + 1
            end = current_position + quantity
            card_copy['encounter_group_number'] = f"{start}-{end}/{total_quantity}"

        current_position += quantity
        result.append(card_copy)

    return result


def assign_card_numbers(cards: List[Dict[str, Any]], start_number: int = 1) -> List[Dict[str, Any]]:
    """
    为卡牌分配序号

    Args:
        cards: 卡牌列表
        start_number: 起始序号

    Returns:
        List: 添加了 card_number 字段的卡牌列表
    """
    result = []
    current_number = start_number

    for card in cards:
        card_copy = card.copy()
        card_copy['card_number'] = str(current_number)
        current_number += 1
        result.append(card_copy)

    return result


def generate_numbering_plan(
    cards_data: List[Dict[str, Any]],
    encounter_sets: List[Dict[str, Any]],
    no_encounter_position: str = 'before',  # 'before' 或 'after'
    start_number: int = 1,
    footer_copyright: str = '',
    footer_icon_path: str = '',
    sort_options=None
) -> List[Dict[str, Any]]:
    """
    生成卡牌编号方案

    Args:
        cards_data: 卡牌数据列表，包含完整卡牌信息
        encounter_sets: 遭遇组列表
        no_encounter_position: 无遭遇组卡牌的位置，'before' 或 'after'
        start_number: 起始序号
        footer_copyright: 底部版权信息
        footer_icon_path: 底标图标路径

    Returns:
        List: 编号方案列表，每项包含：
            - filename: 卡牌文件路径
            - name: 卡牌名称
            - type: 卡牌类型
            - class: 职阶
            - encounter_group: 遭遇组
            - encounter_group_number: 遭遇组编号
            - card_number: 卡牌序号
            - quantity: 卡牌数量
            - footer_copyright: 底部版权信息（如果提供）
            - footer_icon_path: 底标图标路径（如果提供）
    """
    cards_data = [
        card for card in cards_data
        if card.get('type') != '调查员小卡'
    ]

    # 先在全包解析归属，避免分组截断调查员和签名卡之间的关联。
    ranks = {group['name']: i for i, group in enumerate(sort_encounter_groups(encounter_sets))}
    ungrouped = -1 if no_encounter_position == 'before' else len(encounter_sets)
    all_sorted_cards = sort_cards_in_group(
        cards_data, sort_options, lambda card: ranks.get(card.get('encounter_group'), ungrouped)
    )

    # 依据最终顺序计算组内号码，保留被提前的签名卡在原遭遇组中的份数。
    groups = group_cards_by_encounter(all_sorted_cards, encounter_sets)
    ranges = {card['filename']: card['encounter_group_number']
              for name, group in groups.items() if name != '_no_encounter'
              for card in calculate_encounter_group_number(group)}

    # 5. 分配卡牌序号
    all_sorted_cards = assign_card_numbers(all_sorted_cards, start_number)

    # 6. 生成返回数据（只包含必要字段）
    result = []
    for card in all_sorted_cards:
        plan_item = {
            'filename': card.get('filename', ''),
            'name': card.get('name', ''),
            'type': card.get('type', ''),
            'class': card.get('class', ''),
            'level': card.get('level'),
            'file_created': card.get('file_created'),
            'creation_source': card.get('creation_source'),
            'encounter_group': card.get('encounter_group', ''),
            'encounter_group_number': ranges.get(card['filename'], ''),
            'card_number': card.get('card_number', ''),
            'quantity': card.get('quantity', 1)
        }

        # 添加底部版权信息和底标图标（如果提供）
        if footer_copyright:
            plan_item['footer_copyright'] = footer_copyright
        if footer_icon_path:
            plan_item['footer_icon_path'] = footer_icon_path

        result.append(plan_item)

    return result


def apply_numbering_plan(
    cards_data: List[Dict[str, Any]],
    numbering_plan: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    应用编号方案到卡牌数据

    Args:
        cards_data: 原始卡牌数据列表
        numbering_plan: 编号方案列表

    Returns:
        List: 更新后的卡牌数据列表
    """
    # 创建文件名到编号方案的映射
    plan_map = {plan['filename']: plan for plan in numbering_plan}

    # 应用编号
    result = []
    for card in cards_data:
        card_copy = card.copy()
        filename = card.get('filename', '')

        if filename in plan_map:
            plan = plan_map[filename]
            card_copy['encounter_group_number'] = plan.get('encounter_group_number', '')
            card_copy['card_number'] = plan.get('card_number', '')

            # 应用底部版权信息和底标图标（如果在方案中存在）
            if 'footer_copyright' in plan:
                card_copy['footer_copyright'] = plan['footer_copyright']
            if 'footer_icon_path' in plan:
                card_copy['footer_icon_path'] = plan['footer_icon_path']

        result.append(card_copy)

    return result
