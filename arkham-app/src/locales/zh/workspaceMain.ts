export default {
  exit: {
    title: '离开项目？',
    hint: '还有 {count} 张卡牌未保存。',
    discard: '放弃修改',
    stay: '继续编辑',
    save: '保存并离开',
    saving: '正在保存，请稍候。',
  },
  editor: {
    search: '按文件名或路径查找',
    noResults: '没有匹配的文件',
    unsaved: '未保存',
    reload: '重新加载',
    previewFailed: '预览失败，请检查卡牌内容后重试。',
    reset: '清空当前卡面的内容？保存后将覆盖原文件。',
    more: '更多操作',
  },
  layout: {
    fileTree: '文件树',
    imagePreview: '图片预览',
    adjustWidth: '拖拽调整宽度'
  },
  sidebar: {
    title: '工作区',
    backToHome: '返回首页',
    navItems: {
      workspace: '工作区',
      deckBuilder: '牌库制作',
      ttsItems: 'TTS物品',
      settings: '其他设置',
      about: '关于'
    }
  },
  fileTree: {
    title: '文件资源管理器',
    adjustWidth: '拖拽调整文件树宽度',
    emptyText: '暂无文件',
    actions: {
      goBack: '返回',
      refresh: '刷新',
      create: '新建',
      close: '关闭'
    },
    contextMenu: {
      newFolder: '新建文件夹',
      newCard: '新建卡牌',
      quickExport: '快速导出',      // 新增
      advancedExport: '高级导出',   // 新增
      addBookmark: '添加到书签',
      removeBookmark: '从书签移除',
      addTempWorkspace: '加入临时工作区',
      copy: '复制',
      copyRelativePath: '复制相对路径',
      copyImageTag: '复制图片标签',
      paste: '粘贴',
      rename: '重命名',
      delete: '删除'
    },
    template: {
      entry: '从模板创建',
      title: '卡牌模板库',
      player: "玩家卡",
      encounter: "遭遇卡",
      large: "大画卡",
      backs: "卡背",
      weakness: "弱点卡",
      mine: "我的模板",
      empty: "暂无自定义模板。可新建模板，或在卡牌编辑器中选择“保存为模板”。",
      blank: "新建模板",
      edit: "编辑模板",
      save: "保存模板",
      saveAs: "保存为模板",
      copy: "另存为模板",
      copySuffix: "（副本）",
      remove: "删除模板",
      confirmDelete: "确认删除这个模板？已创建的卡牌会保留。",
      saved: "已保存到我的模板",
      failed: "模板操作失败",
      needType: "请先选择卡牌类型",
      templateName: "模板名称",
      storage: "保存在当前工作区，保留正反面内容，移除原卡编号与导出记录。",
      discard: "放弃未保存的模板修改？",
      library: "返回模板库",
      search: "搜索名称或卡型",
      noResults: "无匹配模板",
      preview: "暂无预览",
      invalidName: "卡牌名称不能包含路径分隔符",
      builtin: "内置模板的修改将保存到“我的模板”",
      refresh: "刷新",
      versionLabel: '卡图版本',
      version20: '第二季',
      version10: '第一季',
      nameLabel: '卡牌名称',
      namePlaceholder: '请输入新卡名称',
      defaultName: '新卡牌',
      selectHint: '请选择一个模板',
      create: '创建并编辑',
      cancel: '取消',
      created: '已从模板创建卡牌',
      createFailed: '从模板创建卡牌失败'
    },
    copyImageTag: {
        title: '复制图片标签',
        widthLabel: '宽度',
        widthPlaceholder: '例如：100',
        heightLabel: '高度',
        heightPlaceholder: '例如：100',
        offsetLabel: 'Y轴偏移',
        offsetPlaceholder: '例如：-2',
        centerLabel: '是否居中',
        preview: '预览：',
        cancel: '取消',
        confirm: '确认'
      },
    // 新增 quickExport 部分：
    quickExport: {
      title: '快速批量导出',
      directory: '目录',
      foundCards: '发现卡牌',
      cpuCores: 'CPU核心数',
      activeThreads: '使用线程',
      processing: '正在处理中...',
      completed: '导出完成',
      currentTasks: '当前任务:',
      logs: '导出日志:',
      cancel: '取消',
      stop: '停止',
      start: '开始导出',
      close: '关闭',
      scanning: '正在扫描卡牌文件...',
      noCardsFound: '未找到可导出的卡牌文件',
      scanFailed: '扫描目录失败',
      foundCardsLog: '发现卡牌文件',
      threadsLog: '使用线程数',
      startLog: '开始快速批量导出...',
      usingThreads: '使用 {count} 个线程并发处理',
      exportSuccess: '✓ {name}: 导出成功',
      exportFailed: '✗ {name}: 导出失败 - {error}',
      completedLog: '导出完成: {success}/{total}',
      failedCount: '失败数量: {count}',
      userStopped: '用户停止了导出',
      quickExportCompleted: '快速导出完成: {success}/{total} 张卡牌',
      partialSuccess: '部分导出成功: {success} 成功, {failed} 失败',
      stopping: '正在停止导出...'
    },
    // 新增 advancedExport 部分：
    advancedExport: {
      title: '高级导出设置',
      exportInfo: '导出信息',
      directory: '目录',
      card: '卡牌',
      foundCards: '发现卡牌',
      sheets: '张',
      exportParams: '导出参数设置',
      format: {
        label: '导出格式',
        png: 'PNG',
        jpg: 'JPG'
      },
      quality: {
        label: '图片质量',
        recommended: '95%（推荐）',
        highest: '100%（最高质量）'
      },
      size: {
        label: '导出尺寸',
        standard: '63.5mm × 88.9mm (2.5″ × 3.5″)'
      },
      dpi: {
        label: 'DPI设置'
      },
      bleed: {
        label: '出血规格',
        none: '0mm（无出血）',
        standard: '2mm（标准出血）',
        enhanced: '3mm（加强出血）'
      },
      bleedMode: {
        label: '出血模式',
        crop: '裁剪（保持比例）',
        stretch: '拉伸（填满尺寸）'
      },
      bleedModel: {
        label: '出血模型',
        mirror: '镜像出血（速度快）',
        lama: 'LaMa模型出血（质量高）'
      },
      lamaGuide: {
        text: 'Lama Cleaner 安装指南:',
        link: '点击查看'
      },
      saturation: {
        label: '饱和度'
      },
      brightness: {
        label: '亮度'
      },
      gamma: {
        label: '伽马值'
      },
      progress: {
        exporting: '正在导出: {current} / {total}',
        completed: '导出完成！'
      },
      logs: '导出日志:',
      cancel: '取消',
      stop: '停止',
      start: '开始导出',
      close: '关闭',
      scanning: '正在扫描卡牌文件...',
      noCardsFound: '未找到可导出的卡牌文件',
      prepareFailed: '准备高级导出失败',
      startLog: '开始高级导出...',
      paramsLog: '导出参数: 格式={format}, DPI={dpi}, 出血={bleed}mm',
      exportSuccess: '✓ {name}: 导出成功',
      exportFailed: '✗ {name}: 导出失败 - {error}',
      completedLog: '高级导出完成: {success}/{total}',
      failedCount: '失败数量: {count}',
      userStopped: '用户停止了高级导出',
      advancedExportCompleted: '高级导出完成: {success}/{total} 张卡牌',
      partialSuccess: '部分导出成功: {success} 成功, {failed} 失败',
      stopping: '正在停止高级导出...',
      validationFailed: '验证失败: {errors}',
      exportError: '导出失败'
    },
    createFolder: {
      title: '新建文件夹',
      label: '文件夹名称',
      placeholder: '请输入文件夹名称',
      cancel: '取消',
      confirm: '确定'
    },
    createCard: {
      importImage: '从其他语言卡图导入',
      blank: '新建空白卡牌',
      other: '其他创建方式',
      title: '新建卡牌',
      label: '卡牌文件名',
      placeholder: '输入文件名',
      cancel: '取消',
      confirm: '创建空白卡牌'
    },
    rename: {
      title: '重命名',
      filenameLabel: '文件名',
      filenamePlaceholder: '请输入文件名',
      extensionLabel: '扩展名',
      extensionPlaceholder: '请输入扩展名（不含点号）',
      preview: '预览:',
      cancel: '取消',
      confirm: '确定'
    },
    delete: {
      title: '删除确认',
      warning: '警告',
      confirmText: '此操作不可恢复，请确认是否删除？',
      pathLabel: '路径:',
      folderPrefix: '文件夹:',
      filePrefix: '文件:',
      cancel: '取消',
      confirm: '删除'
    },
    batchExport: {
      title: '批量导出卡牌',
      directory: '目标目录',
      foundCards: '发现卡牌',
      cpuCores: 'CPU核心数',
      threadsUsing: '使用线程数',
      processing: '正在处理',
      completed: '批量导出完成',
      currentTasks: '当前处理任务',
      logs: '导出日志',
      cancel: '取消',
      stop: '停止',
      start: '开始导出',
      close: '关闭',
      scanning: '正在扫描目录...',
      noCardsFound: '目录中没有找到卡牌文件',
      scanFailed: '扫描目录失败',
      foundCardsLog: '发现卡牌文件',
      usingThreads: '使用线程数',
      startLog: '开始批量导出',
      abortedLog: '批量导出已中止',
      processingLog: '正在处理',
      validationFailed: '卡牌数据验证失败',
      exportSuccess: '导出成功',
      exportFailed: '导出失败',
      failedExports: '导出失败数量',
      completedLog: '批量导出完成',
      allCompleted: '成功导出 {successCount} 张卡牌，共 {totalCount} 张！',
      partialSuccess: '导出完成：成功 {successCount} 张，失败 {errorCount} 张',
      stopping: '正在停止批量导出...',
      progressDetail: '进度详情',
      total: '总计',
      remaining: '剩余',
      userStopped: '用户停止了批量导出'
    },
    validation: {
      folderNameRequired: '请输入文件夹名称',
      folderNameLength: '文件夹名称长度在1-50个字符',
      folderNameInvalid: '文件夹名称不能包含特殊字符 \\/:*?"<>',
      cardNameRequired: '请输入卡牌文件名',
      cardNameLength: '卡牌文件名长度在1-50个字符',
      cardNameInvalid: '卡牌文件名不能包含特殊字符 \\/:*?"<>',
      filenameRequired: '请输入文件名',
      filenameLength: '文件名长度在1-50个字符',
      filenameInvalid: '文件名不能包含特殊字符 \\/:*?"<>.',
      extensionInvalid: '扩展名不能包含特殊字符 \\/:*?"<>.'
    },
    messages: {
      loadFailed: '加载文件树失败',
      loadFailedNetwork: '加载文件树失败，请检查服务连接',
      createFolderSuccess: '文件夹创建成功',
      createFolderFailed: '创建文件夹失败',
      createFolderFailedRetry: '创建文件夹失败，请重试',
      createCardSuccess: '卡牌创建成功',
      createCardFailed: '创建卡牌失败',
      createCardFailedRetry: '创建卡牌失败，请重试',
      renameSuccess: '重命名成功',
      renameFailed: '重命名失败',
      renameFailedRetry: '重命名失败，请重试',
      deleteSuccess: '删除成功',
      deleteFailed: '删除失败',
      deleteFailedRetry: '删除失败，请重试',
      copySuccess: '文件复制成功',
      copyFailed: '复制失败，只能复制卡牌文件',
      copyRelativePathSuccess: '相对路径已复制: {path}',
      copyRelativePathFailed: '复制相对路径失败',
      copyImageTagSuccess: '图片标签已复制到剪贴板',  // 新增
      copyImageTagFailed: '复制图片标签失败',  // 新增
      pasteSuccess: '文件粘贴成功',
      pasteFailed: '粘贴失败',
      pasteNoContent: '剪贴板中没有可粘贴的内容',
      pasteInvalidTarget: '只能在目录中粘贴文件',
      pasteFileExists: '文件已存在，无法粘贴',
      bookmarkUnsupported: '仅支持为卡牌文件添加书签',
      bookmarkExists: '{name} 已在书签中',
      bookmarkAdded: '已为 {name} 添加书签',
      bookmarkRemoved: '已从书签移除 {name}',
      bookmarkSyncFailed: '同步书签失败，请稍后重试'
    },
    bookmarks: {
      onlyLabel: '仅显示书签卡牌',
      emptyHint: '暂无书签卡牌'
    },
    multiSelect: {
      modeLabel: '多选模式',
      selectAll: '全选',
      deselectAll: '取消全选',
      selectedCount: '已选择 {count} 张卡牌'
    },
    tempWorkspace: {
      title: '临时工作区',
      clear: '清空',
      empty: '拖动卡牌到此处以建立临时列表',
      unsupported: '仅支持将卡牌文件加入临时工作区',
      duplicate: '{name} 已在临时工作区',
      added: '{name} 已加入临时工作区',
      removed: '{name} 已从临时工作区移除',
      cleared: '临时工作区已清空',
      missing: '无法在文件树中找到该卡牌'
    }
  },
  imagePreview: {
    title: '图片预览',
    adjustHeight: '拖动调整预览区高度',
    stack: '改为上下布局',
    split: '改为左右布局',
    adjustWidth: '拖拽调整预览区宽度',
    emptyText: '选择图片进行预览',
    frontSide: '正面',
    backSide: '反面',
    loadingText: '正在生成卡牌...',
    controls: {
      expand: '查看大图',
      zoomIn: '放大',
      zoomOut: '缩小',
      fitToWindow: '适应窗口',
      copyImage: '复制图片'
    },
    messages: {
      copySuccess: '图片已复制到剪贴板',
      copyNotSupported: '当前浏览器不支持复制功能',
      copyFailed: '复制失败：请检查网络连接或重试',
      copyPermissionDenied: '复制失败：浏览器阻止了剪贴板访问权限',
      copyImageFetchFailed: '复制失败：无法获取图片数据',
      copyInvalidFormat: '复制失败：不是有效的图片格式',
      imageLoadFailed: '加载图片失败',
      notImageFormat: '选中的文件不是图片格式'
    }
  },
  modals: {
    close: '✕'
  }
}
