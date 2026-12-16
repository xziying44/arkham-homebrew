export default {
  exit: {
    title: 'Leave project?',
    hint: 'Unsaved cards ({count})',
    discard: 'Discard changes',
    stay: 'Keep editing',
    save: 'Save and leave',
    saving: 'Saving, please wait.',
  },
  editor: {
    search: 'Find a file or path',
    noResults: 'No matching files',
    unsaved: 'Unsaved',
    reload: 'Retry',
    previewFailed: 'Preview failed. Check the card and try again.',
    reset: 'Clear this card face? Saving will overwrite the file.',
    more: 'More actions',
  },
  layout: {
    fileTree: 'File Tree',
    imagePreview: 'Image Preview',
    adjustWidth: 'Drag to adjust width'
  },
  sidebar: {
    title: 'Workspace',
    backToHome: 'Back to Home',
    navItems: {
      workspace: 'Workspace',
      deckBuilder: 'Deck Builder',
      ttsItems: 'TTS Items',
      settings: 'Settings',
      about: 'About'
    }
  },
  fileTree: {
    title: 'File Explorer',
    adjustWidth: 'Drag to adjust file tree width',
    emptyText: 'No files',
    actions: {
      goBack: 'Back',
      refresh: 'Refresh',
      create: 'Create',
      close: 'Close'
    },
    // 在 contextMenu 部分添加：
    contextMenu: {
      newFolder: 'New Folder',
      newCard: 'New Card',
      quickExport: 'Quick Export',        // 新增
      advancedExport: 'Advanced Export',  // 新增
      addBookmark: 'Add Bookmark',
      removeBookmark: 'Remove Bookmark',
      addTempWorkspace: 'Pin to Temporary Workspace',
      copy: 'Copy',
      copyRelativePath: 'Copy Relative Path',
      copyImageTag: 'Copy Image Tag',
      paste: 'Paste',
      rename: 'Rename',
      delete: 'Delete'
    },
    template: {
      entry: 'Create from Template',
      title: 'Card Template Gallery',
      player: "Player",
      encounter: "Encounter",
      large: "Full art",
      backs: "Backs",
      weakness: "Weakness",
      mine: "My templates",
      empty: "Create a template here or save a card as a template in the editor.",
      blank: "New template",
      edit: "Edit template",
      save: "Save template",
      saveAs: "Save as template",
      copy: "Save a copy",
      copySuffix: "(copy)",
      remove: "Delete template",
      confirmDelete: "Delete this template? Existing cards will be kept.",
      saved: "Saved to My templates",
      failed: "Template operation failed",
      needType: "Choose a card type first",
      templateName: "Template name",
      storage: "Saved in this workspace with both sides, excluding card IDs and export records.",
      discard: "Discard unsaved template changes?",
      library: "Back to library",
      search: "Search names or types",
      noResults: "No matching templates",
      preview: "No preview",
      invalidName: "Card names cannot contain path separators",
      builtin: "Changes to presets are saved to My templates",
      refresh: "Refresh",
      versionLabel: 'Art Version',
      version20: 'Season 2',
      version10: 'Season 1',
      nameLabel: 'Card Name',
      namePlaceholder: 'Enter a name for the new card',
      defaultName: 'New Card',
      selectHint: 'Select a template',
      create: 'Create & Edit',
      cancel: 'Cancel',
      created: 'Card created from template',
      createFailed: 'Failed to create card from template'
    },
    copyImageTag: {
    title: 'Copy Image Tag',
    widthLabel: 'Width',
    widthPlaceholder: 'e.g.: 100',
    heightLabel: 'Height',
    heightPlaceholder: 'e.g.: 100',
    offsetLabel: 'Y-Offset',
    offsetPlaceholder: 'e.g.: -2',
    centerLabel: 'Center',
    preview: 'Preview:',
    cancel: 'Cancel',
    confirm: 'Confirm'
    },
    // 新增 quickExport 部分：
    quickExport: {
      title: 'Quick Batch Export',
      directory: 'Directory',
      foundCards: 'Found Cards',
      cpuCores: 'CPU Cores',
      activeThreads: 'Active Threads',
      processing: 'Processing...',
      completed: 'Export Completed',
      currentTasks: 'Current Tasks:',
      logs: 'Export Logs:',
      cancel: 'Cancel',
      stop: 'Stop',
      start: 'Start Export',
      close: 'Close',
      scanning: 'Scanning card files...',
      noCardsFound: 'No exportable card files found',
      scanFailed: 'Failed to scan directory',
      foundCardsLog: 'Found card files',
      threadsLog: 'Using threads',
      startLog: 'Starting quick batch export...',
      usingThreads: 'Using {count} concurrent threads',
      exportSuccess: '✓ {name}: Export successful',
      exportFailed: '✗ {name}: Export failed - {error}',
      completedLog: 'Export completed: {success}/{total}',
      failedCount: 'Failed count: {count}',
      userStopped: 'User stopped export',
      quickExportCompleted: 'Quick export completed: {success}/{total} cards',
      partialSuccess: 'Partial success: {success} succeeded, {failed} failed',
      stopping: 'Stopping export...'
    },

    // 新增 advancedExport 部分：
    advancedExport: {
      title: 'Advanced Export Settings',
      exportInfo: 'Export Information',
      directory: 'Directory',
      card: 'Card',
      foundCards: 'Found Cards',
      sheets: 'sheets',
      exportParams: 'Export Parameters',
      format: {
        label: 'Export Format',
        png: 'PNG',
        jpg: 'JPG'
      },
      quality: {
        label: 'Image Quality',
        recommended: '95% (Recommended)',
        highest: '100% (Highest Quality)'
      },
      size: {
        label: 'Export Size',
        standard: '63.5mm × 88.9mm (2.5″ × 3.5″)'
      },
      dpi: {
        label: 'DPI Setting'
      },
      bleed: {
        label: 'Bleed Specification',
        none: '0mm (No Bleed)',
        standard: '2mm (Standard Bleed)',
        enhanced: '3mm (Enhanced Bleed)'
      },
      bleedMode: {
        label: 'Bleed Mode',
        crop: 'Crop (Keep Ratio)',
        stretch: 'Stretch (Fill Size)'
      },
      bleedModel: {
        label: 'Bleed Model',
        mirror: 'Mirror Bleed (Fast)',
        lama: 'LaMa Model Bleed (High Quality)'
      },
      lamaGuide: {
        text: 'Lama Cleaner Installation Guide:',
        link: 'Click to view'
      },
      saturation: {
        label: 'Saturation'
      },
      brightness: {
        label: 'Brightness'
      },
      gamma: {
        label: 'Gamma'
      },
      progress: {
        exporting: 'Exporting: {current} / {total}',
        completed: 'Export completed!'
      },
      logs: 'Export Logs:',
      cancel: 'Cancel',
      stop: 'Stop',
      start: 'Start Export',
      close: 'Close',
      scanning: 'Scanning card files...',
      noCardsFound: 'No exportable card files found',
      prepareFailed: 'Failed to prepare advanced export',
      startLog: 'Starting advanced export...',
      paramsLog: 'Export parameters: Format={format}, DPI={dpi}, Bleed={bleed}mm',
      exportSuccess: '✓ {name}: Export successful',
      exportFailed: '✗ {name}: Export failed - {error}',
      completedLog: 'Advanced export completed: {success}/{total}',
      failedCount: 'Failed count: {count}',
      userStopped: 'User stopped advanced export',
      advancedExportCompleted: 'Advanced export completed: {success}/{total} cards',
      partialSuccess: 'Partial success: {success} succeeded, {failed} failed',
      stopping: 'Stopping advanced export...',
      validationFailed: 'Validation failed: {errors}',
      exportError: 'Export failed'
    },
    createFolder: {
      title: 'New Folder',
      label: 'Folder Name',
      placeholder: 'Please enter folder name',
      cancel: 'Cancel',
      confirm: 'OK'
    },
    createCard: {
      importImage: 'Import from card image',
      blank: 'New blank card',
      other: 'Other ways to create',
      title: 'New Card',
      label: 'Card Filename',
      placeholder: 'Enter a filename',
      cancel: 'Cancel',
      confirm: 'Create blank card'
    },
    rename: {
      title: 'Rename',
      filenameLabel: 'Filename',
      filenamePlaceholder: 'Please enter filename',
      extensionLabel: 'Extension',
      extensionPlaceholder: 'Please enter extension (without dot)',
      preview: 'Preview:',
      cancel: 'Cancel',
      confirm: 'OK'
    },
    delete: {
      title: 'Delete Confirmation',
      warning: 'Warning',
      confirmText: 'This operation cannot be undone. Are you sure you want to delete?',
      pathLabel: 'Path:',
      folderPrefix: 'Folder:',
      filePrefix: 'File:',
      cancel: 'Cancel',
      confirm: 'Delete'
    },
    batchExport: {
      title: 'Batch Export Cards',
      directory: 'Target Directory',
      foundCards: 'Found Cards',
      cpuCores: 'CPU Cores',
      threadsUsing: 'Threads Using',
      processing: 'Processing',
      completed: 'Batch Export Completed',
      currentTasks: 'Current Tasks',
      logs: 'Export Logs',
      cancel: 'Cancel',
      stop: 'Stop',
      start: 'Start Export',
      close: 'Close',
      scanning: 'Scanning directory...',
      noCardsFound: 'No card files found in directory',
      scanFailed: 'Failed to scan directory',
      foundCardsLog: 'Found card files',
      usingThreads: 'Using threads',
      startLog: 'Starting batch export',
      abortedLog: 'Batch export aborted',
      processingLog: 'Processing',
      validationFailed: 'Card data validation failed',
      exportSuccess: 'Export successful',
      exportFailed: 'Export failed',
      failedExports: 'Failed exports',
      completedLog: 'Batch export completed',
      allCompleted: 'Successfully exported {successCount} cards out of {totalCount}!',
      partialSuccess: 'Export completed: {successCount} successful, {errorCount} failed',
      stopping: 'Stopping batch export...',
      progressDetail: 'Progress Detail',
      total: 'Total',
      remaining: 'Remaining',
      userStopped: 'User stopped batch export'
    },
    validation: {
      folderNameRequired: 'Please enter folder name',
      folderNameLength: 'Folder name length should be 1-50 characters',
      folderNameInvalid: 'Folder name cannot contain special characters \\/:*?"<>',
      cardNameRequired: 'Please enter card filename',
      cardNameLength: 'Card filename length should be 1-50 characters',
      cardNameInvalid: 'Card filename cannot contain special characters \\/:*?"<>',
      filenameRequired: 'Please enter filename',
      filenameLength: 'Filename length should be 1-50 characters',
      filenameInvalid: 'Filename cannot contain special characters \\/:*?"<>.',
      extensionInvalid: 'Extension cannot contain special characters \\/:*?"<>.'
    },
    messages: {
      loadFailed: 'Failed to load file tree',
      loadFailedNetwork: 'Failed to load file tree, please check service connection',
      createFolderSuccess: 'Folder created successfully',
      createFolderFailed: 'Failed to create folder',
      createFolderFailedRetry: 'Failed to create folder, please try again',
      createCardSuccess: 'Card created successfully',
      createCardFailed: 'Failed to create card',
      createCardFailedRetry: 'Failed to create card, please try again',
      renameSuccess: 'Renamed successfully',
      renameFailed: 'Failed to rename',
      renameFailedRetry: 'Failed to rename, please try again',
      deleteSuccess: 'Deleted successfully',
      deleteFailed: 'Failed to delete',
      deleteFailedRetry: 'Failed to delete, please try again',
      copySuccess: 'File copied successfully',
      copyFailed: 'Copy failed, only card files can be copied',
      copyRelativePathSuccess: 'Relative path copied: {path}',
      copyRelativePathFailed: 'Failed to copy relative path',
      copyImageTagSuccess: 'Image tag copied to clipboard',  // 新增
      copyImageTagFailed: 'Failed to copy image tag',  // 新增
      pasteSuccess: 'File pasted successfully',
      pasteFailed: 'Paste failed',
      pasteNoContent: 'No content to paste in clipboard',
      pasteInvalidTarget: 'Files can only be pasted in directories',
      pasteFileExists: 'File already exists, cannot paste',
      bookmarkUnsupported: 'Only card files support bookmarks',
      bookmarkExists: '{name} is already bookmarked',
      bookmarkAdded: '{name} bookmarked',
      bookmarkRemoved: '{name} removed from bookmarks',
      bookmarkSyncFailed: 'Failed to sync bookmarks, please try again'
    },
    bookmarks: {
      onlyLabel: 'Show bookmarks only',
      emptyHint: 'No bookmarked cards yet'
    },
    multiSelect: {
      modeLabel: 'Multi-select',
      selectAll: 'Select All',
      deselectAll: 'Deselect All',
      selectedCount: '{count} cards selected'
    },
    tempWorkspace: {
      title: 'Temporary Workspace',
      clear: 'Clear',
      empty: 'Drag cards here to build a focused list',
      unsupported: 'Only card files can be added to the temporary workspace',
      duplicate: '{name} is already in the temporary workspace',
      added: '{name} added to temporary workspace',
      removed: '{name} removed from temporary workspace',
      cleared: 'Temporary workspace cleared',
      missing: 'Unable to locate this card in the file tree'
    }
  },
  imagePreview: {
    title: 'Image Preview',
    adjustHeight: 'Resize preview height',
    stack: 'Stack preview above editor',
    split: 'Place preview beside editor',
    adjustWidth: 'Drag to adjust preview area width',
    emptyText: 'Select an image to preview',
    frontSide: 'Front',
    backSide: 'Back',
    loadingText: 'Generating card...',
    controls: {
      expand: 'Open large preview',
      zoomIn: 'Zoom In',
      zoomOut: 'Zoom Out',
      fitToWindow: 'Fit to Window',
      copyImage: 'Copy Image'
    },
    messages: {
      copySuccess: 'Image copied to clipboard',
      copyNotSupported: 'Current browser does not support copy functionality',
      copyFailed: 'Copy failed: Please check network connection or try again',
      copyPermissionDenied: 'Copy failed: Browser blocked clipboard access permission',
      copyImageFetchFailed: 'Copy failed: Unable to fetch image data',
      copyInvalidFormat: 'Copy failed: Not a valid image format',
      imageLoadFailed: 'Failed to load image',
      notImageFormat: 'Selected file is not an image format'
    }
  },
  modals: {
    close: '✕'
  }
}
