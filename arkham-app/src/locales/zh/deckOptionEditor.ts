export default {
  advancedFields: '其余 build 字段',
  textExactPlaceholder: '整段匹配的文本，回车添加',
  tagField: '标签 tag',
  tagPlaceholder: 'hh / hd / pa / se / fa',
  deckSizeSelectPlaceholder: '可选值，回车添加',
  baseLevel: '基础等级',
  exclusiveGroup: '互斥组',
  exclusiveGroupPlaceholder: '同一组的不同选项不能选择相同等级范围',
  virtualField: '虚拟行',
  buildqlCheatsheet: '字段：text / trait / type / faction / level / permanent / myriad / slot；运算符：= != ? !? == !== & | ()；正则写作 /…/。',
  pool: {
    title: '可选卡牌', load: '导入 cards.json', reset: '重新读取', workspace: '工作区', local: '本机',
    missing: '请导入 cards.json，或将文件放在工作区根目录后重新读取。',
    invalid: '无法读取卡表。请检查 JSON 和玩家卡牌的编号、名称、类型、等级。',
    blocked: '下列卡牌已被该规则排除，不计入可选卡牌。',
    summary: '匹配 {n} / {total} 张玩家卡', excluded: '排除 {n}', all: '全部规则',
    hint: '按顺序显示首次命中的规则。限额按整副牌计算，不截断候选列表。',
    choice: '全部分支', limit: '限 {n} 张', review: '需核对特性', noRules: '请先添加构筑条件。',
    query: '搜索卡名、编号、特性或正文', type: '卡牌类型', level: '等级', faction: '职阶',
    empty: '没有匹配的卡牌', error: '无法计算，请检查条件或在 arkham.build 中验证。',
    results: '当前显示 {n} 张', open: '在 arkham.build 查看'
  },
  buildqlNotVerified: '未校验',
  buildqlNotHint: '这是排除项（not）：语句请写「正向匹配」——命中的卡会被禁止，例如 trait = /勇气/；写成 != 会变成授予项。',
  buildqlAdd: '添加',
  buildqlRegex: '正则',
  buildqlValuePlaceholder: '值，如 查找|查看 或 3',
  buildqlQuery: 'BuildQL 查询',
  buildqlQueryPlaceholder: '高级查询，留空即可',
  permanentPredicate: '永久卡',
  permanentAny: '不限（永久或非永久）',
  errorMessage: '不满足提示',
  errorMessagePlaceholder: '例如：不能加入永久卡牌。',
  moveUp: '上移（排除项必须排在授予项之前）',
  moveDown: '下移',
  // 组件标题
  title: '牌库选项',
  currentOptions: '当前牌库选项',
  addOption: '添加选项',
  noOptions: '暂无牌库选项',
  option: '选项',
  editing: '编辑中',
  edit: '编辑',
  save: '保存',
  cancel: '取消',
  delete: '删除',

  // 选项配置
  optionId: '选项ID',
  optionIdPlaceholder: '输入选项ID（可选）',
  optionName: '选项名称',
  optionNamePlaceholder: '名称通常与ID一致，可手动修改',

  // 基础过滤条件
  basicFilters: '📊 基础过滤条件',
  cardType: '卡牌类型',
  selectCardTypes: '选择卡牌类型',
  faction: '职阶',
  selectFactions: '选择职阶',
  traits: '特性',
  addTrait: '添加特性',
  slots: '槽位',
  selectSlots: '选择槽位',
  uses: '使用标记',
  selectUses: '选择使用标记',

  // 文本匹配
  textMatch: '📝 文本匹配',
  textContains: '正则匹配文本',
  regexHint: '按正则匹配卡牌文本（中文/英文都查）。省略号 … 或 ... 视为通配符。',
  invalidRegex: '正则写法有误，导出后该条件会被忽略',
  matchInclude: '选择匹配',
  matchExclude: '排除匹配',
  addText: '输入正则，例如 查找|查看',
  textExact: '精确匹配',
  addExactText: '添加精确文本',

  // 等级系统
  levelSystem: '🎚️ 等级系统',
  levelRange: '等级范围',
  level: '等级',
  minLevel: '最低等级',
  maxLevel: '最高等级',

  // 数量限制
  quantityLimit: '🔢 数量限制',
  limit: '数量限制',
  limitPlaceholder: '最大选择数量',

  // 选择机制
  selectionMechanism: '🎲 选择机制',
  selectSelectionType: '请选择选择机制（只能选择一种）',
  noneSelection: '无选择机制',
  factionSelect: '职阶选择',
  selectFactionForSelection: '选择可供选择的职阶',
  deckSizeSelect: '牌库大小选择',
  selectDeckSizes: '选择可选的牌库大小',
  advancedSelect: '高级属性选择',
  selectionMechanismLabel: '选择机制',
  selectionTypeNames: {
    faction: '职阶选择',
    deckSize: '牌库大小',
    advanced: '高级属性选择'
  },
  defaultAdvancedName: '高级属性选择',
  newOptionItem: '选项 {index}',

  // 高级规则
  advancedRules: '⚙️ 高级规则',
  not: '否定条件',
  notEnabled: '启用否定条件',
  notDisabled: '禁用否定条件',
  atLeast: '至少条件',
  atLeastEnabled: '启用至少条件',
  atLeastDisabled: '禁用至少条件',
  minCount: '最小数量',
  selectAtLeastTypes: '选择至少包含的卡牌类型',

  // 其他条件
  otherConditions: '其他条件',
  negativeCondition: '否定条件',
  atLeastCondition: '至少条件',
  minimumCount: '最少数量',
  conditionType: '条件类型',
  factionCount: '职阶',
  typeCount: '类型',
  satisfiedCount: '满足数量',

  // 可选属性列表
  optionalAttributes: '可选属性列表',
  addItemOption: '添加选项',
  noOptionalAttributes: '暂无可选属性',

  // 牌组构建顺序说明
  deckBuildingOrder: {
    title: '如何排列构筑条件',
    description: '调查员牌组构建选项中，顺序会影响卡池。请按照正确的顺序设置选项以确保卡池计算准确。',
    exampleTitle: '示例：平行记者',
    exampleDescription: '正确的构建顺序应该是：',
    order1: '1. 诅咒萦绕中立卡牌等级 0-5',
    order2: '2. 诅咒萦绕卡牌等级 0-4',
    order3: '3. 否定条件，幸运、祝福卡牌等级 0-5',
    order4: '4. 探求者等级 0-3',
    order5: '5. 中立卡牌等级 0-5',
    order6: '6. 局势卡牌等级 0-4',
    order7: '7. 流浪者等级0，限制5张',
    note: '注意：错误的顺序可能导致某些卡牌无法正确加入卡池。'
  },
  removeItem: '删除',
  itemId: 'ID',
  itemName: '名称',
  itemNameRequired: '名称（必填）',
  items: '项',

  // 卡牌类型选项
  cardTypes: {
    asset: '支援卡',
    event: '事件卡',
    skill: '技能卡'
  },

  // 职阶选项
  factions: {
    guardian: '守卫者',
    seeker: '探求者',
    rogue: '流浪者',
    mystic: '潜修者',
    survivor: '求生者',
    neutral: '中立'
  },

  // 槽位选项
  slotOptions: {
    hand: '手部',
    arcane: '奥术',
    accessory: '饰品',
    body: '身体',
    ally: '盟友',
    head: '头部',
    tarot: '塔罗',
    sanity: '理智',
    health: '生命'
  },

  // 使用标记选项
  usesOptions: {
    charge: '充能',
    ammo: '弹药',
    supply: '补给',
    secret: '秘密',
    resource: '资源',
    evidence: '证据',
    offering: '供品'
  },

  // 牌库大小选项
  deckSizes: {
    20: '20张',
    25: '25张',
    30: '30张',
    35: '35张',
    40: '40张',
    50: '50张',
    unit: '张'
  },

  // JSON预览
  finalPreview: '预览 JSON 配置',
  copyJson: '复制JSON',
  refresh: '刷新',

  // 验证消息
  validation: {
    nameRequired: '选项名称不能为空',
    itemNameRequired: '选项项 "{itemId}" 的名称不能为空'
  },

  // 消息提示
  messages: {
    optionAdded: '牌库选项已添加',
    optionSaved: '牌库选项已保存',
    optionDeleted: '牌库选项已删除',
    editCancelled: '编辑已取消',
    copySuccess: 'JSON已复制到剪贴板',
    copyError: '复制失败，请手动复制',
    refreshSuccess: '预览已刷新'
  }
}