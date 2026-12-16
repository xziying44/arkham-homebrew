export default {
  title: '内容包管理',
  languages: {
    zh: '中文',
    en: '英文'
  },
  packageTypes: {
    investigators: '调查员卡',
    player_cards: '玩家卡',
    campaign: '剧本卡'
  },
  statusOptions: {
    draft: '草稿',
    alpha: 'Alpha版',
    beta: 'Beta版',
    complete: '完成版',
    final: '最终版'
  },
  editor: {
    tabs: {
      info: '基础信息',
      cards: '卡牌管理',
      encounters: '遭遇组',
      export: '导出设置',
      numbering: '包内编排',
      onlineExport: '线上导出'
    },
    sections: {
      banner: '封面预览',
      basicInfo: '基础信息',
      cards: '卡牌管理',
      encounters: '遭遇组管理',
      export: '导出设置'
    },
    fields: {
      code: '标识ID',
      slug: '内容包 slug',
      arkhambuildImageBase: '本地卡图 base URL',
      arkhamhorrorHomebrewRoot: 'ArkhamHorror 图源根目录',
      name: '名称',
      description: '描述',
      author: '作者',
      language: '语言',
      types: '内容包类型',
      status: '状态',
      dateUpdated: '更新时间',
      generator: '生成器',
      externalLink: '外部地址',
      banner: '封面'
    },
    editMeta: {
      title: '编辑内容包信息',
      namePlaceholder: '请输入内容包名称',
      slugPlaceholder: '请输入稳定内容包标识（如 local-dev，用于卡牌 code 前缀 :slug:NNN）',
      arkhambuildImageBasePlaceholder: '本地卡图服务 base（如 http://localhost:8080/img/arkham），留空则不自动生成 image_url',
      arkhamhorrorHomebrewRootPlaceholder: 'ArkhamHorror 的 frontend/homebrew 目录（如 /home/you/Projects/ArkhamHorror/frontend/homebrew），AVIF 将直出到 <root>/<slug>/img/cards/',
      descriptionPlaceholder: '请输入内容包描述',
      authorPlaceholder: '请输入作者名称',
      languagePlaceholder: '请选择内容包语言',
      typesPlaceholder: '请选择内容包类型（可多选）',
      statusPlaceholder: '请选择内容包状态',
      externalLinkPlaceholder: '可选，请输入外部链接地址',
      bannerUrl: '封面URL',
      bannerUrlPlaceholder: '请输入封面图片的网络地址',
      bannerFile: '封面文件',
      dragToUpload: '点击或拖拽图片到此处上传',
      uploadHint: '支持 JPG、PNG、GIF 等格式',
      saveSuccess: '保存成功'
    },
    noBanner: '暂无封面'
  },
  actions: {
    newPackage: '新建内容包',
    refresh: '刷新',
    delete: '删除',
    cancel: '取消',
    create: '创建',
    save: '保存'
  },
  panels: {
    myPackages: '我的内容包'
  },
  packageList: {
    empty: '暂无内容包',
    emptyDesc: '点击右上角按钮创建第一个内容包'
  },
  noSelection: {
    title: '请选择内容包',
    description: '从左侧列表选择一个内容包进行编辑，或创建新的内容包'
  },
  forms: {
    newPackage: {
      title: '新建内容包',
      name: '名称',
      namePlaceholder: '请输入内容包名称',
      description: '描述',
      descriptionPlaceholder: '请输入内容包描述',
      author: '作者',
      authorPlaceholder: '请输入作者名称',
      language: '语言',
      types: '内容包类型',
      externalLink: '外部地址',
      externalLinkPlaceholder: '可选，请输入外部链接地址',
      banner: '封面',
      bannerUrl: '封面URL',
      bannerUrlPlaceholder: '请输入封面图片的网络地址',
      bannerFile: '封面文件',
      dragToUpload: '点击或拖拽图片到此处上传',
      uploadHint: '支持 JPG、PNG、GIF 等格式'
    },
    validation: {
      nameRequired: '请输入名称',
      nameLength: '名称长度应在1-100字符之间',
      namePattern: '名称不能包含特殊字符',
      descriptionRequired: '请输入描述',
      descriptionLength: '描述长度应在1-1000字符之间',
      authorRequired: '请输入作者',
      authorLength: '作者长度应在1-100字符之间',
      languageRequired: '请选择语言',
      typesRequired: '请至少选择一种内容包类型',
      atLeastOneType: '请至少选择一种内容包类型',
      statusRequired: '请选择内容包状态'
    }
  },
  deleteDialog: {
    title: '删除确认',
    warning: '警告',
    message: '确定要删除内容包 "{name}" 吗？此操作不可撤销。'
  },
  messages: {
    refreshSuccess: '刷新成功',
    loadFailed: '加载失败',
    createSuccess: '创建成功',
    createFailed: '创建失败',
    saveSuccess: '保存成功',
    saveFailed: '保存失败',
    deleteSuccess: '删除成功',
    deleteFailed: '删除失败',
    readBannerFailed: '读取封面文件失败',
    addCardSuccess: '成功添加 {count} 张卡牌',
    addCardFailed: '添加卡牌失败',
    cardDeleted: '卡牌已删除',
    bannerUploadSuccess: '封面上传成功',
    cardUploadSuccess: '卡牌上传成功',
    batchUploadSuccess: '批量上传成功！共上传 {count} 张卡牌',
    batchUploadCompleted: '批量上传完成，成功 {success} 张，失败 {failure} 张',
    noCardsToUpload: '没有需要上传的卡牌',
    imageHostConfigIncomplete: '图床配置不完整，请先配置图床信息',
    batchUploadFailed: '批量上传失败',
    batchPreparing: '准备批量上传...',
    batchStarting: '开始批量上传...',
    batchUploading: '正在上传: {filename} ({index}/{total})',
    noModifiedCards: '没有已修改的卡牌'
  },
  cards: {
    empty: {
      title: '还没有添加任何卡牌',
      description: '点击上方"添加卡牌"按钮开始添加'
    },
    status: {
      unsupported: '不支持 (v{version})',
      supported: 'v{version}',
      generating: '生成失败',
      generationStopped: '已中止',
      versionCheckFailed: '版本检查失败'
    },
    modifiedTag: '已修改',
    actions: {
      addCard: '添加卡牌'
    },
    dialog: {
      title: '添加卡牌'
    }
  },
  export: {
    notImplemented: {
      title: '导出功能开发中',
      description: '该功能将在后续版本中实现'
    },
    tts: {
      title: 'Tabletop Simulator 物品',
      description: '生成 TTS 物品 JSON，只包含已有本地或云端卡图的卡牌。',
      packageName: '内容包名称',
      cardCount: '卡牌数量',
      cardsWithImages: '有图片的卡牌',
      exportStatus: '导出状态',
      canExport: '可导出',
      outdated: '卡图待更新',
      outdatedHint: '编排已变更。TTS 会沿用现有图片，请先在卡牌管理中更新卡图。',
      needImages: '需要生成图片',
      cardExportStatus: '卡牌导出状态',
      exportTTSItems: '导出 TTS 物品',
      exportLogs: '导出日志',
      close: '关闭',
      openFolder: '打开文件夹'
    },
    arkhamdb: {
      title: 'ArkhamDB 扩展包',
      description: '导出全部卡牌的属性、标签和元数据，供 arkham.build 上传扩展包。',
      packageName: '内容包名称',
      cardCount: '卡牌数量',
      packageCode: '内容包代码',
      alwaysExportable: '可导出',
      exportStatus: '导出状态',
      exportDescription: '导出说明',
      exportDetails: [
        '• 导出的JSON文件包含所有卡牌的ArkhamDB格式数据',
        '• 可直接用于arkham.build网站的扩展包上传',
        '• 包含完整的卡牌属性、标签和元数据信息'
      ],
      exportArkhamDB: '导出 ArkhamDB',
      exportLogs: 'ArkhamDB导出日志',
      close: '关闭',
      openFolder: '打开文件夹',
      success: {
        ttsExportSuccess: 'TTS物品导出成功！',
        arkhamdbExportSuccess: 'ArkhamDB格式导出成功！'
      }
    },
    arkhambuild: {
      title: 'arkham.build 自定义内容',
      description: '首次导出全部卡牌，以后只更新已修改的卡牌、关联数据和缺失的卡图。',
      skipImages: '本次不更新卡图',
      openImages: '打开卡图目录',
      openFailed: '无法打开卡图目录',
      jsonSummary: 'JSON · 转换 {converted} 张，复用 {reused} 张，移除 {removed} 张',
      imageSummary: '卡图 · 生成 {rendered} 张，复用 {reused} 张',
      unchanged: 'JSON 内容未变，保留原文件。',
      packageName: '内容包名称',
      cardCount: '卡牌数量',
      slug: '内容包 slug',
      alwaysExportable: '可导出',
      exportStatus: '导出状态',
      exportDescription: '导出说明',
      exportDetails: [
        '• 卡牌 code = :slug:NNN（如 :local-dev:001），自动生成可手动修改',
        '• 在 arkham.build 的 Settings → Fan-made content → Import from file 导入',
        '• 同一 code 需与 ArkhamHorror 内置 Homebrew 卡一致，卡组即可导入运行'
      ],
      exportArkhambuild: '导出 arkham.build',
      onlyJson: '只导出 JSON（不导出卡图）',
      onlyJsonHint: '卡图已单独导出或使用官方默认卡背时勾选，导出会快很多',
      success: {
        arkhambuildExportSuccess: 'arkham.build 自定义内容导出成功！'
      }
    }
  },
  tags: {
    edit: {
      title: '编辑卡牌标签 - {filename}',
      description: '为卡牌设置特殊属性标签，这些标签将在导出时保留',
      permanent: {
        label: '永久卡牌',
        description: '永久卡牌不占用卡组张数，不会从游戏中移除，且开场设置于场上'
      },
      exceptional: {
        label: '卓越卡牌',
        description: '卓越卡牌花费两倍经验值，且只能购买一份'
      },
      myriad: {
        label: '无数卡牌',
        description: '无数卡牌可以在卡组中放入3张，且购买多张时只需花费一份经验'
      },
      exile: {
        label: '可放逐',
        description: '可放逐卡牌可以在特定条件下从游戏中移除'
      },
      preview: '当前标签预览',
      save: '保存',
      cancel: '取消'
    }
  },
  encounters: {
    dragToReorder: '拖动以重新排序',
    empty: {
      title: '还没有遭遇组',
      description: '点击刷新按钮加载遭遇组'
    },
    error: {
      noPackagePath: '内容包路径无效',
      refreshFailed: '刷新遭遇组失败: {message}',
      noEncountersToUpload: '没有需要上传的遭遇组',
      noIconData: '没有找到遭遇组图标数据',
      batchUploadFailed: '批量上传失败: {message}'
    },
    success: {
      refreshSuccess: '成功刷新 {count} 个遭遇组',
      uploadSuccess: '遭遇组上传成功',
      orderUpdated: '遭遇组排序已更新',
      batchUploadSuccess: '批量上传成功！共上传 {count} 个遭遇组'
    },
    messages: {
      batchPreparing: '准备批量上传...',
      batchStarting: '开始批量上传...',
      batchUploading: '正在上传: {name} ({index}/{total})',
      batchUploadCompleted: '批量上传完成，成功 {success} 个，失败 {failure} 个'
    }
  },
  upload: {
    button: {
      uploadToCloud: '上传云端',
      reuploadToCloud: '重新上传云端',
      uploadCard: '上传此卡',
      reupload: '重新上传'
    },
    dialog: {
      selectImageHost: '选择图床服务',
      steamMode: 'Steam 云',
      steamModeDescription: '无需配置第三方图床。应用会生成本地 HTTP 图片地址，供 TTS 加载后再上传到 Steam 云。',
      steamGuideTitle: 'Steam 云上传教程',
      steamGuideWarning: '最关键的一步是上传完成后，要把桌上的物品重新保存到你的物品，否则关闭游戏后需要重新上传。',
      steamGuideStep1: '先使用 Steam 云方式完成导出，得到带本地 HTTP 图片地址的 JSON 文件。',
      steamGuideStep2: '将导出的 JSON 文件放到 TTS 的保存对象目录中。',
      steamGuideStep3: '进入 TTS，打开一个空桌子，把刚刚导出的物品加载到桌面。',
      steamGuideStep4: '点击顶部“MOD”，进入“Steam 云存储管理”。',
      steamGuideStep5: '在 Steam 云存储管理里创建一个文件夹，用于分类保存这些资源。',
      steamGuideStep6: '点击“上传所有载入文件”，等待出现绿色成功提示。',
      steamGuideStep7: '上传成功后，重新右键保存桌上的物品到你的物品，避免关闭游戏后丢失。',
      steamGuideImage1Alt: 'Steam 云存储管理界面示意图 1',
      steamGuideImage2Alt: 'Steam 云存储管理界面示意图 2',
      ttsExportReady: '图片上传完成后，可以直接在这里导出 TTS 物品，无需返回上一页重复操作。',
      localMode: '本地测试',
      localModeDescription: '本地测试模式：只导出图片到本地，不上传到云端，使用 file:/// 格式URL',
      cloudinaryConfig: 'Cloudinary 配置',
      cloudName: 'Cloud Name',
      apiKey: 'API Key',
      apiSecret: 'API Secret',
      folder: '文件夹',
      folderPlaceholder: '文件夹名称（可选）',
      imgbbConfig: 'ImgBB 配置',
      expirationHours: '过期时间（小时）',
      expirationPlaceholder: '0（永不过期）',
      exportFormat: '导出格式',
      imageQuality: '图片质量',
      uploadProgress: '上传进度',
      uploadLogs: '上传日志',
      preparingUpload: '准备上传...',
      configSaved: '配置已保存',
      preparingImages: '准备导出图片...',
      preparingCloudUpload: '准备上传到云端...',
      updatingData: '更新内容包数据...',
      uploadComplete: '上传成功',
      preparingBatchConfig: '准备批量上传配置...',
      preparingBatchUpload: '准备批量上传...',
      batchUploadComplete: '批量上传完成',
      bannerInfo: '封面信息',
      cardInfo: '卡牌信息',
      encounterInfo: '遭遇组信息',
      encounterName: '遭遇组名称',
      encounterCode: '遭遇组代码',
      currentStatus: '当前状态',
      noBanner: '暂无封面',
      currentBanner: '当前封面',
      noIcon: '无图标',
      uploadInfo: '上传信息',
      imageUploadSuccess: '图片上传成功: {filename}',
      imageUploadFailed: '图片上传失败: {filename} - {error}',
      bannerUploadComplete: '封面上传完成',
      cardUploadComplete: '卡牌上传完成',
      batchUploadCompleteLog: '批量上传完成',
      cardUploadSuccessLog: '卡牌 {filename} 上传成功',
      cardUploadFailedLog: '卡牌 {filename} 上传失败: {error}',
      imageExportStart: '开始导出图片: {filename}',
      imageExportSuccess: '图片导出成功: {filename}',
      imageExportFailed: '图片导出失败: {filename}',
      imageUploadStart: '开始上传图片: {filename}',
      imageUploadSuccessUrl: '图片上传成功: {url}',
      localModeUrl: '本地模式，使用本地URL: {url}',
      completeConfigInfo: '将为所有v2.0卡牌批量配置图床并上传。已上传过的卡牌将被覆盖更新。',
      playerCardbackDetected: '检测到玩家卡背，使用预定义URL',
      encounterCardbackDetected: '检测到遭遇卡背，使用预定义URL',
      uploadingImage: '上传图片 {index}/{total}...'
    },
    error: {
      configIncomplete: '请完善图床配置信息',
      noBannerData: '没有找到封面图片数据',
      uploadFailed: '上传失败: {message}',
      packagePathInvalid: '内容包路径无效',
      noCardsToUpload: '没有需要上传的卡牌',
      batchUploadFailed: '批量上传失败: {message}',
      cannotGetWorkspacePath: '无法获取工作空间路径',
      configLoadFailed: '加载配置失败: {message}',
      configSaveFailed: '保存配置失败: {message}',
      exportFailed: '导出失败: {message}'
    },
    success: {
      configSaveSuccess: '配置保存成功',
      localModeNoSave: '当前模式无需保存配置'
    },
    status: {
      cloud: '云端',
      local: '本地',
      noImage: '无图片',
      uploaded: '已上传',
      pending: '待上传',
      uploadedToCloud: '已上传到云端',
      savedToLocal: '已保存到本地',
      notUploaded: '未上传'
    },
    title: {
      uploadBannerToCloud: '上传封面到云端',
      uploadCardToCloud: '上传卡牌到云端',
      uploadEncounterToCloud: '上传遭遇组到云端',
      batchUploadToCloud: '批量上传卡牌到云端',
      batchUploadEncountersToCloud: '批量上传遭遇组到云端',
      batchUploadModified: '批量上传已修改卡牌',
      configureBatchUpload: '配置批量上传'
    },
    info: {
      v2CardCount: 'v2.0卡牌总数',
      cloudUploaded: '已上传云端',
      v2CardList: 'v2.0卡牌列表',
      uploadProgress: '上传进度',
      batchUploadCompleted: '批量上传完成: 成功 {success} 张，失败 {failure} 张',
      totalEncounters: '遭遇组总数',
      totalItems: '项目总数'
    },
    action: {
      startConfiguration: '开始配置 ({count} 张)',
      startUpload: '开始上传',
      uploadToCloud: '上传云端'
    }
  },
  numbering: {
    title: '卡牌自动编号',
    config: {
      title: '编号配置',
      startNumber: '起始序号',
      noEncounterPosition: '无遭遇组卡牌位置',
      positionBefore: '排在遭遇组之前',
      positionAfter: '排在遭遇组之后',
      footerCopyright: '底部版权信息',
      footerCopyrightPlaceholder: '请输入底部版权信息（可选）',
      footerIcon: '底标图标',
      footerIconPlaceholder: '请选择底标图标（可选）'
    },
    preview: {
      title: '编号方案预览',
      description: '下表显示了将要应用的卡牌编号方案。请仔细检查后点击"应用方案"按钮。',
      totalCards: '总卡牌数',
      numberRange: '编号范围'
    },
    table: {
      cardNumber: '卡牌序号',
      filename: '文件名',
      name: '卡牌名称',
      type: '卡牌类型',
      encounterGroup: '遭遇组',
      encounterGroupNumber: '遭遇组编号',
      quantity: '数量'
    },
    actions: {
      generatePlan: '生成编号方案',
      refreshBuildCode: '按 slug 刷新 build_code',
      refreshBuildCodeSuccess: 'build_code 已刷新',
      applyPlan: '应用方案',
      cancelPlan: '取消'
    },
    logs: {
      title: '编号日志'
    },
    messages: {
      planGenerateSuccess: '编号方案生成成功，共 {count} 张卡牌',
      noPlanGenerated: '未生成编号方案',
      planApplySuccess: '编号方案应用成功，已更新 {count} 张卡牌',
      noCardsUpdated: '没有卡牌被更新'
    },
    errors: {
      noPackagePath: '内容包路径无效',
      noPlanToApply: '没有可应用的编号方案，请先生成方案',
      generatePlanFailed: '生成编号方案失败: {message}',
      applyPlanFailed: '应用编号方案失败: {message}'
    }
  },
  common: {
    editInfo: '编辑信息',
    save: '保存',
    unnamedPackage: '未命名内容包',
    unknown: '未知',
    unknownAuthor: '未知作者',
    noDescription: '暂无描述',
    batchUpload: '批量上传',
    batchUploadModified: '批量上传已修改',
    addCard: '添加卡牌',
    generationFailed: '生成失败',
    unsupported: '不支持',
    editTags: '编辑标签',
    permanent: '永久',
    exceptional: '卓越',
    myriad: '无数',
    exile: '可放逐',
    cancel: '取消',
    uploadToCloud: '上传云端',
    close: '关闭',
    openFolder: '打开文件夹',
    cardTagsSaved: '卡牌标签保存成功',
    refresh: '刷新'
  },
  pnp: {
    title: 'PNP导出',
    exportStatus: {
      title: '导出状态',
      packageName: '内容包名称',
      cardCount: '卡牌数量',
      doubleSidedCards: '双面卡牌',
      exportStatus: '导出状态',
      canExport: '可以导出',
      needDoubleSidedCards: '需要双面卡牌'
    },
    description: {
      title: '导出说明',
      singleCardMode: '单卡模式：一张卡一页，按图片实际尺寸导出，正反面顺序排列',
      printSheetMode: '打印纸模式：按纸张规格排版，带切割辅助线，正反面页对应',
      landscapeNote: '注意：横向卡牌会自动旋转为纵向以便打印'
    },
    exportParams: {
      title: '导出参数',
      exportMode: '导出模式',
      singleCard: '单卡模式',
      printSheet: '打印纸模式',
      images: '图片模式',
      paperSize: '纸张规格',
      prefix: '文件名前缀',
      prefixPlaceholder: '例如: MY_',
      prefixDescription: '每张卡牌文件名前缀',
      imageParams: '图片参数',
      dpi: 'DPI',
      dpiRecommendation: '建议300或更高',
      cardSize: '卡牌规格',
      bleedSize: '出血尺寸',
      noBleed: '无出血',
      bleedMode: '出血模式',
      crop: '裁剪',
      stretch: '拉伸',
      bleedModel: '出血模型',
      mirror: '镜像出血',
      lama: 'LaMa模型出血',
      exportFormat: '导出格式',
      imageQuality: '图片质量',
      outputSettings: '输出设置',
      outputFilename: '输出文件名',
      outputFolderName: '输出文件夹名',
      folderNamePlaceholder: 'pnp_images',
      folderNameDescription: '将创建以此命名的文件夹',
      pdfExtension: '.pdf',
      startExport: '开始导出 PNP PDF',
      exporting: '正在导出...'
    },
    paperSizes: {
      a4: 'A4 (210mm × 297mm)',
      a3: 'A3 (297mm × 420mm)',
      letter: 'Letter (215.9mm × 279.4mm)'
    },
    cardSizes: {
      size61x88: '61mm × 88mm',
      size61_5x88: '61.5mm × 88mm',
      size62x88: '62mm × 88mm',
      poker: '扑克牌尺寸 (63.5mm × 88.9mm)'
    },
    encounterGroupMode: {
      label: '遭遇组模式',
      description: '选择如何处理遭遇组编号',
      range: '范围模式',
      classic: '经典模式',
      rangeDescription: '使用范围编号（如11-13/20），复制卡牌图片',
      classicDescription: '生成独立编号（如11/20, 12/20, 13/20），每张卡独立导出'
    },
    exportLogs: {
      title: '导出日志',
      exporting: '导出中',
      exportComplete: '导出完成',
      openFileLocation: '打开文件位置',
      noLogsYet: '暂无日志'
    },
    messages: {
      exportSuccess: 'PNP PDF导出成功！',
      exportImagesSuccess: 'PNP 图片导出成功！',
      exportFailed: '导出失败',
      invalidPackagePath: '内容包路径无效',
      checkDataIntegrity: '请检查卡牌数据完整性或重试导出'
    }
  }
}
