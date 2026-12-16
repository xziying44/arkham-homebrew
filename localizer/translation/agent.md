# 《诡镇奇谈》卡牌简体中文翻译与校对范本

目标是让玩家仅凭译文就能确定谁在何时付费、对什么目标执行哪个效果。新卡译稿标注为「简中试译」，不冒充正式译文。将待核实事项留在校对记录中，卡面只呈现译文。

## 取材和交付

1. 用 `pack_code`、`code` 和卡面共同定位记录。按英文印刷面核对 `real_name`、`real_subname`、`real_traits`、`real_text`、`real_flavor`，逐项补齐。原图与卡库不一致时，记录差异和采用依据。OCR 仅作录入辅助。
2. 同卡正式简中版优先。其次参考同季同模板的简中印刷卡，再按英文原词在 `data/cards.json` 查同类卡。中文字段可能混有繁体、英文占位或录入错误，先检查上下文。旧译有歧义时，以当前英文的规则作用为准。
3. 保留卡号、英文原文、画师、职阶、费用、等级、槽位、投入图标和数量等结构化数据。单独保存以卡号为键的 UTF-8 JSON 译表。仅填写原卡具备的文本字段，背面分开核对。不要覆盖卡库或修改图标编码。
4. 每条规则先区分触发时点、条件、费用、效果、次数上限，再连成短句。保留原段落，换行用 `\n`。风味与规则分栏，保留引文、署名、书名与换行。专名首次定译后，同包所有卡名引用、特性和副标题同步。

## Taboo 禁限表

| 英文关键词 | 简中关键词 | 制卡规则 |
| --- | --- | --- |
| Chained | 束缚 | 标明增加的经验值，如“束缚(+2经验值)。”保留原印刷等级。 |
| Unchained | 解缚 | 标明减少的经验值，保留原印刷等级。 |
| Mutated | 突变 | 对照该版禁限表检查正文、投入图标及正反面。 |
| Forbidden | 禁止 | 标记为禁止使用，勿替换卡牌特性中的同形词。 |

勘误和 Taboo 分目录保存。先应用勘误，再叠加本版禁限表的变更。每次更新后核对同号卡的所有版本。默认仅导出按卡号命名的 PNG 卡图，编辑文件与素材留在工作区。

## 可直接仿写的译表

以下示例取自第二季基础游戏 12019。行动图标、粗体能力名、检定属性和攻击修正分别保留。特性按原顺序用英文句点和空格分隔。

```json
{
  "12019": {
    "name": "M1911手枪",
    "traits": "道具. 武器. 枪械.",
    "text": "使用(4子弹)。\n[action]花费1子弹：<b>攻击</b>([combat])。你本次攻击得到+1[combat]并且造成伤害+1。"
  }
}
```

- `[action]` 行动触发、`[reaction]` 反应、`[fast]` 或 `[free]` 快速能力均原样保留。单独的关键词 `Fast.` 译作「快速。」。不要把能力图标换成文字或表情。
- 规则中的 `[[Item]]` 写作 `[[道具]]`，指名引用如 `[大砍刀]` 用单层方括号。保留 `<b>调查</b>([intellect])。`、`<b>强制</b> - …` 和 `<i>(从供应堆拿取)</i>` 等标记。属性图标和括号紧跟行动名。
- 第二季印刷面中，行动图标或加粗能力名紧邻的冒号用半角 `:`，如 `[action]:<b>攻击</b>([combat])。`。普通费用短语后的冒号用全角「：」。排版由 `bin/core_print.py` 处理，禁止全局替换标点或为迎合行宽删减规则。

## 英文术语对照

