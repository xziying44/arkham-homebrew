export default {
  instructions: '操作说明',
  goToSettings: '打开设置',
  recommended: '推荐',
  unknownError: '未知错误',
  exportFirstTip: '请先导出牌库正反面拼图。',
  uploadFrontImageFailed: '正面上传失败 · {error}',
  uploadBackImageFailed: '背面上传失败 · {error}',
  completeStepsTip: '请先导出图片，填写正反面直链。',
  ttsErrors: {
    11001: '请选择牌库并填写正反面图片链接。',
    11002: '请检查正面图片链接。',
    11003: '请检查背面图片链接。',
    11004: '请检查牌库封面以及 TTS 收藏目录的写入权限。',
    11005: '导出失败，请查看服务日志。'
  },
  // 扁平别名，便于直接调用
  confirm: '确认',
  cancel: '取消',

  // 通用按钮
  buttons: {
    confirm: '确认',
    cancel: '取消',
    save: '保存',
    close: '关闭',
    refresh: '刷新',
    edit: '编辑',
    delete: '删除',
    back: '返回',
    next: '下一步',
    previous: '上一步',
    loading: '加载中...',
    saving: '保存中...'
  },
  
  // 通用状态
  status: {
    online: '已连接',
    offline: '离线',
    success: '成功',
    error: '错误',
    warning: '警告',
    info: '信息'
  },
  
  // 通用消息
  messages: {
    operationSuccess: '操作成功！',
    operationFailed: '操作失败',
    networkError: '网络连接错误',
    serverError: '服务器错误',
    confirmDelete: '确定要删除吗？此操作不可撤销。'
  }
}
