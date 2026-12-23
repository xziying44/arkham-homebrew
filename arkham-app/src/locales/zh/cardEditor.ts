export default {
  backOrder: {
    "heading": "构筑段落顺序",
    "reset": "恢复默认顺序",
    "up": "上移{section}",
    "down": "下移{section}",
    "storyLast": "背景故事始终位于最后。",
    "moved": "{section}已移到第{position}项。",
    "sections": {
      "size": "卡牌张数",
      "option": "牌库构建选项",
      "requirement": "牌库构建需求",
      "other": "其他构筑需求"
    }
  },
  icons: {
    bank: '图标库', back: '返回调整', search: '搜索名称或编号', core: '第二季基础',
    error: '无法加载本地图标库', credit: '社区整理的卡包与遭遇组图标',
    saveDirectory: '保存设置后，即可在新目录中管理图标。',
    manage: '图标设置', import: '导入 SVG', pick: '选择已有图标',
    encounter: '遭遇组图标', footer: '底部图标', scale: '缩放', x: '水平偏移', y: '垂直偏移',
    contrast: '切换预览背景', reset: '恢复默认', cancel: '取消', save: '保存并使用',
    hint: '拖动图标调整位置。虚线表示卡框中的默认范围，偏移按该范围的百分比计算。保存后，工作区内所有引用此图标的卡牌都会沿用这些设置。'
  },
  // FormField 组件
  field: {
    dreaming: '梦境',
    dreamingHint: '梦境值写在正文开头，例如「梦境 2。」',
    pleaseEnter: '请输入{name}',
    pleaseSelect: '请选择{name}',
    add: '添加{name}',
    input: '输入{name}',
    addItem: '添加',
    viewFieldDescription: '查看字段说明',
    selectCard: '选择卡牌',
    clickToSelectCard: '选择关联卡牌',
    clear: '清除',
    fieldDescription: '字段说明',
    help: '帮助',
    close: '关闭',
    delete: '删除',
    clickOrDragToUpload: '点击或者拖拽图片到该区域来上传',
    supportedFormats: '支持 JPG、PNG、GIF、WebP 等格式，大小不超过 {size}',
    noAvailableEncounterGroups: '无可用遭遇组 (请检查配置)',
    loadEncounterGroupsFailed: '加载遭遇组列表失败，请检查遭遇组目录配置',
    unsupportedImageFormat: '不支持的图片格式，请选择 JPG、PNG、GIF、WebP 或 SVG 文件',
    fileSizeExceeded: '文件大小超过限制，最大支持 {size}',
    fileReadFailed: '文件读取失败',
    imageProcessFailed: '图片处理失败，请重试',
    code: '卡牌编号',
    autoCode: '导出时自动生成',
    moveEarlier: '向前移动',
    moveLater: '向后移动',
    confirmEdit: '确认修改',
    skillHint: '输入或插入图标',
    insertSkill: '插入{name}',
    traitHint: '点击编辑，拖动排序',
    editItem: '编辑项目',
    moveUp: '上移',
    moveDown: '下移',
    edit: '编辑'
  },

  // FormEditPanel 组件
  titleFonts: {
    label: "卡名字体",
    zh: "中文",
    latin: "英文字母",
    digit: "数字",
    auto: "自动",
    reset: "全部恢复自动",
    hint: "分别设置卡名中的三类字符。所选字体缺字时自动回退。",
    loadFailed: "暂时无法读取字体列表。",
  },
  panel: {
    expand: '展开',
    collapse: '收起',
    close: '关闭',
    cardEditor: '卡牌编辑器',
    importJson: '导入JSON',
    viewJson: '查看JSON',
    selectCardFileToEdit: '请在文件管理器中选择一个卡牌文件(.card)进行编辑',
    noCardSelected: '尚未选择卡牌',
    createOrSelectCard: '创建或选择卡牌进行编辑',
    howToCreateCard: '如何创建卡牌？',
    clickPlusButton: '点击顶部的 "+" 按钮创建新卡牌',
    rightClickFileTree: '右键点击文件树节点创建新卡牌',
    selectExistingCard: '或者选择一个现有的 .card 文件进行编辑',
    getStarted: '开始制作您的卡牌吧！',

    // AI 助手
    aiAssistant: '🤖 AI制卡助手',
    describeYourCard: '描述你想要的卡牌',
    cardDescriptionPlaceholder: '例如：创建一个火属性的攻击法术卡牌，名字叫火球术，造成5点伤害，消耗3点法力...',
    generateCard: '生成卡牌',
    generating: '生成中...',
    stopGeneration: '停止生成',
    clearResult: '清空结果',
    aiThinking: 'AI正在思考中...',
    generationComplete: '生成完成',
    aiThoughtProcess: '💭 AI思考过程：',
    generatedCardData: '📋 生成的卡牌数据：',
    validationSuccess: '✅ 验证成功',
    validationFailed: '❌ 验证失败',
    cardDataValid: '卡牌数据格式正确，可以导入到编辑器中',
    importToEditor: '导入到编辑器',

    // 卡牌类型
    cardType: '卡牌类型',
    selectCardType: '选择卡牌类型',
    artVersion: '卡图版本',
    season1: '第一季',
    season2: '第二季',
    frontSide: '正面',
    backSide: '反面',

    language: "语言",
    selectLanguage: "选择语言",
    chinese: "中文",
    english: "英语",
    polski: "波兰语",

    // 卡牌属性
    cardProperties: '卡牌属性',

    // 卡牌信息
    cardInfo: '卡牌信息',
    locationNight: '夜间地点（正反面冷灰色）',
    agendaNight: '夜晚密谋（正反面冷灰色）',
    rewardCard: '奖励卡（金色费用与等级底）',
    advancedTextLayout: '高级文本布局',
    illustrator: '插画作者',
    encounterGroupNumber: '遭遇组序号',
    cardNumber: '卡牌序号',
    cardRemarks: '卡牌备注',
    cardQuantity: '卡牌数量',
    copyright: '版权信息',
    footerIcon: '底部图标',
    footerIconHint: '选定的图标优先于工作区设置。支持 PNG 和 SVG。',
    footerIconPlaceholder: '使用工作区默认图标',
    investigatorFooterType: '调查员页脚样式',
    investigatorFooterTypeNormal: '普通',
    investigatorFooterTypeBigArt: '大画特效',

    // 操作按钮
    saveCard: '保存卡牌',
    saveAll: '全部保存',
    previewCard: '预览卡图',
    exportImage: '导出图片',
    reset: '重置',
    convertToV2: '转换为2.0版本',

    // JSON 模态框
    currentJsonData: '当前JSON数据',
    copyJson: '复制JSON',

    // 导入 JSON 模态框
    importJsonData: '导入JSON数据',
    pasteJsonData: '请粘贴JSON数据',
    pasteJsonPlaceholder: '请粘贴要导入的JSON数据...',
    cancel: '取消',
    import: '导入',

    // 保存确认对话框
    saveConfirmation: '保存确认',
    unsavedChanges: '未保存的修改',
    hasUnsavedChangesMessage: '当前文件有未保存的修改，是否保存？',
    changesWillBeLost: '如果不保存，您的修改将会丢失。',
    dontSave: '不保存',
    save: '保存',

    // 快捷键
    ctrlS: 'Ctrl+S',

    // 消息提示
    noFileSelected: '未选择文件',
    cardSavedSuccessfully: '卡牌保存成功',
    saveCardFailed: '保存卡牌失败',
    loadCardDataFailed: '加载卡牌数据失败',
    loadFromCacheFailed: '从暂存加载失败',
    cardDataValidationFailed: '卡牌数据验证失败',
    generateCardImageFailed: '生成卡图失败',
    pleaseEnterCardNameAndType: '请先填写卡牌名称和类型',
    cardPreviewGenerated: '卡图预览生成成功',
    previewCardImageFailed: '预览卡图失败',
    noCardFileSelected: '未选择卡牌文件',
    imageExported: '图片已导出: {filename}',
    exportImageFailed: '导出图片失败',
    formReset: '表单已重置',
    jsonCopiedToClipboard: 'JSON已复制到剪贴板',
    copyFailed: '复制失败，请手动选择文本复制',
    pleaseEnterJsonData: '请输入JSON数据',
    jsonDataImportedSuccessfully: 'JSON数据导入成功',
    importFailed: '导入失败',
    invalidJsonFormat: '无效的JSON格式',
    noUnsavedFiles: '没有未保存的文件',
    saveAllSuccess: '成功保存 {count} 个文件',
    saveAllPartial: '保存了 {success} 个文件，{failed} 个失败',
    saveAllFailed: '保存失败',

    // AI 相关消息
    pleaseEnterPrompt: '请输入提示词',
    aiGenerationFailed: 'AI生成失败',
    validationError: '验证失败',
    noValidAiResult: '没有有效的AI生成结果可以导入',
    aiDataImportedSuccessfully: 'AI生成的卡牌数据已成功导入到编辑器',
    importAiResultFailed: '导入AI结果失败',
    aiGenerationCompleted: 'AI生成完成但没有返回有效内容',
    aiReturnedError: 'AI返回错误',
    missingRequiredFields: '缺少必要字段',
    jsonParseError: 'JSON解析错误',

    // 版本转换
    convertToV2Confirm: '转换为2.0版本',
    versionConvertInfo: '版本转换信息',
    versionConvertDescription: '将当前卡牌转换为2.0版本（双面卡牌），这将为卡牌创建一个背面。',
    convertWillCreateBack: '系统将根据卡牌类型自动设置合适的背面类型。',
    currentCard: '当前卡牌',
    currentType: '当前类型',
    autoSetBackType: '将自动设置背面类型',
    confirmConvert: '确认转换',
    needCardNameAndType: '请先填写卡牌名称和类型',
    versionConvertSuccess: '成功转换为2.0版本！',
    versionConvertFailed: '版本转换失败'
  },

  // 快速导航
  nav: {
    jump: '跳转至编辑区域',
    cardType: '卡牌类型',
    properties: '卡牌属性',
    illustration: '插画布局',
    textLayout: '文本布局',
    cardInfo: '构筑与关联',
    ttsScript: 'TTS 选项',
    tags: '标签编辑',
    deckOptions: '牌库选项'
  },

  // 冒险参考卡组合标记
  scenarioGroups: {
    title: '组合标记效果',
    tokensLabel: '组合图标',
    tokensPlaceholder: '选择本组合的图标',
    tokensHint: '每个图标仅能使用一次',
    textLabel: '效果文本',
    textPlaceholder: '输入该组合的效果文本',
    add: '新增组合',
    remove: '删除组合',
    groupLabel: '组合 {index}',
    allUsedHint: '已使用全部可选标记',
    tokenSkull: '骷髅',
    tokenCultist: '异教徒',
    tokenTablet: '碑匾',
    tokenElderThing: '古老者'
  },

  // 卡牌属性分组标签
  shortGroups: {
    basic: '基础',
    stats: '数值',
    text: '文本',
    location: '地点',
    encounter: '遭遇',
    art: '插画',
    other: '其他',
    deck: '牌库',
    tts: 'TTS',
  },
  groups: {
    deck: '牌库规则',
    tts: 'TTS',
    basic: '基础信息',
    stats: '数值属性',
    text: '文本内容',
    location: '地点属性',
    encounter: '遭遇/剧本',
    art: '插画与素材',
    other: '其他'
  },

  // IllustrationLayoutEditor component
  illustrationLayout: {
    title: '插画布局设置',
    showSettings: '🎨 展开插画布局设置',
    hideSettings: '🎨 收起插画布局设置',
    layoutMode: '布局模式',
    autoCenter: '自动居中',
    custom: '自定义',
    zoomHint: '按住 Alt + 滚动以缩放',
    offset: '偏移 (Offset)',
    xAxis: 'X 轴',
    yAxis: 'Y 轴',
    crop: '裁剪 (px) - 原图 {width}x{height}',
    top: '上',
    bottom: '下',
    left: '左',
    right: '右',
    scale: '缩放 (Scale)',
    ratio: '比例',
    rotation: '旋转 (Rotation)',
    angle: '角度',
    flip: '镜像翻转 (Flip)',
    horizontal: '水平',
    vertical: '垂直'
  },

  // TextBoundaryEditor component
  textBoundary: {
    title: '文本边界调整',
    body: {
      title: '正文边界',
      top: '上边界',
      bottom: '下边界',
      left: '左边界',
      right: '右边界'
    },
    flavor: {
      title: '风味文本边距',
      padding: '内边距'
    },
    helpTitle: '使用提示',
    helpText: '正文边界：正数向外扩展，负数向内收缩（范围: -50px ~ +50px）。风味内边距：控制风味文本的padding值（范围: 0px ~ 100px）'
  },
  locationActions: {
    applyToOtherSide: '将地点图标应用到另一侧',
    applySuccess: '已应用到另一侧',
  },

  // 职阶选择器
  classSelector: {
    guardian: '守卫者',
    seeker: '探求者',
    rogue: '流浪者',
    mystic: '潜修者',
    survivor: '求生者',
    neutral: '中立',
    weakness: '弱点',
    multiclass: '多职阶',
    selectSubclasses: '选择子职阶（最多3个）',
    selectedSubclasses: '已选职阶（点击移除）'
  },

  // 槽位选择器
  slotSelector: {
    none: '无',
    ally: '盟友',
    body: '身体',
    accessory: '饰品',
    hand: '手部',
    twoHands: '双手',
    arcane: '法术',
    twoArcane: '双法术',
    head: '头部',
    tarot: '塔罗'
  },

  // 数值徽章
  statBadge: {
    none: '无',
    infinite: '无限',
    custom: '自定义',
    enterValue: '输入数值',
    valuePlaceholder: '请输入0-99的数值'
  },

  // 费用金币
  costCoin: {
    noCost: '无费用',
    none: '无费用',
    variable: '变动费用',
    xCost: 'X费用',
    custom: '自定义',
    enterValue: '输入费用',
    valuePlaceholder: '请输入0-99的数值'
  },

  // 等级星环
  levelRing: {
    customize: '定制',
    customizable: '可自定义',
    none: '无等级'
  },

  // 标签编辑
  tags: {
    title: '卡牌标签',
    description: '导出时保留所选标签',
    permanent: {
      label: '永久卡牌',
      name: '永久',
      description: '永久卡牌不占用卡组张数，不会从游戏中移除，且开场设置于场上'
    },
    exceptional: {
      label: '卓越卡牌',
      name: '卓越',
      description: '卓越卡牌花费两倍经验值，且只能购买一份'
    },
    myriad: {
      label: '无数卡牌',
      name: '无数',
      description: '无数卡牌可以在卡组中放入3张，且购买多张时只需花费一份经验'
    },
    limit_one_per_deck: {
      label: '每副牌库限1张',
      description: '导出至 arkham.build 时将牌库上限设为1，保留内容包中的实际张数。'
    },
    exile: {
      label: '可放逐',
      name: '可放逐',
      description: '可放逐卡牌可以在特定条件下从游戏中移除'
    },
    preview: '标签预览'
  },
}