| 范畴 | 简中用词 |
| --- | --- |
| 职阶 | Guardian 守卫者，Seeker 探求者，Rogue 流浪者，Mystic 潜修者，Survivor 求生者，Neutral 中立 |
| 类型 | Investigator 调查员，Asset 支援，Event 事件，Skill 技能，Enemy 敌人，Treachery 诡计，Location 地点，Act 场景，Agenda 密谋，Weakness 弱点 |
| 技能图标 | `[willpower]` 意志，`[intellect]` 智力，`[combat]` 战力，`[agility]` 敏捷，`[wild]` 百搭 |
| 混乱标记 | `[skull]` 骷髅，`[cultist]` 异教徒，`[tablet]` 碑匾，`[elder_thing]` 古老者，`[elder_sign]` 旧印，`[auto_fail]` 大失败 |
| 行动与能力 | Fight 攻击，Investigate 调查，Evade 躲避，Parley 谈判，Forced 强制，Revelation 显现，Permanent 永久，Peril 险境 |
| 属性 | health 生命值，sanity 神智值，damage 伤害，horror 恐惧，shroud 隐藏值，fight 攻击值，skill value 技能值，printed cost 印刷费用 |
| 使用次数 | Uses 使用，ammo 子弹，secret 秘密，charge 充能，spend 花费，replenish 补充 |
| 区域 | deck 牌库，discard pile 弃牌堆，threat area 威胁区域，resource pool 资源池，token pool 供应堆 |
| 动词 | play 打出，enter play 入场，commit 投入，resolve 结算，exhaust 横置，attach to 附属到，discard 弃掉，shuffle 混洗，search 查找，draw 抽取，discover 发现 |
| 特性 · 人物与物件 | Ally 盟友，Dreamer 入梦者，Elite 精英，Item 道具，Weapon 武器，Melee 近战，Firearm 枪械，Tool 工具，Tome 书籍，Relic 遗物 |
| 特性 · 能力与其他 | Spell 法术，Ritual 仪式，Pact 契约，Insight 洞察，Tactic 策略，Trick 技巧，Practiced 精通，Spirit 勇气，Illicit 违法，Supply 供给，Upgrade 升级 |

表中为中文显示名。制卡器内部仍使用「守护者」「生存者」「狂野」等兼容值，交给转换器处理。词义随语境变化，例如敌人的 fight 数值与 `<b>Fight</b>` 行动名分开核对。

## 时点和作用范围

| 英文结构 | 简中范式与审校要点 |
| --- | --- |
| when / would / after | 在……时 / 将要……时 / ……后。替代效果保留「改为」。 |
| may / must / either … or / and/or | 可以 / 必须 / 二选一 / 和/或。不得将强制效果改成可选效果。 |
| if you do / then | 如果你这么做 / 然后。确认后句依赖的动作，不合并条件。 |
| succeed by 2 or more | 检定成功且超过难度至少2点。参照 12050。 |
| limit once per round / max once per round | 每轮仅限一次 / 每轮最多一次。保留限制主体，区分轮、回合、阶段、游戏。 |
| another / other / at your location | 另一张 / 其他 / 你所在地点的。核对目标能否包括自身，以及是否必须由你控制。 |
| as if / ignoring all costs | 如同…… / 无视所有费用。仅在原文规定的范围内生效。 |

## Power of the Dreamlands · potd 试译约定

### 先核对神话出处，再定专名

此包采用洛夫克拉夫特的幻梦境世界观。翻译前在卡库检索英文原词、对应地名、角色副标题和相关剧本的另一面。有简中先例时记下卡号。没有先例的神祇查《克苏鲁的呼唤》神话名录，地名和典故回到原作对应篇章。下表将本包用字与其他译本分开。异译仅供检索，不能在同包不同卡上交替出现。规则词沿用《诡镇奇谈》卡牌的含义，不引入跑团的技能或数值。

