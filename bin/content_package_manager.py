import json
import os
import random
import re
import uuid
from typing import Dict, List, Any, Optional
from datetime import datetime

from bin.card2arkhamdb import Card2ArkhamDBConverter
from bin import card_numbering
from bin.card_icons import IconStore, read_svg, png_url
from bin.incremental_export import BuildExport, JSON_VERSION, digest, export_lock, export_images
from bin.pnp_exporter import PNPExporter
from bin.tts_script_generator import TtsScriptGenerator, card_description
from bin.card_translations import localized_card
from bin.package_layout import resolve_layout, LAYOUT_FIELDS



class ContentPackageManager:
    """内容包管理类，负责处理内容包的导出功能"""

    def __init__(self, content_package_data: Dict[str, Any], workspace_manager, package_path=None):
        """
        初始化内容包管理器

        Args:
            content_package_data: 内容包JSON对象
            workspace_manager: 工作空间管理器对象
        """
        self.content_package = content_package_data
        self.workspace_manager = workspace_manager
        self.package_path = package_path
        self._index_entries()
        self.logs = []  # 日志记录
        self.reference_overrides = {}
        self.tts_generator = TtsScriptGenerator(workspace_manager=self.workspace_manager,
                                                 card_reader=self._read_tts_card)

        # 卡牌类型标签映射
        self.card_type_tags = {
            "调查员": ["Investigator", "PlayerCard"],
            "调查员小卡": ["PlayerCard"],
            "遭遇小卡": ["ScenarioCard"],
            "调查员背面": ["Investigator", "PlayerCard"],
            "定制卡": ["PlayerCard"],
            "大画-技能卡": ["PlayerCard"],
            "技能卡": ["PlayerCard"],
            "大画-事件卡": ["PlayerCard"],
            "事件卡": ["PlayerCard"],
            "大画-支援卡": ["Asset", "PlayerCard"],
            "支援卡": ["Asset", "PlayerCard"],
            "敌人卡": ["ScenarioCard"],
            "诡计卡": ["ScenarioCard"],
            "地点卡": ["Location", "ScenarioCard"],
            "密谋卡": ["ScenarioCard"],
            "密谋卡-大画": ["ScenarioCard"],
            "场景卡": ["ScenarioCard"],
            "场景卡-大画": ["ScenarioCard"],
            "故事卡": ["ScenarioCard"],
            "冒险参考卡": ["ScenarioCard"],
        }

    def _add_log(self, message: str) -> None:
        """添加日志信息"""
        self.logs.append(message)
        print(f"[ContentPackageManager] {message}")

    def _generate_guid(self) -> str:
        """生成随机GUID"""
        return ''.join(random.choices('0123456789abcdef', k=6))

    def _generate_custom_deck_id(self) -> str:
        """生成CustomDeck ID"""
        return str(random.randint(1000, 9999))

    def _read_template(self, template_name: str) -> Dict[str, Any]:
        """读取模板文件"""
        try:
            # 获取模板目录路径
            current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            template_path = os.path.join(current_dir, 'templates', template_name)

            with open(template_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            self._add_log(f"读取模板文件失败 {template_name}: {e}")
            return {}

    def _index_entries(self):
        self.entries = {entry['filename']: (entry, i)
                        for i, entry in enumerate(self.content_package.get('cards') or [], 1)
                        if entry.get('filename')}

    def resolve_card(self, filename, source, language=None):
        entry, position = self.entries[filename]
        meta = self.content_package.get('meta') or {}
        card = localized_card(source, language or meta.get('language'), force=bool(language))
        return resolve_layout(card, entry, meta, position)

    def _read_card_json(self, card_filename):
        source = self._read_source(card_filename)
        if source and card_filename in self.entries:
            return self.resolve_card(card_filename, source)
        return source

    def _read_tts_card(self, filename):
        """旧卡缺失脚本 ID 时，让签名引用与实体卡获得同一 ID，不改写原稿。"""
        card = self._read_card_json(filename)
        if card:
            sid = (self.tts_generator.extract_script_id_from_card_json(card) or
                   uuid.uuid5(uuid.NAMESPACE_URL, filename).hex[:8].upper())
            card = {**card, 'tts_config': {**(card.get('tts_config') or {}), 'script_id': sid}}
        return card

    def _read_source(self, card_filename: str) -> Optional[Dict[str, Any]]:
        """读取卡牌JSON信息"""
        try:
            # 确保路径在工作空间内
            if not self.workspace_manager._is_path_in_workspace(card_filename):
                self._add_log(f"卡牌路径不在工作空间内: {card_filename}")
                return None

            if card_filename in self.reference_overrides:
                return self.reference_overrides[card_filename]
            card_path = self.workspace_manager._get_absolute_path(card_filename)

            if not os.path.exists(card_path):
                self._add_log(f"卡牌文件不存在: {card_filename}")
                return None

            with open(card_path, 'r', encoding='utf-8') as f:
                card_data = json.load(f)

            return card_data

        except Exception as e:
            self._add_log(f"读取卡牌JSON失败 {card_filename}: {e}")
            return None

    def _get_card_tags(self, card_type: str, card_class: str) -> List[str]:
        """根据卡牌类型获取标签"""
        if card_class == '弱点':
            return ["PlayerCard"]
        return self.card_type_tags.get(card_type, ["PlayerCard"])

    # ==================== TTS导出功能 ====================

    def export_to_tts(self) -> Dict[str, Any]:
        """
        导出TTS物品

        Returns:
            dict: 包含盒子JSON和日志信息的字典
        """
        try:
            self._add_log("开始导出TTS物品...")

            # 1. 使用盒子模板创建最终导出文件对象
            box_template = self._read_template("Box.json")
            if not box_template:
                return {"success": False, "logs": self.logs, "error": "无法读取盒子模板"}

            # 2. 设置盒子信息
            meta_info = self.content_package.get("meta", {})
            box_name = meta_info.get("name", "未命名内容包")
            box_description = meta_info.get("description", "")

            # 设置盒子封面
            if meta_info.get('banner_box_url', ''):
                box_template["ObjectStates"][0]["CustomMesh"]["DiffuseURL"] = meta_info.get('banner_box_url', '')

            # 设置盒子昵称和描述
            box_template["ObjectStates"][0]["Nickname"] = box_name
            box_template["ObjectStates"][0]["Description"] = f"{box_description} - 由阿卡姆印牌姬生成"

            self._add_log(f"设置盒子信息: {box_name}")

            # 3. 处理每张卡牌
            contained_objects = []
            cards = self.content_package.get("cards", [])

            self._add_log(f"找到 {len(cards)} 张卡牌")

            for i, card_info in enumerate(cards):
                try:
                    # 检查是否有front_url和back_url
                    front_url = card_info.get("front_url", "")
                    back_url = card_info.get("back_url", "")

                    # 支持本地文件路径（file:///开头）
                    if not front_url or not back_url:
                        self._add_log(f"跳过卡牌 {i + 1}: 缺少图片URL（需要本地图片或云端图片）")
                        continue

                    if card_info.get('layout_image_dirty'):
                        self._add_log(f"编排变动后尚未更新卡图，沿用现有地址：{card_info.get('filename')}")
                    # 读取卡牌JSON信息
                    card_filename = card_info.get("filename", "")
                    if not card_filename:
                        self._add_log(f"跳过卡牌 {i + 1}: 缺少文件名")
                        continue

                    card_data = self._read_tts_card(card_filename)
                    if not card_data:
                        self._add_log(f"跳过卡牌 {i + 1}: 无法读取卡牌数据")
                        continue

                    # 创建卡牌对象
                    card_object = self._create_card_object(card_data, front_url, back_url, i + 1)
                    if card_object:
                        contained_objects.append(card_object)
                        copies = max(1, min(999, int(card_data.get('quantity') or 1)))
                        for _ in range(1, copies):
                            contained_objects.append({**card_object, 'GUID': self._generate_guid()})

                        # 记录图片类型
                        image_type = "云端图片" if front_url.startswith('http') else "本地图片"
                        self._add_log(f"成功处理卡牌: {card_data.get('name', '未知卡牌')} ({image_type})")

                except Exception as e:
                    self._add_log(f"处理卡牌 {i + 1} 时出错: {e}")
                    continue

            if not contained_objects:
                return {"success": False, "logs": self.logs.copy(),
                        "error": "没有可导出的 TTS 卡牌，请检查卡牌文件及正反面图片地址"}

            # 4. 将卡牌对象添加到盒子中
            box_template["ObjectStates"][0]["ContainedObjects"] = contained_objects

            self._add_log(f"成功处理 {len(contained_objects)} 张卡牌")

            self._add_log("TTS导出成功完成")
            return {
                "success": True,
                "box_json": box_template,
                "logs": self.logs.copy()
            }

        except Exception as e:
            self._add_log(f"导出TTS物品失败: {e}")
            return {
                "success": False,
                "logs": self.logs.copy(),
                "error": str(e)
            }

    def _clean_name(self, name: str) -> str:
        """清理卡牌名称，移除特殊标记"""
        return name.replace("🏅", "").replace("<独特>", "").strip()

    def _create_card_object(self, card_data: Dict[str, Any], front_url: str, back_url: str,
                            card_index: int) -> Optional[Dict[str, Any]]:
        """
        创建卡牌对象
        Args:
            card_data: 卡牌JSON数据
            front_url: 正面图片URL
            back_url: 背面图片URL
            card_index: 卡牌索引
        Returns:
            dict: 卡牌对象，失败时返回None
        """
        try:
            # 判断卡牌类型
            card_type = card_data.get("type", "")
            card_class = card_data.get("class", "")
            is_investigator = card_type == "调查员"

            # 定义需要使用act.json模板的卡牌类型
            act_card_types = {"密谋卡", "密谋卡-大画", "场景卡", "场景卡-大画"}
            is_act_card = card_type in act_card_types
            # 选择模板
            if is_investigator:
                template_name = "Investigator.json"
            elif card_type in ('调查员小卡', '遭遇小卡'):
                template_name = "InvestigatorMini.json"
            elif is_act_card:
                template_name = "Act.json"
            else:
                template_name = "General.json"
            print(card_type + ' - ' + template_name)

            template = self._read_template(template_name)
            if not template:
                self._add_log(f"无法读取模板文件: {template_name}")
                return None

            # 生成GUID和CustomDeck ID
            guid = self._generate_guid()
            custom_deck_id = self._generate_custom_deck_id()
            card_id = int(f"{custom_deck_id}00")  # CardID设置为CustomDeck+00

            # 设置卡牌信息
            card_name = self._clean_name(card_data.get("name", ""))
            card_subtitle = card_description(card_data)

            template["GUID"] = guid
            template["Nickname"] = card_name
            template["Description"] = card_subtitle
            template["CardID"] = card_id

            # 设置标签
            tags = self._get_card_tags(card_type, card_class)
            template["Tags"] = tags

            # 设置图片URL - 先移除默认的CustomDeck条目，然后添加新的
            template["CustomDeck"] = {}
            template["CustomDeck"][custom_deck_id] = {
                "FaceURL": front_url,
                "BackURL": back_url,
                "NumWidth": 1,
                "NumHeight": 1,
                "BackIsHidden": True,
                "UniqueBack": is_investigator,
                "Type": 0
            }

            # 统一使用后端生成器实时生成 GMNotes 与 LuaScript（忽略旧的 tts_script 字段）
            try:
                result = self.tts_generator.generate(card_data)
                template["GMNotes"] = result.get("GMNotes", "")
                lua_script = result.get("LuaScript", "")
                if lua_script:
                    template["LuaScript"] = lua_script
            except Exception as gen_err:
                self._add_log(f"生成TTS脚本失败: {gen_err}")

            return template

        except Exception as e:
            self._add_log(f"创建卡牌对象失败: {e}")
            return None

    # ==================== ArkhamDB导出功能 ====================

    def export_to_arkhamdb(self, output_path: str = None, use_build_code: bool = False,
                           incremental: Optional[BuildExport] = None) -> Dict[str, Any]:
        """
        导出为ArkhamDB格式
        Args:
            output_path: 输出文件路径，如果不指定则自动生成
            use_build_code: True 时导出 arkham.build 自定义内容（code=build_code, pack_code=slug）
        Returns:
            dict: 包含导出结果和日志信息的字典
        """
        try:
            mode_label = "arkham.build" if use_build_code else "ArkhamDB"
            self._add_log(f"开始导出{mode_label}格式...")
            # 生成包代码
            pack_code = self._get_pack_code(use_build_code)
            self._add_log(f"包代码: {pack_code}")
            # 本地卡图 base（如 ArkhamHorror 的 http://localhost:8080/img/arkham）
            image_base = ""
            if use_build_code:
                image_base = (self.content_package.get("meta", {}).get("arkhambuild_image_base") or "").strip()
                if image_base:
                    self._add_log(f"本地卡图 base: {image_base}")
            signature_to_investigator = {}  # 签名卡ID -> 调查员ID的映射
            customization_text_map = {}  # 绑定卡脚本ID -> 定制卡正文

            cards = self.content_package.get("cards", [])

            # arkham.build 链路：确保每张卡有 build_code（:slug:NNN），并建立 script_id -> build_code 映射
            script_id_to_build_code = {}
            if use_build_code:
                script_id_to_build_code = self._prepare_build_codes(cards, pack_code, incremental=incremental)

            def read_card(name):
                if incremental and name in incremental.sources:
                    return incremental.sources[name]
                return self._read_card_json(name)

            investigator_signatures = {}

            # 平行调查员映射：subtype=平行 的调查员 → 同名的非平行调查员（用于 alternate_of）
            parallel_investigator_map = {}
            if use_build_code:
                base_by_name = {}
                parallel_entries = []
                for card_meta in cards:
                    card_filename = card_meta.get("filename", "")
                    if not card_filename:
                        continue
                    cd = read_card(card_filename)
                    if not cd or cd.get("type") != "调查员":
                        continue
                    code = str(cd.get("build_code") or "").strip()
                    if not code:
                        continue
                    clean_name = re.sub(r'^<[^>]*>', '', str(cd.get("name", ""))).strip()
                    if cd.get("subtype") == "平行":
                        parallel_entries.append((code, clean_name))
                    else:
                        base_by_name.setdefault(clean_name, code)
                for pcode, pname in parallel_entries:
                    base = base_by_name.get(pname)
                    if base and base != pcode:
                        parallel_investigator_map[pcode] = base
                        self._add_log(f"  平行调查员映射: {pcode} -> {base}")

            # 进阶/替换签名卡是可选项：只保留 restrictions，不进 deck_requirements
            optional_signature_codes = set()
            for card_meta in cards:
                card_filename = card_meta.get("filename", "")
                if not card_filename:
                    continue
                cd = read_card(card_filename)
                if not cd:
                    continue
                variant = str(cd.get("signature_variant") or "").strip()
                if variant in ("进阶", "替换"):
                    code = str(cd.get("build_code") or "").strip()
                    if code:
                        optional_signature_codes.add(code)
                        self._add_log(f"  可选签名卡({variant}): {code}")

            self._add_log(f"第一遍扫描：查找调查员的签名卡...")

            for card_meta in cards:
                card_filename = card_meta.get("filename", "")
                if not card_filename:
                    continue

                card_data = read_card(card_filename)
                if not card_data:
                    continue

                # 只处理调查员卡
                if card_data.get("type") == "调查员":
                    try:
                        investigator_id = self._extract_gmnotes_id(card_data)
                        gm_notes = self._parse_gmnotes(card_data)
                        signatures = gm_notes.get('signatures', [])

                        if signatures and len(signatures) > 0:
                            signature_dict = signatures[0]  # 取第一个签名卡组
                            investigator_signatures[card_filename] = list(signature_dict)
                            for sig_id in signature_dict.keys():
                                if use_build_code:
                                    inv_bc = script_id_to_build_code.get(investigator_id) or (
                                        card_data.get('build_code') or investigator_id
                                    )
                                    sig_bc = script_id_to_build_code.get(sig_id) or sig_id
                                    self._assign_signature_owner(
                                        signature_to_investigator, sig_bc, inv_bc, parallel_investigator_map
                                    )
                                else:
                                    signature_to_investigator[sig_id] = investigator_id
                                    self._add_log(f"  找到签名卡映射: {sig_id} -> {investigator_id}")
                    except Exception as e:
                        self._add_log(f"  处理调查员签名卡时出错: {e}")

            self._add_log(f"签名卡映射完成，共找到 {len(signature_to_investigator)} 张签名卡")

            # 签名卡组：进阶/替换卡 → 其基础签名卡（deck_requirements 的替代 code）
            # 并由基础签名卡反推归属调查员，自动补 restrictions。
            code_by_filename = {}
            for card_meta in cards:
                card_filename = card_meta.get("filename", "")
                if not card_filename:
                    continue
                cd = read_card(card_filename)
                if not cd:
                    continue
                code = str(cd.get("build_code") or "").strip()
                if code:
                    code_by_filename[card_filename] = code
            signature_alt_map = {}
            _alt_inv_log = []
            for card_meta in cards:
                card_filename = card_meta.get("filename", "")
                if not card_filename:
                    continue
                cd = read_card(card_filename)
                if not cd:
                    continue
                base_path = str(cd.get("signature_base") or "").strip()
                code = str(cd.get("build_code") or "").strip()
                if not base_path or not code:
                    continue
                base_code = code_by_filename.get(base_path) or base_path
                signature_alt_map.setdefault(base_code, []).append(code)
                inv = signature_to_investigator.get(base_code)
                if inv and code not in signature_to_investigator:
                    signature_to_investigator[code] = inv
                _alt_inv_log.append((base_code, code, inv))
            for base_code, code, inv in _alt_inv_log:
                self._add_log(
                    f"  签名卡替代: {base_code} <- {code}" + (f"（归属 {inv}）" if inv else "（未找到基础签名归属）")
                )

            # 第二遍扫描：收集定制卡绑定（所有卡牌可作为绑定目标）
            self._add_log("第二遍扫描：收集定制卡绑定 → customization_text 映射...")
            for card_meta in cards:
                card_filename = card_meta.get("filename", "")
                if not card_filename:
                    continue
                card_data = read_card(card_filename)
                if not card_data or card_data.get('type') != '定制卡':
                    continue
                try:
                    tcfg = (card_data or {}).get('tts_config') or {}
                    bind_path = ((tcfg.get('custom') or {}).get('bind') or {}).get('path')
                    if not isinstance(bind_path, str) or not bind_path:
                        # 未绑定的定制卡：按普通卡处理，不注入 customization_text
                        continue
                    if not self.workspace_manager._is_path_in_workspace(bind_path):
                        self._add_log(f"  跳过定制卡绑定：路径不在工作空间内 {bind_path}")
                        continue
                    base_json = read_card(bind_path)
                    if not base_json:
                        self._add_log(f"  跳过定制卡绑定：找不到绑定卡 {bind_path}")
                        continue
                    # 提取绑定卡脚本ID（与后端一致的规则）
                    base_id = self.tts_generator.extract_script_id_from_card_json(base_json)
                    if not base_id:
                        self._add_log(f"  跳过定制卡绑定：无法解析脚本ID {bind_path}")
                        continue
                    # arkham.build 链路：customization_text 以 build_code 为键
                    if use_build_code:
                        map_key = script_id_to_build_code.get(base_id) or (base_json.get('build_code') or base_id)
                    else:
                        map_key = base_id
                    # 冲突策略：仅保留首个，后续告警
                    if map_key in customization_text_map:
                        self._add_log(f"⚠️ 警告：存在多个定制卡同时绑定 {map_key}，仅采用首个")
                        continue
                    body = (card_data or {}).get('body', '') or ''
                    customization_text_map[map_key] = body
                    self._add_log(f"  映射 customization_text：{map_key} ← 定制卡 [{card_data.get('name', '')}]")
                except Exception as e:
                    self._add_log(f"  处理定制卡绑定失败：{e}")

            # 转换卡牌
            converted_cards = []
            failed_cards: List[Dict[str, Any]] = []
            cards = self.content_package.get("cards", [])
            encounter_sets = self.content_package.get("encounter_sets", [])

            self._add_log(f"开始处理 {len(cards)} 张卡牌...")

            for i, card_meta in enumerate(cards):
                try:
                    # 读取卡牌原始数据
                    card_filename = card_meta.get("filename", "")
                    if not card_filename:
                        self._add_log(f"✗ 跳过卡牌 {i + 1}: 缺少文件名")
                        continue

                    card_data = read_card(card_filename)
                    if not card_data:
                        self._add_log(f"✗ 跳过卡牌 {i + 1}: 无法读取卡牌数据")
                        continue

                    # 定制卡只是文本片段：已通过绑定注入到基础卡的 customization_text，
                    # 不再作为独立卡牌导出（否则 build 里会多出一张不能打的卡）
                    if card_data.get("type") == "定制卡":
                        bind = (((card_data.get("tts_config") or {}).get("custom") or {}).get("bind") or {}).get("path")
                        if bind:
                            self._add_log(
                                f"↷ 跳过定制卡 {card_data.get('name', '')}：已绑定 {bind}，正文作为 customization_text 注入"
                            )
                            continue

                    if incremental:
                        # 只纳入这张卡实际引用的关系。绑定卡、可选签名、重印和
                        # 平行调查员发生改变时，关联卡的 JSON 也要重新转换。
                        code = code_by_filename[card_filename]
                        owner = signature_to_investigator.get(code)
                        signatures = []
                        for sid in investigator_signatures.get(card_filename, []):
                            sig = script_id_to_build_code.get(sid, sid)
                            signatures.append((sig, sig in optional_signature_codes, signature_alt_map.get(sig)))
                        encounter = card_data.get('encounter_group')
                        key = digest([
                            JSON_VERSION, incremental.hashes[card_filename], card_meta, pack_code, image_base,
                            owner, parallel_investigator_map.get(owner), parallel_investigator_map.get(code),
                            customization_text_map.get(code), signatures,
                            code_by_filename.get(str(card_data.get('duplicate_of') or '').strip()),
                            [e.get('code') for e in encounter_sets if encounter and e.get('name') == encounter],
                        ])
                        cached = incremental.reuse(card_filename, key)
                        if cached is not None:
                            converted_cards.extend(cached)
                            continue

                    # 使用Card2ArkhamDBConverter转换卡牌
                    converter = Card2ArkhamDBConverter(
                        card_data=card_data,
                        card_meta=card_meta,
                        pack_code=pack_code,
                        encounter_sets=encounter_sets,
                        workspace_manager=self.workspace_manager,
                        signature_to_investigator=signature_to_investigator,
                        customization_text_map=customization_text_map,
                        use_build_code=use_build_code,
                        script_id_to_build_code=script_id_to_build_code,
                        image_base=image_base,
                        parallel_investigator_map=parallel_investigator_map,
                        optional_signature_codes=optional_signature_codes,
                        signature_alt_map=signature_alt_map,
                        code_by_filename=code_by_filename
                    )
                    converted_card = converter.convert()
                    if incremental:
                        incremental.converted(card_filename, key, converted_card)
                    converted_cards.extend(converted_card)

                    # 记录成功信息
                    card_name = card_data.get("name", "未知卡牌")
                    image_info = self._get_image_info(card_meta)
                    self._add_log(f"✓ 成功转换卡牌: {card_name} {image_info}")

                except Exception as e:
                    card_name = "?"
                    try:
                        card_name = (card_data or {}).get("name") or "?"
                    except Exception:
                        pass
                    failed_cards.append({"index": i + 1, "name": card_name, "error": str(e)})
                    self._add_log(f"✗ 转换卡牌 {i + 1} 失败（{card_name}）: {e}")
                    continue

            # 构建ArkhamDB格式数据
            arkhamdb_data = self._build_arkhamdb_data(pack_code, converted_cards, use_build_code=use_build_code)

            if not output_path:
                output_path = self._generate_output_path(use_build_code)
            stats = {}
            if incremental:
                if failed_cards:
                    raise ValueError("部分卡牌转换失败，已保留上次导出：" +
                                     "、".join(f"{c['name']}({c['error']})" for c in failed_cards))
                if incremental.changed and not image_base:
                    self._validate_image_urls({"data": {"cards": incremental.changed}})
                stats = incremental.save(arkhamdb_data)
                self._add_log(f"JSON 转换 {stats['converted']} 张，复用 {stats['reused']} 张，"
                              f"移除 {stats['removed']} 张。" + ("已更新文件" if stats["written"] else "内容未变，未写入"))
            else:
                if use_build_code:
                    self._validate_image_urls(arkhamdb_data)
                self._save_arkhamdb_file(arkhamdb_data, output_path)

            self._add_log(f"成功导出{mode_label}格式文件: {output_path}")
            self._add_log(f"导出数组共 {len(converted_cards)} 条记录")
            if failed_cards:
                self._add_log(
                    f"⚠️ 有 {len(failed_cards)} 张卡牌转换失败并从导出中缺失："
                    + "、".join(f"{c['name']}({c['error']})" for c in failed_cards)
                )

            return {
                "success": True,
                # 有卡转换失败 → 明确回报，前端可以标红（不再静默少卡）
                "failed_cards": failed_cards,
                "json_stats": stats,
                "arkhamdb_data": arkhamdb_data,
                "output_path": output_path,
                "logs": self.logs.copy()
            }

        except Exception as e:
            error_msg = f"导出ArkhamDB格式失败: {e}"
            self._add_log(error_msg)
            return {
                "success": False,
                "logs": self.logs.copy(),
                "error": error_msg
            }

    def _extract_gmnotes_id(self, card_data: Dict[str, Any]) -> str:
        """从卡牌数据中提取GMNotes的ID（v2 优先，回退旧数据）"""
        try:
            tcfg = card_data.get('tts_config') or {}
            if isinstance(tcfg, dict) and str(tcfg.get('version', '')).lower() == 'v2':
                result = self.tts_generator.generate(card_data)
                gm = result.get('GMNotes', '')
                if gm:
                    import json
                    gmj = json.loads(gm)
                    return gmj.get('id', '')
        except Exception:
            pass
        # 旧数据回退
        tts_script = card_data.get("tts_script", {})
        gm_notes = tts_script.get("GMNotes", "")
        if not gm_notes:
            return ""
        try:
            import json
            gm_data = json.loads(gm_notes)
            return gm_data.get("id", "")
        except:
            import re
            id_match = re.search(r'"id"\s*:\s*"([^"]+)"', gm_notes)
            return id_match.group(1) if id_match else ""

    def _parse_gmnotes(self, card_data: Dict[str, Any]) -> Dict[str, Any]:
        """解析GMNotes为字典（v2 优先，回退旧数据）"""
        try:
            tcfg = card_data.get('tts_config') or {}
            if isinstance(tcfg, dict) and str(tcfg.get('version', '')).lower() == 'v2':
                result = self.tts_generator.generate(card_data)
                gm = result.get('GMNotes', '')
                if gm:
                    import json
                    return json.loads(gm)
        except Exception:
            pass
        # 旧数据回退
        tts_script = card_data.get("tts_script", {})
        gm_notes = tts_script.get("GMNotes", "")
        if not gm_notes:
            return {}
        try:
            import json
            return json.loads(gm_notes)
        except:
            return {}

    def _get_pack_code(self, use_build_code: bool = False) -> str:
        """获取或生成包代码

        arkham.build 链路：pack_code 使用内容包的 slug（稳定人类可读码），
        而非 meta.code（UUID）。
        """
        meta = self.content_package.get("meta", {})
        if use_build_code:
            slug = meta.get("slug", "")
            if slug:
                return slug
            self._add_log("⚠️ 内容包缺少 slug，回退使用 meta.code 作为 pack_code")
        pack_code = meta.get("code", "")
        if not pack_code:
            pack_code = str(uuid.uuid4())[:8]
        return pack_code

    def _get_image_info(self, card_meta: Dict[str, Any]) -> str:
        """获取图片信息字符串"""
        front_url = card_meta.get("front_url", "")
        back_url = card_meta.get("back_url", "")

        info = []
        if front_url:
            info.append(f"正面:{'本地' if front_url.startswith('file://') else '云端'}")
        if back_url:
            info.append(f"背面:{'本地' if back_url.startswith('file://') else '云端'}")

        return f"(图片: {', '.join(info)})" if info else "(无图片)"

    def _build_arkhamdb_data(self, pack_code: str, cards: List[Dict[str, Any]], use_build_code: bool = False) -> Dict[str, Any]:
        """构建ArkhamDB/arkham.build格式数据"""
        meta_info = self.content_package.get("meta", {})

        # meta.code 保持内容包 UUID；arkham.build 链路下 pack_code 是 slug
        meta_code = meta_info.get("code", "") or pack_code

        pack_entry = {
            "code": pack_code,
            "name": meta_info.get("name", "Unknown"),
        }
        if not use_build_code:
            pack_entry["date_release"] = datetime.now().strftime('%Y-%m-%d')
        # arkham.build 的自制内容列表用 data.packs[0].icon_url 显示封面
        # （fan-made-content-preview.tsx: project.data.packs[0]?.icon_url）
        pack_icon = meta_info.get("icon_url") or meta_info.get("banner_url") or ""
        if pack_icon:
            pack_entry["icon_url"] = pack_icon

        arkhamdb_result = {
            "meta": {
                "code": meta_code,
                "name": meta_info.get("name", "Unknown"),
                "description": meta_info.get("description", ""),
                "author": meta_info.get("author", "Unknown"),
                "language": meta_info.get("language", "zh"),
                "external_link": meta_info.get("external_link", ""),
                "banner_url": meta_info.get("banner_url", ""),
                "types": meta_info.get("types", []),
                "status": meta_info.get("status", "final"),
                "date_updated": datetime.now().isoformat() + 'Z',
                "generator": "Arkham Card Maker v3.4.1"
            },
            "data": {
                "cards": cards,
                "encounter_sets": [],
                "packs": [pack_entry]
            }
        }

        # 构建遭遇组数据
        encounter_sets = self.content_package.get("encounter_sets", [])
        arkhamdb_encounter_sets = []

        for encounter_set in encounter_sets:
            encounter_data = {
                "code": encounter_set.get("code"),
                "name": encounter_set.get("name")
            }

            # 如果存在icon_url，添加到数据中
            if encounter_set.get("icon_url"):
                encounter_data["icon_url"] = encounter_set["icon_url"]

            arkhamdb_encounter_sets.append(encounter_data)

        # 设置encounter_sets
        arkhamdb_result["data"]["encounter_sets"] = arkhamdb_encounter_sets
        # 兼容旧 ArkhamDB 导出：保留顶层 encounter_sets（arkham.build 会忽略多余键）
        if not use_build_code:
            arkhamdb_result["encounter_sets"] = arkhamdb_encounter_sets

        return arkhamdb_result

    def _extract_card_number_int(self, card_data: Dict[str, Any]) -> int:
        """从 card_number 提取整数编号，失败返回 0"""
        cn = str(card_data.get("card_number", "") or "")
        m = re.search(r'\d+', cn)
        return int(m.group()) if m else 0

    def _format_build_code(self, slug: str, n: int) -> str:
        """生成 build_code（格式集中于此）。

        使用 `:slug:NNN`（前导冒号 + 中间冒号）——这是 ArkhamHorror 内置 Homebrew
        的必需格式：前端 `cardImgPath` 等用正则 `/^:(.+):([^:]+)$/` 解析卡图/遭遇组
        路径，无冒号会回退到官方 cards/ 目录导致卡图不显示。
        （代价：arkham.build 的 deck_requirements/restrictions 解析需配合
        arkham.build 侧的冒号 code 支持，见 arkhambuild-workflow.md。）
        """
        return f":{slug}:{n:03d}"

    def _assign_signature_owner(self, mapping: Dict[str, str], sig_code: str,
                                inv_code: str, parallel_map: Dict[str, str]) -> None:
        """分配签名卡归属。

        普通版与平行版共用同一张签名卡时，签名卡 restrictions 优先指向**非平行**
        调查员；平行调查员通过 `alternate_of` 自动继承访问权（arkham.build 的
        filterRequired 逻辑）。
        """
        existing = mapping.get(sig_code)
        prefer_non_parallel = inv_code not in parallel_map
        existing_is_parallel = existing in parallel_map
        if existing is None or (prefer_non_parallel and existing_is_parallel):
            mapping[sig_code] = inv_code
            self._add_log(f"  找到签名卡映射: {sig_code} -> {inv_code}")
        else:
            self._add_log(f"  共享签名保持: {sig_code} -> {existing}（{inv_code} 经 alternate_of 继承）")

    def _prepare_build_codes(self, cards: List[Dict[str, Any]], slug: str, force: bool = False,
                             incremental: Optional[BuildExport] = None) -> Dict[str, str]:
        """arkham.build 链路：解析包内 build_code，不修改源卡

        Args:
            force: True 时覆盖已有 build_code（按 slug + 现有 card_number 重算）

        Returns:
            Dict[str, str]: script_id -> build_code 映射（用于签名卡/定制卡绑定翻译）
        """
        mapping = {}
        seen = {}
        for i, card_meta in enumerate(cards):
            filename = card_meta.get("filename", "")
            if not filename:
                if incremental:
                    raise ValueError(f"第 {i + 1} 张卡缺少文件名")
                continue
            card_data = self._read_card_json(filename)
            if not card_data:
                if incremental:
                    raise ValueError(f"无法读取 {filename}，请恢复文件或从包中移除该卡")
                continue
            build_code = str(card_data.get("build_code") or "").strip()
            if force or not build_code:
                n = self._extract_card_number_int(card_data) or (i + 1)
                build_code = self._format_build_code(slug, n)
                if card_data.get('type') == '调查员小卡':
                    build_code += 'm'
                card_data["build_code"] = build_code
            if force:
                if build_code in seen:
                    raise ValueError(f"编号 {build_code} 重复：{seen[build_code]} 和 {filename}")
                card_meta.setdefault('layout', {})['build_code'] = build_code
            if incremental:
                if build_code in seen:
                    raise ValueError(f"编号 {build_code} 重复：{seen[build_code]} 和 {filename}")
                incremental.remember(filename, card_data)
            # 查重
            if build_code in seen:
                self._add_log(f"⚠️ build_code 重复: {seen[build_code]} 与 {filename} 同为 {build_code}")
            else:
                seen[build_code] = filename
            # script_id -> build_code
            try:
                sid = self.tts_generator.extract_script_id_from_card_json(card_data)
            except Exception:
                sid = ""
            if sid:
                mapping[sid] = build_code
        return mapping

    def _validate_image_urls(self, arkhamdb_data: Dict[str, Any]) -> None:
        """arkham.build 链路：校验图片 URL 可公开访问，本地/失效链接给出警告"""
        try:
            import requests
        except ImportError:
            self._add_log("⚠️ 未安装 requests，跳过图片 URL 可访问性校验")
            return
        cards = arkhamdb_data.get("data", {}).get("cards", [])
        urls = []
        for card in cards:
            for key in ("image_url", "thumbnail_url", "back_image_url", "back_thumbnail_url"):
                v = card.get(key)
                if isinstance(v, str) and v:
                    urls.append((card.get("code", "?"), key, v))
        if not urls:
            self._add_log("ℹ️ 无卡图 URL，导出后卡图将为空")
            return
        checked = set()
        for code, key, url in urls:
            if url in checked:
                continue
            checked.add(url)
            if url.startswith("file://"):
                self._add_log(f"⚠️ [{code}] {key} 为本地 file:// 链接，arkham.build 无法访问，请先上传图床")
                continue
            if not url.startswith(("http://", "https://")):
                self._add_log(f"⚠️ [{code}] {key} 非 http(s) 链接: {url}")
                continue
            try:
                resp = requests.head(url, timeout=5, allow_redirects=True)
                if resp.status_code >= 400:
                    self._add_log(f"⚠️ [{code}] {key} 不可访问 (HTTP {resp.status_code}): {url}")
            except Exception:
                self._add_log(f"⚠️ [{code}] {key} 校验失败（可能网络受限）: {url}")

    def export_to_arkhambuild(self, output_path: str = None, export_avif: bool = True) -> Dict[str, Any]:
        """导出为 arkham.build 自定义内容 JSON（code=build_code，pack_code=slug）

        Args:
            output_path: 输出文件路径，不指定则自动生成
            export_avif: 是否同时导出 AVIF 卡图（默认 True）
        """
        with export_lock:
            self.logs = []
            try:
                output_path = output_path or self._generate_output_path()
                state = BuildExport(output_path)
                result = self.export_to_arkhamdb(output_path, use_build_code=True, incremental=state)
                if result.get("success") and export_avif:
                    try:
                        avif = export_images(self, state=state)
                    except Exception as exc:
                        raise ValueError(f'JSON 已就绪，卡图未全部导出。请修复后再次导出以重试。{exc}') from exc
                    result.update(avif=avif, avif_files=avif["saved_files"], logs=self.logs.copy())
                return result
            except Exception as exc:
                self._add_log(f"导出失败：{exc}")
                return {"success": False, "error": str(exc), "logs": self.logs.copy()}

    def regenerate_build_codes(self) -> Dict[str, Any]:
        """按 slug + 现有 card_number 重新生成所有卡的 build_code 并保存到包内

        用于内容包改了 slug 后，把已有 build_code 刷新为 `:<slug>:<NNN>`。
        """
        try:
            self.logs = []
            slug = self._get_pack_code(True)
            cards = self.content_package.get("cards", [])
            self._add_log(f"开始按 slug={slug} 重新生成 build_code...")
            from copy import deepcopy
            cards = deepcopy(cards)
            self._prepare_build_codes(cards, slug, force=True)
            self._persist_entries(cards)
            self._add_log(f"完成，共处理 {len(cards)} 张卡")
            return {"success": True, "logs": self.logs}
        except Exception as e:
            self._add_log(f"重新生成 build_code 失败: {e}")
            return {"success": False, "error": str(e), "logs": self.logs}

    def export_avif_cards(self, output_dir: str = 'avif_cards', quality: int = 90) -> Dict[str, Any]:
        """按 slug 生成有变化或缺失的 AVIF 卡图。"""
        with export_lock:
            self.logs = []
            try:
                result = export_images(self, output_dir=output_dir, quality=quality)
                return {**result, "logs": self.logs.copy()}
            except Exception as exc:
                self._add_log(f"导出 AVIF 失败：{exc}")
                return {"success": False, "error": str(exc), "logs": self.logs.copy()}

    def _generate_output_path(self, use_build_code: bool = True) -> str:
        """生成输出文件路径"""
        pack_name = self.content_package.get("meta", {}).get("name", "Unknown")
        safe_name = "".join(c for c in pack_name if c.isalnum() or c in (' ', '-', '_')).strip()
        suffix = 'arkhambuild' if use_build_code else 'arkhamdb'
        return self.workspace_manager._get_absolute_path(f"ContentPackage/{safe_name}_{suffix}.json")

    def _save_arkhamdb_file(self, data: Dict[str, Any], output_path: str) -> None:
        """保存ArkhamDB格式文件"""
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def get_encounter_groups_from_package(self) -> List[Dict[str, Any]]:
        """
        从内容包中获取所有遭遇组图片

        Returns:
            List[Dict]: 遭遇组列表，每个元素包含 name、base64 和 relative_path 字段
        """
        try:
            self._add_log("开始获取内容包中的遭遇组...")

            encounter_groups = {}  # 使用字典来去重，key为遭遇组名称
            icons = IconStore(self.workspace_manager)

            # 遍历内容包中的所有卡牌
            cards = self.content_package.get("cards", [])
            self._add_log(f"扫描 {len(cards)} 张卡牌以查找遭遇组...")

            for i, card_info in enumerate(cards):
                try:
                    # 读取卡牌JSON数据
                    card_filename = card_info.get("filename", "")
                    if not card_filename:
                        continue

                    card_data = self._read_card_json(card_filename)
                    if not card_data:
                        continue

                    # 获取遭遇组名称
                    encounter_group = card_data.get("encounter_group", "")
                    if not encounter_group:
                        continue

                    # 如果这个遭遇组已经处理过，跳过
                    if encounter_group in encounter_groups:
                        continue

                    # 获取遭遇组图片的base64数据
                    path = icons.resolve('encounter', {'encounter_group': encounter_group})
                    relative = icons.key(path) if path else ''
                    encounter_group_base64 = ''
                    if path:
                        if path.suffix.lower() == '.svg':
                            encounter_group_base64 = png_url(read_svg(path))
                        else:
                            encounter_group_base64 = self.workspace_manager.get_image_as_base64(relative)

                    # 添加到结果中
                    encounter_groups[encounter_group] = {
                        "name": encounter_group,
                        "base64": encounter_group_base64,
                        "relative_path": relative
                    }

                    self._add_log(f"找到遭遇组: {encounter_group}")

                except Exception as e:
                    self._add_log(f"处理卡牌 {i + 1} 时出错: {e}")
                    continue

            # 转换为列表
            result = list(encounter_groups.values())
            self._add_log(f"成功获取 {len(result)} 个遭遇组")

            return result

        except Exception as e:
            self._add_log(f"获取遭遇组失败: {e}")
            return []

    def generate_card_numbering_plan(
            self,
            no_encounter_position: str = 'before',
            start_number: int = 1,
            footer_copyright: str = '',
            footer_icon_path: str = '',
            sort_options=None
    ) -> Dict[str, Any]:
        """
        生成卡牌编号方案

        Args:
            no_encounter_position: 无遭遇组卡牌的位置，'before' 或 'after'
            start_number: 起始序号
            footer_copyright: 底部版权信息
            footer_icon_path: 底标图标路径

        Returns:
            Dict: {
                'success': bool,
                'numbering_plan': List[Dict] - 编号方案列表,
                'logs': List[str] - 日志信息
            }
        """
        try:
            self.logs = []
            self._add_log("开始生成卡牌编号方案...")

            # 获取卡牌列表
            cards = self.content_package.get('cards', [])
            if not cards:
                return {
                    'success': False,
                    'error': '内容包中没有卡牌',
                    'logs': self.logs
                }

            self._add_log(f"找到 {len(cards)} 张卡牌")

            keys, _, _ = card_numbering.parse_sort(sort_options)
            # 读取所有卡牌数据
            cards_data = []
            for card_meta in cards:
                filename = card_meta.get('filename', '')
                if not filename:
                    continue

                card_data = self._read_card_json(filename)
                if card_data:
                    # 编排只看正面字段，避免预览时把全包插画和背面常驻内存。
                    card_data.pop('picture_base64', None)
                    card_data.pop('back', None)
                    card_data['filename'] = filename
                    cards_data.append(card_data)
                else:
                    raise ValueError(f'无法读取 {filename}，请先检查卡牌文件')

            if 'created' in keys:
                paths = [self.workspace_manager._get_absolute_path(c['filename']) for c in cards_data]
                times = card_numbering.file_birth_times(paths)
                for card, path in zip(cards_data, paths):
                    stamp = times.get(path)
                    if stamp is not None:
                        card['creation_source'] = 'file'
                    else:
                        stamp = card_numbering.stored_creation_time(card.get('created_at'))
                        card['creation_source'] = 'card' if stamp is not None else 'unknown'
                    card['file_created'] = stamp

            self._add_log(f"成功读取 {len(cards_data)} 张卡牌数据")

            # 获取遭遇组列表
            encounter_sets = self.content_package.get('encounter_sets', [])
            self._add_log(f"找到 {len(encounter_sets)} 个遭遇组")

            # 草稿新增的遭遇组尚未写入 encounter_sets，也要参与排序。
            encounter_sets = list(encounter_sets)
            names = {item['name'] for item in encounter_sets}
            for card in cards_data:
                group = card.get('encounter_group')
                if group and group not in names:
                    names.add(group)
                    encounter_sets.append({'name': group, 'order': len(encounter_sets)})

            # 生成编号方案
            numbering_plan = card_numbering.generate_numbering_plan(
                cards_data=cards_data,
                encounter_sets=encounter_sets,
                no_encounter_position=no_encounter_position,
                start_number=start_number,
                footer_copyright=footer_copyright,
                footer_icon_path=footer_icon_path,
                sort_options=sort_options
            )

            self._add_log(f"成功生成编号方案，共 {len(numbering_plan)} 张卡牌")

            return {
                'success': True,
                'numbering_plan': numbering_plan,
                'logs': self.logs
            }

        except Exception as e:
            self._add_log(f"生成编号方案失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'logs': self.logs
            }

    def _persist_entries(self, cards):
        updated = {**self.content_package, 'cards': cards}
        if self.package_path:
            if not self.package_path.endswith('.pack'):
                raise ValueError('编排只能保存到 .pack 文件')
            if not self.workspace_manager.save_file_content(
                    self.package_path, json.dumps(updated, ensure_ascii=False, indent=2)):
                raise ValueError('内容包保存失败')
        self.content_package.update(updated)
        self._index_entries()

    def apply_card_numbering(self, numbering_plan):
        """兼容原编号接口，仅更新包内条目，保留未参与编号的卡和其他元数据。"""
        try:
            entries = {name: entry for name, (entry, _) in self.entries.items()}
            revised = []
            for row in numbering_plan:
                name = row['filename']
                if name not in entries:
                    raise ValueError(f'卡牌不在内容包内或重复：{name}')
                entry = entries.pop(name)
                layout = {**(entry.get('layout') or {}),
                          **{k: row[k] for k in LAYOUT_FIELDS if row.get(k) is not None}}
                if 'card_number' in row and 'build_code' not in row:
                    layout.pop('build_code', None)
                revised.append({**entry, 'layout': layout})
            if not revised:
                raise ValueError('编号方案为空')
            self._persist_entries(revised + list(entries.values()))
            self._add_log(f'已保存 {len(revised)} 张卡的包内编排')
            return {'success': True, 'updated_count': len(revised), 'logs': self.logs}
        except Exception as exc:
            return {'success': False, 'error': str(exc), 'logs': self.logs}

    def export_to_pnp(
            self,
            export_params: Dict[str, Any],
            output_filename: str,
            mode: str = 'single_card',
            paper_size: str = 'A4',
            task_id: Optional[str] = None,
            log_callback=None
    ) -> Dict[str, Any]:
        """
        导出内容包为PNP PDF

        Args:
            export_params: 导出参数(传递给ExportHelper)
            output_filename: 输出PDF文件名
            mode: 导出模式，'single_card' 或 'print_sheet'
            paper_size: 纸张规格(仅在print_sheet模式下使用)，默认'A4'
            task_id: 任务ID，用于实时日志更新
            log_callback: 日志回调函数，用于实时更新日志

        Returns:
            Dict: {
                'success': bool,
                'output_path': str - 输出文件路径,
                'cards_exported': int - 导出的卡牌数量,
                'logs': List[str] - 日志信息
            }
        """
        try:
            self.logs = []
            self._add_log("开始导出PNP PDF...")

            # 获取内容包的卡牌列表
            cards = self.content_package.get('cards', [])
            if not cards:
                return {
                    'success': False,
                    'error': '内容包中没有卡牌',
                    'logs': self.logs
                }

            self._add_log(f"找到 {len(cards)} 张卡牌")

            # 构建输出路径
            output_path = self.workspace_manager._get_absolute_path(
                os.path.join('ContentPackage', output_filename)
            )
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            # 创建PNP导出器，传递日志回调
            pnp_exporter = PNPExporter(export_params, self.workspace_manager, task_id=task_id,
                                       log_callback=log_callback, card_reader=self._read_card_json)

            # 执行导出
            result = pnp_exporter.export_pnp(
                cards=cards,
                output_path=output_path,
                mode=mode,
                paper_size=paper_size
            )

            # 合并日志
            self.logs.extend(result.get('logs', []))

            if result.get('success'):
                self._add_log(f"PNP PDF导出成功: {output_path}")
                return {
                    'success': True,
                    'output_path': output_path,
                    'cards_exported': result.get('cards_exported', 0),
                    'logs': self.logs
                }
            else:
                self._add_log(f"PNP PDF导出失败: {result.get('error', 'Unknown error')}")
                return {
                    'success': False,
                    'error': result.get('error', 'Unknown error'),
                    'logs': self.logs
                }

        except Exception as e:
            self._add_log(f"导出PNP PDF失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'logs': self.logs
            }


if __name__ == '__main__':
    from bin.workspace_manager import WorkspaceManager

    os.chdir("../")

    workspace_manager = WorkspaceManager(r'C:\Users\xziyi\Desktop\arkham-homebrew-projects\EdgeOfTheEarth')

    content_package_manager = ContentPackageManager(
        content_package_data=json.loads(workspace_manager.get_file_content("ContentPackage/本地测试遭遇卡.pack")),
        workspace_manager=workspace_manager,
    )

    # 测试TTS导出
    print("=" * 50)
    print("测试TTS导出:")
    tts_result = content_package_manager.export_to_tts()
    if tts_result["success"]:
        print("TTS导出成功！")
    else:
        print("TTS导出失败！")
    print("=" * 50)

    # 测试ArkhamDB导出
    print("\n" + "=" * 50)
    print("测试ArkhamDB导出:")
    arkhamdb_result = content_package_manager.export_to_arkhamdb()
    if arkhamdb_result["success"]:
        print("ArkhamDB导出成功！")
        print(f"输出文件: {arkhamdb_result['output_path']}")
        print(f"导出卡牌数量: {len(arkhamdb_result['arkhamdb_data']['data']['cards'])}")
    else:
        print("ArkhamDB导出失败！")
        print(f"错误: {arkhamdb_result.get('error')}")
    print("=" * 50)

    # 测试获取所有遭遇组
    print(content_package_manager.get_encounter_groups_from_package())
    print("=" * 50)
