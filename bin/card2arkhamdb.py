"""
卡牌到ArkhamDB格式转换器
专注于卡牌数据格式转换，不处理文件IO和路径操作
"""

import re
from typing import Dict, Any, List, Optional

from card_cdapter import CardAdapter


class Card2ArkhamDBConverter:
    """
    将自定义卡牌数据转换为ArkhamDB格式的转换器
    只负责数据转换，不涉及文件读写
    """

    # 中文职阶映射到英文代码
    FACTION_CODE_MAP = {
        "守护者": "guardian",
        "探求者": "seeker",
        "流浪者": "rogue",
        "潜修者": "mystic",
        "生存者": "survivor",
        "中立": "neutral"
    }

    # 中文卡牌类型映射到英文代码
    TYPE_CODE_MAP = {
        "调查员": "investigator",
        "支援卡": "asset",
        "事件卡": "event",
        "技能卡": "skill",
        "诡计卡": "treachery",
        "敌人卡": "enemy",
        "地点卡": "location",
        "故事卡": "story",
        "场景卡": "act",
        "密谋卡": "agenda",
        "冒险参考卡": "scenario"
    }

    # 槽位中文映射到英文
    SLOT_CODE_MAP = {
        "盟友": "Ally",
        "身体": "Body",
        "饰品": "Accessory",
        "手部": "Hand",
        "双手": "Hand x2",
        "法术": "Arcane",
        "双法术": "Arcane x2",
        "头部": "Head",
        "塔罗": "Tarot"
    }

    # 技能图标映射
    SKILL_ICON_MAP = {
        "意志": "willpower",
        "智力": "intellect",
        "战力": "combat",
        "敏捷": "agility",
        "狂野": "wild"
    }

    # 默认卡背类型（不需要处理）
    DEFAULT_BACK_TYPES = {
        "玩家卡背",
        "遭遇卡背",
        "定制卡背",
        "敌库卡背"
    }

    # 默认卡背不导出图片：build 用官方默认链接渲染（无需自定义卡图）
    DEFAULT_BACK_URLS = {
        "玩家卡背": "https://assets.arkham.build/back_player.jpg",
        "定制卡背": "https://assets.arkham.build/back_player.jpg",
        "遭遇卡背": "https://assets.arkham.build/back_encounter.jpg",
        "敌库卡背": "https://assets.arkham.build/back_encounter.jpg",
    }

    def _default_back_url(self) -> Optional[str]:
        """卡背是默认玩家/遭遇卡背时返回对应的官方默认链接，否则 None（需要导出自己的卡背图）。"""
        back = self.card_data.get("back")
        if not isinstance(back, dict):
            return None
        return self.DEFAULT_BACK_URLS.get(str(back.get("type", "")))

    def __init__(
            self,
            card_data: Dict[str, Any],
            card_meta: Dict[str, Any],
            pack_code: str,
            workspace_manager,
            encounter_sets: List[Dict[str, Any]] = [],
            signature_to_investigator: Dict[str, str] = None,
            customization_text_map: Dict[str, str] = None,
            use_build_code: bool = False,
            script_id_to_build_code: Dict[str, str] = None,
            image_base: str = "",
            parallel_investigator_map: Dict[str, str] = None,
            optional_signature_codes: set = None,
            signature_alt_map: Dict[str, List[str]] = None,
            code_by_filename: Dict[str, str] = None
    ) -> None:
        """
        初始化转换器
        Args:
            card_data: 卡牌原始数据（从.card文件读取）
            card_meta: 卡牌元数据（从内容包的cards数组中获取，包含图片URL、数量等）
            pack_code: 包代码
            workspace_manager: 工作空间管理器
            signature_to_investigator: 签名卡ID到调查员ID的映射字典
        """
        self.encounter_sets = encounter_sets
        self._raw_subtype = card_data.get('subtype') if isinstance(card_data, dict) else None
        back = card_data.get('back') if isinstance(card_data, dict) else None
        back_name = back.get('name') if isinstance(back, dict) and isinstance(back.get('name'), str) else None
        adapter = CardAdapter(card_data, workspace_manager.font_manager, other_side_name=back_name)
        self.card_data = adapter.convert(True)
        card_data_back = card_data.get('back', {})
        if card_data_back and isinstance(card_data_back, dict):
            front_name = card_data.get('name') if isinstance(card_data.get('name'), str) else None
            adapter = CardAdapter(card_data_back, workspace_manager.font_manager, other_side_name=front_name)
            self.card_data['back'] = adapter.convert(True)
        self.card_meta = card_meta
        self.pack_code = pack_code
        self.workspace_manager = workspace_manager
        self.signature_to_investigator = signature_to_investigator or {}
        self.customization_text_map = customization_text_map or {}
        self.use_build_code = use_build_code
        self.script_id_to_build_code = script_id_to_build_code or {}
        self.image_base = image_base or ""
        self.parallel_investigator_map = parallel_investigator_map or {}
        self.optional_signature_codes = optional_signature_codes or set()
        self.signature_alt_map = signature_alt_map or {}
        self.code_by_filename = code_by_filename or {}

    def convert(self) -> List[Dict[str, Any]]:
        """
        根据卡牌类型执行相应的转换

        Returns:
            ArkhamDB格式的卡牌数据列表（通常为1个，特殊双面卡为2个）

        Raises:
            ValueError: 不支持的卡牌类型
        """
        card_type = self.card_data.get("type", "")
        lang_code = self.card_data.get("language", "zh")
        self.workspace_manager.font_manager.set_lang(lang_code)

        converter_map = {
            "调查员": self._convert_investigator,
            "调查员卡": self._convert_investigator,
            "支援卡": self._convert_asset,
            "大画-支援卡": self._convert_asset,
            "事件卡": self._convert_event,
            "大画-事件卡": self._convert_event,
            "技能卡": self._convert_skill,
            "大画-技能卡": self._convert_skill,
            "敌人卡": self._convert_enemy,
            "地点卡": self._convert_location,
            "场景卡": self._convert_act_agenda,
            "场景卡-大画": self._convert_act_agenda,
            "密谋卡": self._convert_act_agenda,
            "密谋卡-大画": self._convert_act_agenda,
            "诡计卡": self._convert_treachery,
            "故事卡": self._convert_story,
            "冒险参考卡": self._convert_scenario,
            "密钥卡": self._convert_key,
        }

        converter = converter_map.get(card_type)
        if not converter:
            raise ValueError(f"不支持的卡牌类型: {card_type}")

        # 转换主卡
        card_data = converter()

        # 平行调查员（subtype=平行）：输出 alternate_of 指向原版调查员
        if card_type == "调查员":
            card_data = self._add_parallel_fields(card_data)

        # 进阶/替换签名卡：输出真实布尔属性（不改正文）
        card_data = self._add_signature_variant(card_data)

        # 相同卡/重印：duplicate_of（指向原卡 code）
        card_data = self._add_duplicate_of(card_data)

        # 对所有非调查员卡检查是否需要添加restrictions
        if card_type != "调查员":
            card_data = self._add_signature_restrictions(card_data)

        flags = self._get_special_flags()
        card_data = card_data | flags
        # 兜底 bonded_to 提取（结构化字段优先，其次从卡面正文解析“绑定(X)。”）
        if not card_data.get("bonded_to"):
            explicit_bonded = str(self.card_data.get("bonded_to") or "").strip()
            if explicit_bonded:
                card_data["bonded_to"] = explicit_bonded
            else:
                bonded_match = re.search(
                    r"(?:^|\n|[。！？!?.]\s*)绑定[（(]([^）)\n]+)[）)][。.]",
                    str(self.card_data.get("body") or ""),
                )
                if bonded_match:
                    card_data["bonded_to"] = bonded_match.group(1).strip()
        card_data = self._validate_card_data(card_data)

        # 检查是否需要生成背面独立对象
        back_card = self._check_and_convert_back()

        if back_card:
            # 有特殊背面，返回两个对象
            # 在正面卡中添加linked_card引用
            card_data = {k: v for k, v in card_data.items() if not k.startswith("back_")}
            card_data["double_sided"] = False
            card_data["back_link"] = back_card["code"]
            back_card['hidden'] = True
            return [card_data, back_card]
        else:
            # 默认情况，返回一个对象
            return [card_data]

    def _check_and_convert_back(self) -> Optional[Dict[str, Any]]:
        """
        检查背面是否需要生成独立对象

        Returns:
            背面卡牌数据，如果不需要独立对象则返回None
        """
        back = self.card_data.get("back")
        if not back or not isinstance(back, dict):
            return None

        back_type = back.get("type", "")
        front_type = self.card_data.get("type", "")

        # 如果是默认卡背类型，不需要处理
        if back_type in self.DEFAULT_BACK_TYPES:
            return None

        # 检查是否为预设的默认双面组合
        if self._is_default_double_sided(front_type, back_type):
            return None

        # 需要生成独立背面对象
        return self._convert_back_to_separate_card(back)

    def _is_default_double_sided(self, front_type: str, back_type: str) -> bool:
        """
        检查是否为预设的默认双面卡组合

        Args:
            front_type: 正面类型
            back_type: 背面类型

        Returns:
            是否为默认组合
        """
        # 调查员的默认情况
        if front_type == "调查员" and back_type == "调查员背面":
            return True

        # 地点卡的特殊处理
        if front_type == "地点卡" and back_type == "地点卡":
            # 检查背面是否为"未揭示"
            back = self.card_data.get("back", {})
            location_type = back.get("location_type", "")
            return location_type == "未揭示"

        # 场景卡密谋卡的特殊处理
        if front_type in ["场景卡", "密谋卡"]:
            if back_type == front_type:
                # 检查is_back标记
                back = self.card_data.get("back", {})
                is_back = back.get("is_back", False)
                return is_back
            elif back_type in ["密谋卡-大画", "场景卡-大画"]:
                return True
            return False

        # 冒险参考卡
        if front_type == "冒险参考卡" and back_type == "冒险参考卡":
            return True

        return False

    def _convert_back_to_separate_card(self, back_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        将背面数据转换为独立的卡牌对象

        Args:
            back_data: 背面原始数据

        Returns:
            转换后的背面卡牌对象
        """
        # 获取正面的code（背面的 build_code 用它加 b 后缀派生，卡图 URL 才能走和正面一样的规则）
        front_code = self._extract_code_from_gmnotes()

        # 创建背面转换器：必须带上 image_base / use_build_code，
        # 否则背面卡图会退回本地 file:// 路径（build 拿不到图）
        back_converter = Card2ArkhamDBConverter(
            card_data={"back": {}, "build_code": f"{front_code}b", **back_data},
            card_meta=self.card_meta,
            pack_code=self.pack_code,
            encounter_sets=self.encounter_sets,
            workspace_manager=self.workspace_manager,
            signature_to_investigator=self.signature_to_investigator,
            use_build_code=self.use_build_code,
            image_base=self.image_base,
        )

        # 转换背面
        back_cards = back_converter.convert()
        back_card = back_cards[0] if back_cards else {}

        # 修改背面code，添加"b"后缀
        back_card["code"] = f"{front_code}b"

        # 若背面未单独声明卡号，继承正面 position，避免子卡被重置为 1
        if not back_data.get("card_number"):
            back_card["position"] = self._extract_position()

        # 同步背面独特标记：自身标题含 <独特>/🏅，或与正面同名且正面独特
        back_name_raw = str(back_data.get("name") or "")
        if (
            "🏅" in back_name_raw
            or "<独特>" in back_name_raw
            or (
                self._clean_name(back_name_raw) == self._clean_name(self.card_data.get("name", ""))
                and self._check_is_unique()
            )
        ):
            back_card["is_unique"] = True

        # 交换图片URL：背面图片变为正面图片
        # 因为独立背面对象在视图上显示为正面
        if "back_image_url" in back_card:
            back_card["image_url"] = back_card.pop("back_image_url")

        if "back_thumbnail_url" in back_card:
            back_card["thumbnail_url"] = back_card.pop("back_thumbnail_url")

        # 移除背面相关的URL字段（独立对象不需要背面URL）
        back_card.pop("back_image_url", None)
        back_card.pop("back_thumbnail_url", None)

        return back_card

    # ==================== 基础辅助方法 ====================

    def _get_gmnotes(self) -> Dict[str, Any]:
        """获取TTS脚本中的GMNotes（v2 优先，回退旧数据）"""
        try:
            from bin.tts_script_generator import TtsScriptGenerator
            tcfg = self.card_data.get('tts_config') or {}
            if isinstance(tcfg, dict) and str(tcfg.get('version', '')).lower() == 'v2':
                gen = TtsScriptGenerator(workspace_manager=self.workspace_manager)
                result = gen.generate(self.card_data)
                gm = result.get('GMNotes', '')
                if gm:
                    import json
                    return json.loads(gm)
        except Exception:
            pass
        # 旧数据回退
        tts_script = self.card_data.get("tts_script", {})
        gm_notes = tts_script.get("GMNotes", "")
        try:
            import json
            return json.loads(gm_notes)
        except:
            return {}

    def _extract_code_from_gmnotes(self) -> str:
        """提取卡牌脚本ID（v2 优先，回退旧 GMNotes 解析）"""
        # arkham.build / ArkhamHorror 链路：优先使用独立 build_code（:slug:NNN）
        if self.use_build_code:
            bc = self.card_data.get('build_code')
            if isinstance(bc, str) and bc.strip():
                return bc.strip()
        # v2：直接读 tts_config.script_id 或 fallback 到 card.id 规范化
        tcfg = self.card_data.get('tts_config') or {}
        if isinstance(tcfg, dict) and str(tcfg.get('version', '')).lower() == 'v2':
            sid = tcfg.get('script_id')
            if isinstance(sid, str) and sid:
                return sid
            raw = str(self.card_data.get('id', '')).replace('-', '').upper()
            return raw[:8] if raw else ''

        # 旧数据：从 GMNotes 解析
        tts_script = self.card_data.get("tts_script", {})
        gm_notes = tts_script.get("GMNotes", "")
        if not gm_notes:
            return ""
        try:
            import json
            gm_data = json.loads(gm_notes)
            return gm_data.get("id", "")
        except:
            id_match = re.search(r'"id"\s*:\s*"([^"]+)"', gm_notes)
            return id_match.group(1) if id_match else ""

    def _resolve_signature_code(self, sig_id: str) -> str:
        """签名卡 code：arkham.build 链路将 TTS 脚本ID 翻译为 build_code"""
        if self.use_build_code and self.script_id_to_build_code:
            return self.script_id_to_build_code.get(sig_id, sig_id)
        return sig_id

    def _extract_position(self) -> int:
        """从卡牌编号中提取位置数字"""
        card_number = self.card_data.get("card_number", "")
        if not card_number:
            return 1

        number_match = re.search(r'\d+', str(card_number))
        return int(number_match.group()) if number_match else 1

    def _get_quantity(self) -> int:
        """获取卡牌数量"""
        return self.card_data.get("quantity", 1)

    def _check_is_unique(self) -> bool:
        """检查卡牌是否为独特卡"""
        name = self.card_data.get("name", "")
        return "🏅" in name or "<独特>" in name or self.card_meta.get("unique", False)

    def _get_special_flags(self) -> Dict[str, bool]:
        """
        获取特殊标记
        优先从卡牌文件（card_data）读取，回退到内容包元数据（card_meta）以保持向后兼容
        """
        raw_body = str(self.card_data.get("body") or "")
        permanent = bool(self.card_data.get("permanent", self.card_meta.get("permanent", False)))
        if not permanent and re.search(r"(?:^|\n|[。！？!?.]\s*)永久[。.]", raw_body):
            permanent = True
        exceptional = bool(self.card_data.get("exceptional", self.card_meta.get("exceptional", False)))
        if not exceptional and re.search(r"(?:^|\n|[。！？!?.]\s*)卓越[。.]", raw_body):
            exceptional = True
        myriad = bool(self.card_data.get("myriad", self.card_meta.get("myriad", False)))
        if not myriad and re.search(r"(?:^|\n|[。！？!?.]\s*)多重[。.]", raw_body):
            myriad = True
        return {
            "is_unique": self._check_is_unique(),
            # 优先从卡牌文件读取标签，不存在时回退到内容包meta，再兜底正文关键字
            "permanent": permanent,
            "exceptional": exceptional,
            "myriad": myriad,
            "exile": self.card_data.get("exile", self.card_meta.get("exile", False))
        }

    def _convert_faction_codes(self) -> List[str]:
        """转换职阶代码"""
        class_name = self.card_data.get("class", "")

        # 处理多职阶
        if class_name == "多职阶":
            subclass = self.card_data.get("subclass", [])
            if isinstance(subclass, str):
                subclass = [subclass]

            faction_codes = [
                self.FACTION_CODE_MAP.get(f, "neutral")
                for f in subclass if f
            ]
            return faction_codes if faction_codes else ["neutral"]

        # 处理弱点
        if class_name == "弱点":
            return ["neutral"]

        # 处理普通职阶
        return [self.FACTION_CODE_MAP.get(class_name, "neutral")]

    def _convert_text_format(self, text: str) -> str:
        """转换文本格式，将emoji转换为arkhamdb格式"""
        if not text:
            return ""

        emoji_map = {
            "🧠": "[willpower]",
            "📚": "[intellect]",
            "👊": "[combat]",
            "🦶": "[agility]",
            "❓": "[wild]",
            "💀": "[skull]",
            "👤": "[cultist]",
            "📜": "[tablet]",
            "👹": "[elder_thing]",
            "🐙": "[auto_fail]",
            "⭐": "[elder_sign]",
            "📖": "[codex]", "<抄本>": "[codex]", "<codex>": "[codex]",
            "⭕": "[reaction]",
            "➡️": "[action]",
            "⚡": "[free]",
            "🌟": "[bless]",
            "🌑": "[curse]",
            "❄️": "[frost]",
            '🛡️': '[guardian]',
            '🔍': '[seeker]',
            '🚶': '[rogue]',
            '🧘': '[mystic]',
            '🏕️': '[survivor]',
            '🕵️': '[per_investigator]',
            '🔵': '-',
            '<nbsp>': ' ',
            '<upg>': '□',      # build 只认 U+25A1；U+2610 会当成普通字符留在卡面上
            '<升级>': '□',
        }

        result = text
        # CardAdapter 渲染卡图时会把 <upg> 包成 <font ...>☐</font>，先还原成纯 □
        result = re.sub(r'<font[^>]*>\s*☐\s*</font>', '□', result)
        result = result.replace('☐', '□')
        for emoji, code in emoji_map.items():
            result = result.replace(emoji, code)

        # 展开卡名占位符（避免 customization_text 保留 <fullname> 被 v-html 吞掉）
        clean_card_name = self._clean_name(self.card_data.get("name", ""))
        if clean_card_name:
            result = result.replace("<fullname>", clean_card_name).replace("<名称>", clean_card_name)

        # 处理粗体标记
        result = re.sub(r'【([^】]+)】', r'<b>\1</b>', result)

        # 处理特性标记（CardAdapter 已将 {特性} 转成 <trait>特性</trait>）
        result = re.sub(r'<trait>(.*?)</trait>', r'[[\1]]', result)
        # 兜底：直接 {特性} 写法
        result = re.sub(r'\{([^}]+)\}', r'[[\1]]', result)

        # 处理调查员标记
        result = re.sub(r'<调查员>', r'[per_investigator]', result)

        return result

    def _get_image_urls(self) -> Dict[str, str]:
        """获取图片URL"""
        urls = {}

        # 本地卡图模式：由 base URL + build_code 派生（复用本地 HTTP 服务的卡图，
        # 如 ArkhamHorror 的 img/arkham/homebrew/<slug>/cards/<NNN>.avif）
        if self.image_base:
            build_code = self.card_data.get("build_code") or ""
            parts = (build_code or "").split(":")
            if len(parts) >= 3:
                slug = parts[1]
                localpart = parts[-1]
                base = f"{self.image_base.rstrip('/')}/homebrew/{slug}/cards/{localpart}"
                urls["image_url"] = f"{base}.avif"
                urls["thumbnail_url"] = f"{base}_thumbnail.avif"
                # v2.0 双面卡（含调查员独立背面）：背面用 <NNN>b.avif / <NNN>b_thumbnail.avif
                # 默认玩家/遭遇卡背不导出图片，直接用官方默认链接
                if str(self.card_data.get("version", "")) == "2.0":
                    default_back = self._default_back_url()
                    if default_back:
                        urls["back_image_url"] = default_back
                    else:
                        urls["back_image_url"] = f"{base}b.avif"
                        urls["back_thumbnail_url"] = f"{base}b_thumbnail.avif"
                return urls

        front_url = self.card_meta.get("original_front_url", self.card_meta.get("front_url", ""))
        back_url = self.card_meta.get("original_back_url", self.card_meta.get("back_url", ""))
        front_thumbnail_url = self.card_meta.get("front_thumbnail_url", "")
        back_thumbnail_url = self.card_meta.get("back_thumbnail_url", "")

        # 只设置非空且不是默认卡背的URL
        if front_url and not self._is_default_card_back(front_url):
            urls["image_url"] = front_url

        default_back = self._default_back_url()
        if default_back:
            urls["back_image_url"] = default_back
        elif back_url and not self._is_default_card_back(back_url):
            urls["back_image_url"] = back_url

        if front_thumbnail_url:
            urls["thumbnail_url"] = front_thumbnail_url

        if back_thumbnail_url and not default_back:
            urls["back_thumbnail_url"] = back_thumbnail_url

        return urls

    def _is_default_card_back(self, url: str) -> bool:
        """检查是否为默认卡背"""
        return url.endswith(
            "https://steamusercontent-a.akamaihd.net/ugc/2342503777940352139/A2D42E7E5C43D045D72CE5CFC907E4F886C8C690/") or \
            url.endswith(
                "https://steamusercontent-a.akamaihd.net/ugc/2342503777940351785/F64D8EFB75A9E15446D24343DA0A6EEF5B3E43DB/")

    def _parse_skill_icons(self) -> Dict[str, int]:
        """解析技能图标"""
        skill_icons = self.card_data.get("submit_icon", [])
        skill_counts = {skill: 0 for skill in self.SKILL_ICON_MAP.values()}

        for icon in skill_icons:
            skill_key = self.SKILL_ICON_MAP.get(icon)
            if skill_key:
                skill_counts[skill_key] += 1

        return {f"skill_{k}": v for k, v in skill_counts.items() if v > 0}

    def _get_traits(self) -> Optional[str]:
        """获取特性字符串"""
        traits = self.card_data.get("traits", [])
        return ". ".join(traits) + "." if traits else None

    def _clean_name(self, name: str) -> str:
        """清理卡牌名称，移除特殊标记"""
        return name.replace("🏅", "").replace("<独特>", "").strip()

    def _is_signature_card(self, card_id: str) -> bool:
        """检查卡牌是否为签名卡"""
        return card_id in self.signature_to_investigator

    # ==================== 各类型卡牌转换方法 ====================

    def _convert_investigator(self) -> Dict[str, Any]:
        """转换调查员卡"""
        flags = self._get_special_flags()
        faction_codes = self._convert_faction_codes()

        data = {
            "code": self._extract_code_from_gmnotes(),
            "position": self._extract_position(),
            "quantity": 1,  # 调查员卡固定为1
            "name": self._clean_name(self.card_data.get("name", "")),
            "subname": self.card_data.get("subtitle", ""),
            "type_code": "investigator",
            "faction_code": faction_codes[0],
            "skill_willpower": self.card_data.get("attribute", [0, 0, 0, 0])[0],
            "skill_intellect": self.card_data.get("attribute", [0, 0, 0, 0])[1],
            "skill_combat": self.card_data.get("attribute", [0, 0, 0, 0])[2],
            "skill_agility": self.card_data.get("attribute", [0, 0, 0, 0])[3],
            "health": self.card_data.get("health", 0),
            "sanity": self.card_data.get("sanity", self.card_data.get("horror", 0)),
            "text": self._card_text(),
            "flavor": self._convert_text_format(self.card_data.get("flavor", "")),
            "deck_limit": 1,
            "double_sided": True,
            "is_unique": flags["is_unique"],
            "illustrator": self.card_data.get("illustrator", ""),
            "pack_code": self.pack_code
        }

        # 特性
        if traits := self._get_traits():
            data["traits"] = traits

        # 背面数据
        card_size = 30
        card_back = self.card_data.get("back", {})
        if card_back and card_back.get('type', '') in ['调查员背面', '调查员卡背']:
            back_data = self.card_data.get("back", {}).get("card_back", {})
            data["back_name"] = self._clean_name(self.card_data.get("name", ""))
            data["back_subname"] = self.card_data.get("subtitle", "")
            data["back_text"] = self._convert_text_format(
                self.workspace_manager.creator.build_investigators_card_back_test(back_data)
            )
            data["back_flavor"] = self._convert_text_format(back_data.get("story", ""))
            card_size = back_data.get("size", card_size)

        # 组牌选项
        data["deck_options"] = self._convert_deck_options()
        deck_requirements = f'size:{card_size}'
        card_signatures = self._get_gmnotes().get('signatures', [])
        if len(card_signatures) > 0:
            card_signatures = card_signatures[0]
            for sig_id in card_signatures.keys():
                code = self._resolve_signature_code(sig_id)
                # 进阶/替换签名卡是可选项，不进 deck_requirements（只保留 restrictions）
                if code in self.optional_signature_codes:
                    continue
                alts = self.signature_alt_map.get(code, [])
                codes = [code] + alts
                deck_requirements += f', card:{",".join(codes)}'
        # 调查员背面的特殊携带上限（card_limit:默认/多重）
        card_limit = self.card_data.get('card_limit')
        if isinstance(card_limit, dict) and card_limit.get('default'):
            extra = card_limit.get('myriad')
            deck_requirements += f", card_limit:{card_limit['default']}" + (f"/{extra}" if extra else '')
        deck_requirements += ', random:subtype:basicweakness'
        data["deck_requirements"] = deck_requirements

        # 图片
        data.update(self._get_image_urls())

        return data

    def _card_text(self) -> str:
        """卡牌正文（不含进阶/替换标记——标记走 advanced/replacement 布尔字段）"""
        return self._convert_text_format(self.card_data.get("body", ""))

    def _add_duplicate_of(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """相同卡/重印：把 duplicate_of（可填卡文件路径或 code）解析为原卡 code"""
        raw = str(self.card_data.get("duplicate_of") or "").strip()
        if not raw:
            return data
        code = self.code_by_filename.get(raw) or raw
        if code and code != data.get("code"):
            data["duplicate_of"] = code
        return data

    def _add_signature_variant(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """把「变体」字段转成 arkham.build 的真实布尔属性。

        advanced → 归入「高级专属卡牌」；replacement → 归入「替换项」。
        """
        variant = str(self.card_data.get("signature_variant") or "").strip()
        if variant == "进阶":
            data["advanced"] = True
        elif variant == "替换":
            data["replacement"] = True
        return data

    def _add_parallel_fields(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """平行调查员（subtype=平行）：输出 alternate_of 指向原版调查员

        arkham.build 通过 alternate_of → alternate_of_code 识别平行卡；
        原版的签名卡 restrictions 也会对平行卡生效。
        """
        subtype = self._raw_subtype or self.card_data.get("subtype")
        if subtype == "平行":
            code = data.get("code", "")
            base = self.parallel_investigator_map.get(code)
            # 只有找到原版时才标记为平行卡，否则会被误排除出调查员列表
            if base:
                data["alternate_of"] = base
                data["parallel"] = True
                data["alt_art_investigator"] = True
        return data

    def _add_signature_restrictions(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        为签名卡添加restrictions字段

        Args:
            data: 已转换的卡牌数据

        Returns:
            添加了restrictions的卡牌数据
        """
        card_id = data.get("code", "")

        # 检查这张卡是否是某个调查员的签名卡
        if card_id in self.signature_to_investigator:
            investigator_id = self.signature_to_investigator[card_id]
            # 归属若落在平行版上，改指原版：arkham.build 的 isSignature 只会从平行版
            # 沿 alternate_of 反向继承（原版查不到指向平行版的 restrictions），
            # 写成原版才能让「原版 + 平行版」两套牌组都能用。
            # 该转换器没有日志通道（日志在 content_package_manager 里），这里只做映射
            base_investigator = self.parallel_investigator_map.get(investigator_id, investigator_id)
            data["restrictions"] = f"investigator:{base_investigator}"

        return data

    def _convert_deck_options(self) -> List[Dict[str, Any]]:
        """转换组牌选项"""
        deck_options = self.card_data.get("deck_options", [])
        return deck_options

    def _convert_cost(self) -> Optional[int]:
        """
        转换费用值，将Card格式转换为ArkhamDB格式

        Card格式:
            -1: 无费用（-）
            -2: X费用
            -5: 梦境（Dreaming）
            ≥0: 具体数值

        ArkhamDB格式:
            null: 无费用（-）
            -2: X费用
            -3: *费用
            -4: ?费用
            -5: 梦境（Dreaming）
            ≥0: 具体数值
        """
        cost = self.card_data.get("cost")

        # 如果cost不存在或为None，返回None
        if cost is None:
            return None

        # 转换逻辑
        if cost == -1:
            # 无费用用null表示
            return None
        elif cost == -2:
            # X费用保持-2
            return -2
        elif cost >= 0:
            # 具体数值保持不变
            return cost
        else:
            # 其他负数（如果有-3、-4等）保持原值
            # 这是为了未来支持*费用(-3)和?费用(-4)
            return cost

    def _convert_asset(self) -> Dict[str, Any]:
        """转换支援卡"""
        flags = self._get_special_flags()
        faction_codes = self._convert_faction_codes()

        # 判断是否为签名卡以设置正确的deck_limit
        card_id = self._extract_code_from_gmnotes()

        data = {
            "code": card_id,
            "position": self._extract_position(),
            "quantity": self._get_quantity(),
            "name": self._clean_name(self.card_data.get("name", "")),
            "subname": self.card_data.get("subtitle", ""),
            "type_code": "asset",
            "faction_code": faction_codes[0],
            "text": self._card_text(),
            "flavor": self._convert_text_format(self.card_data.get("flavor", "")),
            "is_unique": flags["is_unique"],
            "illustrator": self.card_data.get("illustrator", ""),
            "pack_code": self.pack_code
        }
        # 添加费用字段（如果有）
        cost = self._convert_cost()
        if cost is not None:
            data["cost"] = cost

        # 处理多职介
        if len(faction_codes) > 1:
            data.update({f"faction{i + 2}_code": code for i, code in enumerate(faction_codes[1:])})

        # 技能图标
        data.update(self._parse_skill_icons())

        # 属性
        if (health := self.card_data.get("health", -1)) != -1:
            data["health"] = health
        if (horror := self.card_data.get("horror", -1)) != -1:
            data["sanity"] = horror

        # 槽位
        if slot := self._convert_slots():
            data["slot"] = slot

        # 特性
        if traits := self._get_traits():
            data["traits"] = traits

        # 等级
        if (level := self.card_data.get("level", -1)) >= 0:
            data["xp"] = level

        # 图片
        data.update(self._get_image_urls())

        return data

    def _convert_slots(self) -> Optional[str]:
        """转换槽位信息"""
        slot = self.card_data.get("slots")
        slot2 = self.card_data.get("slots2")

        if not slot:
            return None

        slot_code = self.SLOT_CODE_MAP.get(slot, slot)

        if slot2:
            slot2_code = self.SLOT_CODE_MAP.get(slot2, slot2)
            return f"{slot2_code}.{slot_code}"

        return slot_code

    def _convert_event(self) -> Dict[str, Any]:
        """转换事件卡"""
        flags = self._get_special_flags()
        faction_codes = self._convert_faction_codes()

        # 判断是否为签名卡以设置正确的deck_limit
        card_id = self._extract_code_from_gmnotes()

        data = {
            "code": card_id,
            "position": self._extract_position(),
            "quantity": self._get_quantity(),
            "name": self._clean_name(self.card_data.get("name", "")),
            "type_code": "event",
            "faction_code": faction_codes[0],
            "text": self._card_text(),
            "flavor": self._convert_text_format(self.card_data.get("flavor", "")),
            "is_unique": flags["is_unique"],
            "illustrator": self.card_data.get("illustrator", ""),
            "pack_code": self.pack_code
        }

        # 添加费用字段（如果有）
        cost = self._convert_cost()
        if cost is not None:
            data["cost"] = cost

        # 处理多职介
        if len(faction_codes) > 1:
            data.update({f"faction{i + 2}_code": code for i, code in enumerate(faction_codes[1:])})

        # 技能图标
        data.update(self._parse_skill_icons())

        # 特性
        if traits := self._get_traits():
            data["traits"] = traits

        # 等级
        if (level := self.card_data.get("level", -1)) >= 0:
            data["xp"] = level

        # 图片
        data.update(self._get_image_urls())

        return data

    def _convert_skill(self) -> Dict[str, Any]:
        """转换技能卡"""
        flags = self._get_special_flags()
        faction_codes = self._convert_faction_codes()

        # 判断是否为签名卡以设置正确的deck_limit
        card_id = self._extract_code_from_gmnotes()

        data = {
            "code": card_id,
            "position": self._extract_position(),
            "quantity": self._get_quantity(),
            "name": self._clean_name(self.card_data.get("name", "")),
            "type_code": "skill",
            "faction_code": faction_codes[0],
            "text": self._card_text(),
            "flavor": self._convert_text_format(self.card_data.get("flavor", "")),
            "is_unique": flags["is_unique"],
            "illustrator": self.card_data.get("illustrator", ""),
            "pack_code": self.pack_code
        }
        # 处理多职介
        if len(faction_codes) > 1:
            data.update({f"faction{i + 2}_code": code for i, code in enumerate(faction_codes[1:])})

        # 技能图标
        data.update(self._parse_skill_icons())

        # 特性
        if traits := self._get_traits():
            data["traits"] = traits

        # 等级
        if (level := self.card_data.get("level", -1)) >= 0:
            data["xp"] = level

        # 图片
        data.update(self._get_image_urls())

        return data

    def _convert_enemy(self) -> Dict[str, Any]:
        """转换敌人卡"""
        flags = self._get_special_flags()

        data = {
            "code": self._extract_code_from_gmnotes(),
            "position": self._extract_position(),
            "quantity": self._get_quantity(),
            "name": self._clean_name(self.card_data.get("name", "")),
            "subname": self.card_data.get("subtitle", ""),
            "type_code": "enemy",
            "text": self._card_text(),
            "flavor": self._convert_text_format(self.card_data.get("flavor", "")),
            "is_unique": flags["is_unique"],
            "illustrator": self.card_data.get("illustrator", ""),
            "pack_code": self.pack_code
        }

        # 敌人类型
        if self.card_data.get("class", "") == "弱点":
            data['faction_code'] = 'neutral'
        else:
            data['faction_code'] = 'mythos'

        # 敌人属性
        if fight := self._parse_enemy_stat(self.card_data.get("attack", "")):
            data.update(fight)

        if health := self._parse_enemy_stat(self.card_data.get("enemy_health", ""), "health"):
            data.update(health)

        if evade := self._parse_enemy_stat(self.card_data.get("evade", ""), "enemy_evade"):
            data.update(evade)

        # 伤害
        if (damage := self.card_data.get("enemy_damage", 0)) > 0:
            data["enemy_damage"] = damage

        if (horror := self.card_data.get("enemy_damage_horror", 0)) > 0:
            data["enemy_horror"] = horror

        # 特性
        if traits := self._get_traits():
            data["traits"] = traits

        # 图片
        data.update(self._get_image_urls())

        return data

    def _parse_enemy_stat(self, value: str, key: str = "enemy_fight") -> Dict[str, Any]:
        """解析敌人属性值（支持<调查员>标记）"""
        if not value:
            return {}

        result = {}
        match = re.search(r'(\d+)(?:<调查员>)?', value)
        if match:
            result[key] = int(match.group(1))
            if "<调查员>" in value:
                per_inv_key = key.replace("enemy_", "") + "_per_investigator"
                result[per_inv_key] = True

        return result

    def _convert_location(self) -> Dict[str, Any]:
        """转换地点卡"""
        flags = self._get_special_flags()

        data = {
            "code": self._extract_code_from_gmnotes(),
            "position": self._extract_position(),
            "quantity": self._get_quantity(),
            "name": self._clean_name(self.card_data.get("name", "")),
            "subname": self.card_data.get("subtitle", ""),
            "type_code": "location",
            "faction_code": "mythos",
            "text": self._card_text(),
            "flavor": self._convert_text_format(self.card_data.get("flavor", "")),
            "is_unique": flags["is_unique"],
            "illustrator": self.card_data.get("illustrator", ""),
            "pack_code": self.pack_code
        }

        # 地点属性
        if shroud := self._parse_location_value(self.card_data.get("shroud", "")):
            data["shroud"] = shroud

        if clues := self._parse_location_value(self.card_data.get("clues", "")):
            data["clues"] = clues
            data["clues_fixed"] = True

        # 特性
        if traits := self._get_traits():
            data["traits"] = traits

        # 双面卡
        if "back" in self.card_data:
            data["double_sided"] = True
            back = self.card_data["back"]
            data["back_name"] = back.get("name", data["name"])
            data["back_text"] = self._convert_text_format(back.get("body", ""))
            data["back_flavor"] = self._convert_text_format(back.get("flavor", ""))

        # 图片
        data.update(self._get_image_urls())

        return data

    def _parse_location_value(self, value: str) -> Optional[int]:
        """解析地点属性值（支持-和X）"""
        if not value or value == "-":
            return None
        if value == "X":
            return -2

        match = re.search(r'(\d+)', value)
        return int(match.group(1)) if match else None

    def _convert_act_agenda(self) -> Dict[str, Any]:
        """转换场景卡/密谋卡"""
        card_type = self.card_data.get("type", "")
        flags = self._get_special_flags()

        is_act = "场景" in card_type
        type_code = "act" if is_act else "agenda"

        data = {
            "code": self._extract_code_from_gmnotes(),
            "position": self._extract_position(),
            "quantity": self._get_quantity(),
            "name": self._clean_name(self.card_data.get("name", "")),
            "subname": self.card_data.get("subtitle", ""),
            "type_code": type_code,
            "faction_code": "mythos",
            "text": self._card_text(),
            "flavor": self._convert_text_format(self.card_data.get("flavor", "")),
            "is_unique": flags["is_unique"],
            "illustrator": self.card_data.get("illustrator", ""),
            "pack_code": self.pack_code,
            "double_sided": True,
            "stage": 1
        }

        # 阈值
        threshold = self.card_data.get("threshold", "")
        if threshold:
            if is_act:
                if clues := self._parse_location_value(threshold):
                    data["clues"] = clues
            else:
                if doom := self._parse_location_value(threshold):
                    data["doom"] = doom

        # 背面数据
        if "back" in self.card_data:
            back = self.card_data["back"]
            data["back_name"] = back.get("name", data["name"])
            data["back_text"] = self._convert_text_format(back.get("body", ""))
            data["back_flavor"] = self._convert_text_format(back.get("flavor", ""))

        # 图片
        data.update(self._get_image_urls())

        return data

    def _convert_treachery(self) -> Dict[str, Any]:
        """转换诡计卡"""
        flags = self._get_special_flags()

        data = {
            "code": self._extract_code_from_gmnotes(),
            "position": self._extract_position(),
            "quantity": self._get_quantity(),
            "name": self._clean_name(self.card_data.get("name", "")),
            "type_code": "treachery",
            "faction_code": "mythos",
            "text": self._card_text(),
            "flavor": self._convert_text_format(self.card_data.get("flavor", "")),
            "is_unique": flags["is_unique"],
            "illustrator": self.card_data.get("illustrator", ""),
            "pack_code": self.pack_code
        }

        # 特性
        if traits := self._get_traits():
            data["traits"] = traits

        # 图片
        data.update(self._get_image_urls())

        return data

    def _convert_story(self) -> Dict[str, Any]:
        """转换故事卡"""
        flags = self._get_special_flags()

        data = {
            "code": self._extract_code_from_gmnotes(),
            "position": self._extract_position(),
            "quantity": self._get_quantity(),
            "name": self._clean_name(self.card_data.get("name", "")),
            "subname": self.card_data.get("subtitle", ""),
            "type_code": "story",
            "faction_code": "mythos",
            "text": self._card_text(),
            "flavor": self._convert_text_format(self.card_data.get("flavor", "")),
            "is_unique": flags["is_unique"],
            "illustrator": self.card_data.get("illustrator", ""),
            "pack_code": self.pack_code
        }

        # 特性
        if traits := self._get_traits():
            data["traits"] = traits

        # 图片
        data.update(self._get_image_urls())

        return data

    def _convert_key(self) -> Dict[str, Any]:
        """转换密钥卡"""
        flags = self._get_special_flags()
        raw_class = self.card_data.get("class")
        if self.card_data.get("encounter_group") or not raw_class:
            faction_code = "mythos"
        else:
            faction_code = self._convert_faction_codes()[0]

        data = {
            "code": self._extract_code_from_gmnotes(),
            "position": self._extract_position(),
            "quantity": self._get_quantity(),
            "name": self._clean_name(self.card_data.get("name", "")),
            "subname": self.card_data.get("subtitle", ""),
            "type_code": "key",
            "faction_code": faction_code,
            "text": self._card_text(),
            "flavor": self._convert_text_format(self.card_data.get("flavor", "")),
            "is_unique": flags["is_unique"],
            "illustrator": self.card_data.get("illustrator", ""),
            "pack_code": self.pack_code
        }

        # 特性
        if traits := self._get_traits():
            data["traits"] = traits

        # 图片
        data.update(self._get_image_urls())

        return data

    def _convert_scenario(self) -> Dict[str, Any]:
        """转换冒险参考卡"""
        flags = self._get_special_flags()

        data = {
            "code": self._extract_code_from_gmnotes(),
            "position": self._extract_position(),
            "quantity": 1,  # 冒险参考卡固定为1
            "name": self._clean_name(self.card_data.get("name", "")),
            "type_code": "scenario",
            "type_name": "剧本",
            "faction_code": "mythos",
            "text": self._build_scenario_text(),
            "is_unique": flags["is_unique"],
            "illustrator": self.card_data.get("illustrator", ""),
            "pack_code": self.pack_code,
            "double_sided": True
        }

        # 背面数据
        if "back" in self.card_data:
            back = self.card_data["back"]
            data["back_text"] = self._build_scenario_text(back)

        # 图片
        data.update(self._get_image_urls())

        return data

    def _build_scenario_text(self, card_data: Dict[str, Any] = None) -> str:
        """构建冒险参考卡的文本内容"""
        if card_data is None:
            card_data = self.card_data

        # 获取难度标签（如 "Easy / Standard" 或 "Hard / Expert"）
        subtitle = card_data.get("subtitle", "")

        # 获取scenario_card中的混沌标记效果
        scenario_card = card_data.get("scenario_card", {})

        text_parts = []

        # 添加难度标签
        if subtitle:
            text_parts.append(subtitle)

        # 混沌标记顺序
        token_order = ["skull", "cultist", "tablet", "elder_thing"]

        # 处理每个混沌标记
        for token_key in token_order:
            if token_key in scenario_card and scenario_card[token_key]:
                effect = scenario_card[token_key]
                # 转换标记名称为显示格式
                token_display = f"[{token_key}]"
                # 转换文本格式
                effect_text = self._convert_text_format(effect)
                text_parts.append(f"{token_display}：{effect_text}")

        return "\n".join(text_parts)

    def _format_encounter_name(self, encounter_code: str) -> str:
        """从遭遇组代码格式化显示名称"""
        # 将下划线替换为空格，首字母大写
        words = encounter_code.replace("_", " ").split()
        return " ".join(word.capitalize() for word in words)

    def _validate_card_data(self, card_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证卡牌数据的完整性，确保符合ArkhamDB格式要求

        Args:
            card_data: 待验证的卡牌数据

        Returns:
            验证后的卡牌数据
        """
        import uuid

        # 必要字段及其默认值
        required_defaults = {
            "code": f"CARD{str(uuid.uuid4())[:8].upper()}",
            "position": 1,
            "quantity": 1,
            "name": "Unknown Card",
            "type_code": "skill",
            "faction_code": "neutral",
            "pack_code": self.pack_code
        }

        for field, default in required_defaults.items():
            if field not in card_data or not card_data[field]:
                card_data[field] = default

        # 弱点标记
        if self.card_data.get("class") == "弱点":
            card_data['faction_code'] = 'neutral'
            if self.card_data.get("weakness_type") == '基础弱点':
                card_data["subtype_code"] = "basicweakness"
            else:
                card_data["subtype_code"] = "weakness"

        # 遭遇组检测
        encounter_group = self.card_data.get("encounter_group")
        if encounter_group:
            # 在encounter_sets中查找匹配的name
            for encounter_set in self.encounter_sets:
                if encounter_set.get("name") == encounter_group:
                    encounter_code = encounter_set.get("code")
                    if encounter_code:
                        card_data["encounter_code"] = encounter_code
                    break
            # 设置遭遇组位置
            s = self.card_data.get("encounter_group_number", "")
            card_data["encounter_position"] = int(re.search(r'\d+', s).group() if re.search(r'\d+', s) else 1)
        else:
            # 设置deck_limit
            flags = self._get_special_flags()
            card_id = self._extract_code_from_gmnotes()
            if flags["exceptional"] or self.card_data.get("limit_one_per_deck"):
                card_data["deck_limit"] = 1
            elif card_data.get("myriad"):
                # 多重（myriad）默认可带 3 张：arkham.build 的 cardLimit 直接读 deck_limit，
                # 写 1 会导致牌组里只能放 1 张（官方 myriad 卡的数据也都是 3）
                card_data["deck_limit"] = 3
            else:
                card_data["deck_limit"] = self._get_quantity()

        # 注入 customization_text（若存在绑定的定制卡）
        try:
            code = card_data.get('code')
            if code and code in self.customization_text_map:
                raw_txt = self.customization_text_map.get(code, '') or ''
                # 1) 导出 customization_text
                converted = self._convert_text_format(raw_txt)
                card_data['customization_text'] = converted
                # 2) 基于 customization_text 生成 customization_options
                options = []
                for raw_line in (converted.splitlines() if converted else []):
                    line = raw_line.strip()
                    if not line:
                        # 忽略空行
                        continue
                    # 计算本行的复选框数量：'□' 或 '☐'
                    count = sum(1 for ch in line if ch in ('□', '☐'))
                    xp = count if count and count > 0 else 1
                    options.append({
                        'xp': xp,
                        'text_change': 'append'
                    })
                card_data['customization_options'] = options
        except Exception:
            pass

        return card_data