| 英文与本包用字 | 卡号与取舍依据 |
| --- | --- |
| Dreamlands 幻梦境，Dreamer 入梦者 | 06004 卢克·罗宾逊和 60255《入梦者编年史》。14045 是盟友支援，沿用人物名，另译副标题。不能把特性写成「梦境」费用。 |
| Celephaïs 塞勒菲斯，Ulthar 乌撒 | 对照 06139、06127 及重庆大学出版社[《幻梦境》目录](https://www.megbook.com.hk/mall/detail.jsp?proID=4193662)。用于 14002、14067、14070。 |
| Atal 阿塔尔 | 14070《阿塔尔之杖》。对照[乌撒祭司与巴尔塞的关系](https://www.cthulhuclub.com/mortals/barzai/)，Hand of Ulthar 仍保留原称号「乌撒之手」。 |
| Ilarnek 伊拉尼克，Ib 伊伯，Sarnath 萨尔纳斯 | 14026《伊拉尼克之光》与 14028「伊伯遗物」。交叉查 06131、06132、06148 及[《降临在萨尔纳斯的灾殃》](https://www.cthulhuclub.com/mythos-stories/the-doom-that-came-to-sarnath/)。伊伯是城邦，勿译为伊布。 |
| Bokrug 伯克鲁格 | 14028《伯克鲁格神像》。依[《克苏鲁的呼唤》第七版守秘人规则书神话读音表](https://www.cthulhuclub.com/wp-content/uploads/2021/04/call-of-cthulhu-keeper-rulebook-cn-Version2002c.pdf#page=242)及[伯克鲁格条目](https://www.cthulhuclub.com/the-great-old-ones/bokrug/)。部分小说译本作「波库鲁格」。06131b 的绿石水蜥蜴雕像可供核对。 |
| Thalarion 塔纳利昂，City of a Thousand Wonders 千秘之城 | 14048 和 14052 统一沿用[《白船》简中译文](https://www.cthulhuclub.com/mythos-stories/the-white-ship/)的城名。14052 的 Sign of a Thousand Wonders 借用城市别称，译为「千秘之城的徽记」。另有「萨拉里昂」「撒拉伦」等译名。 |
| The Dream-Quest of Unknown Kadath 《梦寻秘境卡达斯》 | 对照 06127、06140 及[原作译文](https://www.cthulhuclub.com/mythos-stories/the-dream-quest-of-unknown-kadath/)。14071 的引句按英文卡重译，保留当时感受与事后记忆的落差，署名分行。勿将自己的译句标成出版译文。 |

卡名与风味文本可保留神话典故，效果文本须用明确的时点、数量和对象。遇到神话神祇也不得添加原卡没有的特性、种族、称号或能力。新人物 Dalkura 暂译达尔库拉。Sky-Sea 暂用天海。特性 Soldier 士兵、Corsair 海盗、Sigil 印记等待简中版复核。更名时同时检查名称、方括号内的自指、其他卡牌的提及、文件名、校对表和卡图。

### 梦境规则

- `Dreaming 3.` 译为「梦境3。」。dreaming value 为「梦境值」，1 dream 为「1个梦境标记」。a dreaming card 译为「一张入梦中的卡牌」，a card with dreaming X 译为「一张具有梦境X的卡牌」。保留 X 及其定义，原文未指定时不能自行补值。梦境费用由模板绘制，不能将数据中的 `-5` 印成资源费用。
- 14028 检查移入、移出及上限5。14043 检查横置为必付费用，另在两项中选择一项。14045 用自己的资源，14057 从供应堆取资源。14048 只统计一张牌的标记。14054 与 14055 分别检查骷髅与异教徒、恐惧与伤害。14060 仅从弃牌堆打出时应用额外费用和牌库底处理。14071 可降低费用或梦境值。
- 译表见 `localizer/potd_zh.json`。交付包内的 `potd_zh.json` 与英文 `english.json` 使用相同卡号。[arkham.build 卡表](https://arkham.build/browse/pack/potd) 本次共 27 条预览。对照 [FFG 预告](https://www.fantasyflightgames.com/power-of-the-dreamlands/) 的 24 张 PNG，另 14048、14052、14070 使用本地英文预览。三张简中卡采用 AI 修复插画，英文参考图保留原始水印。后续按包代码重新枚举并核对英文印刷面。不要按最大编号猜测已公开卡数。

## 交付前复核

逐卡对照原文和译文，检查卡号集合、段落、数字、正负号、X、图标顺序与数量、粗斜体闭合、特性括号、卡名引用和署名。遇到「一张」「另一个」等中文量词要人工回读。再回读生成的 `.card`，按实际尺寸检查标题、副标题、图标、行尾标点、风味与页脚，确认没有溢出、缺字、重复标记或错误换行。对未核实专名、原图歧义和译文修订记录卡号、原词、暂译及依据。

## 孜卜拉牟特的选民（13093）

简中实拍确认正面副标题“忍耐饥饿”、特性“状态，枯疫”，翻至“被迫捕食”面。Zburamoarte 在 13051 和 13093 的引用统一为“孜卜拉牟特”。原印写“将本标记封印在其上”，1.2 勘误改为封印在该支援的所有者身上。原印与勘误为 −1，突变版为 −2。保留印刷原文供校对，不能用原印覆盖已生效的勘误。
