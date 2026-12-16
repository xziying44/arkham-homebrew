export default {
  title: 'Content Package Management',
  languages: {
    zh: 'Chinese',
    en: 'English'
  },
  packageTypes: {
    investigators: 'Investigators',
    player_cards: 'Player Cards',
    campaign: 'Campaign'
  },
  statusOptions: {
    draft: 'Draft',
    alpha: 'Alpha',
    beta: 'Beta',
    complete: 'Complete',
    final: 'Final'
  },
  editor: {
    tabs: {
      info: 'Basic Info',
      cards: 'Card Management',
      encounters: 'Encounter Sets',
      export: 'Export Settings',
      numbering: 'Package layout',
      onlineExport: 'Online Export'
    },
    sections: {
      banner: 'Banner Preview',
      basicInfo: 'Basic Info',
      cards: 'Card Management',
      encounters: 'Encounter Sets Management',
      export: 'Export Settings'
    },
    fields: {
      code: 'ID',
      slug: 'Package Slug',
      arkhambuildImageBase: 'Local Card Image Base URL',
      arkhamhorrorHomebrewRoot: 'ArkhamHorror Image Root',
      name: 'Name',
      description: 'Description',
      author: 'Author',
      language: 'Language',
      types: 'Package Types',
      status: 'Status',
      dateUpdated: 'Updated Date',
      generator: 'Generator',
      externalLink: 'External Link',
      banner: 'Banner'
    },
    editMeta: {
      title: 'Edit Package Info',
      namePlaceholder: 'Enter package name',
      slugPlaceholder: 'Enter a stable package slug (e.g. local-dev), used as card code prefix :slug:NNN',
      arkhambuildImageBasePlaceholder: 'Local card image service base (e.g. http://localhost:8080/img/arkham); leave empty to skip auto image_url',
      arkhamhorrorHomebrewRootPlaceholder: 'ArkhamHorror frontend/homebrew dir (e.g. /home/you/Projects/ArkhamHorror/frontend/homebrew); AVIF will be written to <root>/<slug>/img/cards/',
      descriptionPlaceholder: 'Enter package description',
      authorPlaceholder: 'Enter author name',
      externalLinkPlaceholder: 'Optional: Enter external link URL',
      bannerUrl: 'Banner URL',
      bannerUrlPlaceholder: 'Enter banner image URL',
      bannerFile: 'Banner File',
      dragToUpload: 'Click or drag image here to upload',
      uploadHint: 'Supports JPG, PNG, GIF and other formats',
      saveSuccess: 'Saved successfully'
    },
    noBanner: 'No banner'
  },
  actions: {
    newPackage: 'New Package',
    refresh: 'Refresh',
    delete: 'Delete',
    cancel: 'Cancel',
    create: 'Create',
    save: 'Save'
  },
  panels: {
    myPackages: 'My Packages'
  },
  packageList: {
    empty: 'No packages yet',
    emptyDesc: 'Click the top-right button to create your first package'
  },
  noSelection: {
    title: 'Please select a package',
    description: 'Select a package from the left list to edit, or create a new package'
  },
  forms: {
    newPackage: {
      title: 'Create New Package',
      name: 'Name',
      namePlaceholder: 'Enter package name',
      description: 'Description',
      descriptionPlaceholder: 'Enter package description',
      author: 'Author',
      authorPlaceholder: 'Enter author name',
      language: 'Language',
      types: 'Package Types',
      externalLink: 'External Link',
      externalLinkPlaceholder: 'Optional: Enter external link URL',
      banner: 'Banner',
      bannerUrl: 'Banner URL',
      bannerUrlPlaceholder: 'Enter banner image URL',
      bannerFile: 'Banner File',
      dragToUpload: 'Click or drag image here to upload',
      uploadHint: 'Supports JPG, PNG, GIF and other formats'
    },
    validation: {
      nameRequired: 'Please enter a name',
      nameLength: 'Name length should be between 1-100 characters',
      namePattern: 'Name cannot contain special characters',
      descriptionRequired: 'Please enter a description',
      descriptionLength: 'Description length should be between 1-1000 characters',
      authorRequired: 'Please enter an author',
      authorLength: 'Author length should be between 1-100 characters',
      languageRequired: 'Please select a language',
      typesRequired: 'Please select at least one package type'
    }
  },
  deleteDialog: {
    title: 'Delete Confirmation',
    warning: 'Warning',
    message: 'Are you sure you want to delete package "{name}"? This action cannot be undone.'
  },
  messages: {
    refreshSuccess: 'Refreshed successfully',
    loadFailed: 'Load failed',
    createSuccess: 'Created successfully',
    createFailed: 'Create failed',
    saveSuccess: 'Saved successfully',
    saveFailed: 'Save failed',
    deleteSuccess: 'Deleted successfully',
    deleteFailed: 'Delete failed',
    readBannerFailed: 'Failed to read banner file',
    addCardSuccess: 'Successfully added {count} cards',
    addCardFailed: 'Failed to add cards',
    cardDeleted: 'Card deleted',
    bannerUploadSuccess: 'Banner uploaded successfully',
    cardUploadSuccess: 'Card uploaded successfully',
    batchUploadSuccess: 'Batch upload successful! Total {count} cards uploaded',
    batchUploadCompleted: 'Batch upload completed: {success} successful, {failure} failed',
    noCardsToUpload: 'No cards to upload',
    imageHostConfigIncomplete: 'Image hosting configuration incomplete, please configure first',
    batchUploadFailed: 'Batch upload failed',
    batchPreparing: 'Preparing batch upload...',
    batchStarting: 'Starting batch upload...',
    batchUploading: 'Uploading: {filename} ({index}/{total})',
    noModifiedCards: 'No modified cards'
  },
  cards: {
    empty: {
      title: 'No cards added yet',
      description: 'Click the "Add Card" button above to start adding'
    },
    status: {
      unsupported: 'Unsupported (v{version})',
      supported: 'v{version}',
      generating: 'Generation failed',
      generationStopped: 'Stopped',
      versionCheckFailed: 'Version check failed'
    },
    modifiedTag: 'Modified',
    actions: {
      addCard: 'Add Card'
    },
    dialog: {
      title: 'Add Card'
    }
  },
  export: {
    notImplemented: {
      title: 'Export feature in development',
      description: 'This feature will be implemented in future versions'
    },
    tts: {
      title: 'Tabletop Simulator items',
      description: 'Create a TTS JSON file with cards that have local or hosted images.',
      packageName: 'Package Name',
      cardCount: 'Card Count',
      cardsWithImages: 'Cards with Images',
      exportStatus: 'Export Status',
      canExport: 'Can Export',
      outdated: 'Outdated image',
      outdatedHint: 'Layout changed. Update images in Cards before exporting. TTS uses existing images.',
      needImages: 'Need to Generate Images',
      cardExportStatus: 'Card Export Status',
      exportTTSItems: 'Export TTS items',
      exportLogs: 'Export Logs',
      close: 'Close',
      openFolder: 'Open Folder'
    },
    arkhamdb: {
      title: 'ArkhamDB expansion',
      description: 'Include all card attributes, tags and metadata for an expansion on arkham.build.',
      packageName: 'Package Name',
      cardCount: 'Card Count',
      packageCode: 'Package Code',
      alwaysExportable: 'Can Export',
      exportStatus: 'Export Status',
      exportDescription: 'Export Description',
      exportDetails: [
        '• Exported JSON file contains ArkhamDB format data for all cards',
        '• Can be directly used for expansion pack upload on arkham.build website',
        '• Contains complete card attributes, tags and metadata information'
      ],
      exportArkhamDB: 'Export ArkhamDB',
      exportLogs: 'ArkhamDB Export Logs',
      close: 'Close',
      openFolder: 'Open Folder',
      success: {
        ttsExportSuccess: 'TTS items exported successfully!',
        arkhamdbExportSuccess: 'ArkhamDB format exported successfully!'
      }
    },
    arkhambuild: {
      title: 'arkham.build custom content',
      description: 'After the first export, only changed cards, affected data and missing images are updated.',
      skipImages: 'Image export skipped',
      openImages: 'Open image folder',
      openFailed: 'Could not open the image folder',
      jsonSummary: 'JSON · {converted} converted, {reused} reused, {removed} removed',
      imageSummary: 'Images · {rendered} rendered, {reused} reused',
      unchanged: 'JSON unchanged. The existing file was kept.',
      packageName: 'Package Name',
      cardCount: 'Card Count',
      slug: 'Package Slug',
      alwaysExportable: 'Can Export',
      exportStatus: 'Export Status',
      exportDescription: 'Export Description',
      exportDetails: [
        '• Card code = :slug:NNN (e.g. :local-dev:001), auto-generated and editable',
        '• Import via arkham.build Settings → Fan-made content → Import from file',
        '• Same code must match ArkhamHorror built-in Homebrew cards for deck import'
      ],
      exportArkhambuild: 'Export arkham.build',
      onlyJson: 'JSON only (skip card images)',
      onlyJsonHint: 'Tick when the card images are already exported or the default backs are used',
      success: {
        arkhambuildExportSuccess: 'arkham.build custom content exported successfully!'
      }
    }
  },
  tags: {
    edit: {
      title: 'Edit Card Tags - {filename}',
      description: 'Set special attribute tags for cards, these tags will be retained during export',
      permanent: {
        label: 'Permanent Card',
        description: 'Permanent cards do not count towards deck size, are not removed from the game, and are set up on the field at the start of the game'
      },
      exceptional: {
        label: 'Exceptional Card',
        description: 'Exceptional cards cost double the experience points, and only one copy can be purchased'
      },
      myriad: {
        label: 'Myriad Card',
        description: 'Myriad cards can have 3 copies in a deck, and purchasing multiple copies only costs experience once'
      },
      exile: {
        label: 'Exile',
        description: 'Exile cards can be removed from the game under specific conditions'
      },
      preview: 'Current Tags Preview',
      save: 'Save',
      cancel: 'Cancel'
    }
  },
  encounters: {
    dragToReorder: 'Drag to reorder',
    empty: {
      title: 'No encounter sets yet',
      description: 'Click refresh button to load encounter sets'
    },
    error: {
      noPackagePath: 'Content package path invalid',
      refreshFailed: 'Failed to refresh encounter sets: {message}',
      noEncountersToUpload: 'No encounter sets to upload',
      noIconData: 'No encounter set icon data found',
      batchUploadFailed: 'Batch upload failed: {message}'
    },
    success: {
      refreshSuccess: 'Successfully refreshed {count} encounter sets',
      uploadSuccess: 'Encounter set uploaded successfully',
      orderUpdated: 'Encounter set order updated',
      batchUploadSuccess: 'Batch upload successful! Total {count} encounter sets uploaded'
    },
    messages: {
      batchPreparing: 'Preparing batch upload...',
      batchStarting: 'Starting batch upload...',
      batchUploading: 'Uploading: {name} ({index}/{total})',
      batchUploadCompleted: 'Batch upload completed: {success} successful, {failure} failed'
    }
  },
  upload: {
    button: {
      uploadToCloud: 'Upload to Cloud',
      reuploadToCloud: 'Re-upload to Cloud',
      uploadCard: 'Upload This Card',
      reupload: 'Re-upload'
    },
    dialog: {
      selectImageHost: 'Select Image Host Service',
      steamMode: 'Steam Cloud',
      steamModeDescription: 'No third-party host setup required. The app will generate local HTTP image URLs for TTS to load before uploading them into Steam Cloud.',
      steamGuideTitle: 'Steam Cloud Upload Guide',
      steamGuideWarning: 'The most important step is to save the object back into your saved objects after upload, otherwise you may lose it after closing the game.',
      steamGuideStep1: 'Export with Steam Cloud mode first so the generated JSON uses local HTTP image URLs.',
      steamGuideStep2: 'Place the exported JSON file into the TTS saved objects directory.',
      steamGuideStep3: 'Open TTS, start an empty table, and load the exported object onto the table.',
      steamGuideStep4: 'Open the top menu "MOD" and enter "Steam Cloud Manager".',
      steamGuideStep5: 'Create a folder there so you can organize these uploaded assets.',
      steamGuideStep6: 'Click "Upload All Loaded Files" and wait for the green success notice.',
      steamGuideStep7: 'After upload succeeds, right-click the object on the table and save it back into your saved objects.',
      steamGuideImage1Alt: 'Steam Cloud manager guide image 1',
      steamGuideImage2Alt: 'Steam Cloud manager guide image 2',
      ttsExportReady: 'After image upload completes, you can export the TTS object directly here without going back.',
      localMode: 'Local Test',
      localModeDescription: 'Local test mode: only export images to local, not upload to cloud, using file:/// format URLs',
      cloudinaryConfig: 'Cloudinary Configuration',
      cloudName: 'Cloud Name',
      apiKey: 'API Key',
      apiSecret: 'API Secret',
      folder: 'Folder',
      folderPlaceholder: 'Folder name (optional)',
      imgbbConfig: 'ImgBB Configuration',
      expirationHours: 'Expiration Time (hours)',
      expirationPlaceholder: '0 (never expires)',
      exportFormat: 'Export Format',
      imageQuality: 'Image Quality',
      uploadProgress: 'Upload Progress',
      uploadLogs: 'Upload Logs',
      preparingUpload: 'Preparing upload...',
      configSaved: 'Configuration saved',
      preparingImages: 'Preparing to export images...',
      preparingCloudUpload: 'Preparing to upload to cloud...',
      updatingData: 'Updating content package data...',
      uploadComplete: 'Upload complete',
      preparingBatchConfig: 'Preparing batch upload configuration...',
      preparingBatchUpload: 'Preparing batch upload...',
      batchUploadComplete: 'Batch upload complete',
      bannerInfo: 'Banner Information',
      cardInfo: 'Card Information',
      encounterInfo: 'Encounter Set Info',
      encounterName: 'Encounter Set Name',
      encounterCode: 'Encounter Set Code',
      currentStatus: 'Current Status',
      noBanner: 'No Banner',
      currentBanner: 'Current Banner',
      noIcon: 'No Icon',
      uploadInfo: 'Upload Information',
      imageUploadSuccess: 'Image uploaded successfully: {filename}',
      imageUploadFailed: 'Image upload failed: {filename} - {error}',
      bannerUploadComplete: 'Banner upload complete',
      cardUploadComplete: 'Card upload complete',
      batchUploadCompleteLog: 'Batch upload complete',
      cardUploadSuccessLog: 'Card {filename} upload successful',
      cardUploadFailedLog: 'Card {filename} upload failed: {error}',
      imageExportStart: 'Starting to export image: {filename}',
      imageExportSuccess: 'Image export successful: {filename}',
      imageExportFailed: 'Image export failed: {filename}',
      imageUploadStart: 'Starting to upload image: {filename}',
      imageUploadSuccessUrl: 'Image upload successful: {url}',
      localModeUrl: 'Local mode, using local URL: {url}',
      completeConfigInfo: 'Complete image hosting configuration and upload all v2.0 cards. Previously uploaded cards will be overwritten.',
      playerCardbackDetected: 'Detected player card back, using predefined URL',
      encounterCardbackDetected: 'Detected encounter card back, using predefined URL',
      uploadingImage: 'Uploading image {index}/{total}...'
    },
    error: {
      configIncomplete: 'Please complete the image hosting configuration information',
      noBannerData: 'No banner image data found',
      uploadFailed: 'Upload failed: {message}',
      packagePathInvalid: 'Content package path invalid',
      noCardsToUpload: 'No cards to upload',
      batchUploadFailed: 'Batch upload failed: {message}',
      cannotGetWorkspacePath: 'Cannot get workspace path',
      configLoadFailed: 'Configuration loading failed: {message}',
      configSaveFailed: 'Configuration saving failed: {message}',
      exportFailed: 'Export failed: {message}'
    },
    success: {
      configSaveSuccess: 'Configuration saved successfully',
      localModeNoSave: 'No configuration needs to be saved for the current mode'
    },
    status: {
      cloud: 'Cloud',
      local: 'Local',
      noImage: 'No Image',
      uploaded: 'Uploaded',
      pending: 'Pending'
    },
    title: {
      uploadBannerToCloud: 'Upload Banner to Cloud',
      uploadCardToCloud: 'Upload Card to Cloud',
      uploadEncounterToCloud: 'Upload Encounter Set to Cloud',
      batchUploadToCloud: 'Batch Upload Cards to Cloud',
      batchUploadEncountersToCloud: 'Batch Upload Encounter Sets to Cloud',
      batchUploadModified: 'Batch Upload Modified Cards',
      configureBatchUpload: 'Configure Batch Upload'
    },
    info: {
      v2CardCount: 'Total v2.0 Cards',
      cloudUploaded: 'Cloud Uploaded',
      v2CardList: 'v2.0 Card List',
      uploadProgress: 'Upload Progress',
      batchUploadCompleted: 'Batch upload completed: {success} successful, {failure} failed',
      totalEncounters: 'Total Encounter Sets',
      totalItems: 'Total Items'
    },
    action: {
      startConfiguration: 'Start Configuration ({count} cards)',
      startUpload: 'Start Upload',
      uploadToCloud: 'Upload to Cloud'
    }
  },
  numbering: {
    title: 'Card Auto Numbering',
    config: {
      title: 'Numbering Configuration',
      startNumber: 'Start Number',
      noEncounterPosition: 'No Encounter Group Position',
      positionBefore: 'Before Encounter Groups',
      positionAfter: 'After Encounter Groups',
      footerCopyright: 'Footer Copyright',
      footerCopyrightPlaceholder: 'Enter footer copyright (optional)',
      footerIcon: 'Footer Icon',
      footerIconPlaceholder: 'Select footer icon (optional)'
    },
    preview: {
      title: 'Numbering Plan Preview',
      description: 'The table below shows the card numbering plan to be applied. Please review carefully and click "Apply Plan" button.',
      totalCards: 'Total Cards',
      numberRange: 'Number Range'
    },
    table: {
      cardNumber: 'Card Number',
      filename: 'Filename',
      name: 'Card Name',
      type: 'Card Type',
      encounterGroup: 'Encounter Group',
      encounterGroupNumber: 'Encounter Group Number',
      quantity: 'Quantity'
    },
    actions: {
      generatePlan: 'Generate Plan',
      refreshBuildCode: 'Refresh build_code by slug',
      refreshBuildCodeSuccess: 'build_code refreshed',
      applyPlan: 'Apply Plan',
      cancelPlan: 'Cancel'
    },
    logs: {
      title: 'Numbering Logs'
    },
    messages: {
      planGenerateSuccess: 'Numbering plan generated successfully, total {count} cards',
      noPlanGenerated: 'No numbering plan generated',
      planApplySuccess: 'Numbering plan applied successfully, {count} cards updated',
      noCardsUpdated: 'No cards updated'
    },
    errors: {
      noPackagePath: 'Content package path invalid',
      noPlanToApply: 'No plan to apply, please generate a plan first',
      generatePlanFailed: 'Failed to generate numbering plan: {message}',
      applyPlanFailed: 'Failed to apply numbering plan: {message}'
    }
  },
  common: {
    editInfo: 'Edit Info',
    save: 'Save',
    unnamedPackage: 'Unnamed Package',
    unknown: 'Unknown',
    unknownAuthor: 'Unknown Author',
    noDescription: 'No Description',
    batchUpload: 'Batch Upload',
    batchUploadModified: 'Batch Upload Modified',
    addCard: 'Add Card',
    generationFailed: 'Generation Failed',
    unsupported: 'Unsupported',
    editTags: 'Edit Tags',
    permanent: 'Permanent',
    exceptional: 'Exceptional',
    myriad: 'Myriad',
    exile: 'Exile',
    cancel: 'Cancel',
    uploadToCloud: 'Upload to Cloud',
    close: 'Close',
    openFolder: 'Open Folder',
    cardTagsSaved: 'Card tags saved successfully',
    refresh: 'Refresh'
  },
  pnp: {
    title: 'PNP Export',
    exportStatus: {
      title: 'Export Status',
      packageName: 'Package Name',
      cardCount: 'Card Count',
      doubleSidedCards: 'Double-sided Cards',
      exportStatus: 'Export Status',
      canExport: 'Can Export',
      needDoubleSidedCards: 'Need Double-sided Cards'
    },
    description: {
      title: 'Export Instructions',
      singleCardMode: 'Single Card Mode: One card per page, exported at actual image size, front and back in sequence',
      printSheetMode: 'Print Sheet Mode: Laid out according to paper size, with cut guide lines, front and back pages corresponding',
      landscapeNote: 'Note: Landscape cards will be automatically rotated to portrait for printing'
    },
    exportParams: {
      title: 'Export Parameters',
      exportMode: 'Export Mode',
      singleCard: 'Single Card Mode',
      printSheet: 'Print Sheet Mode',
      images: 'Image Mode',
      paperSize: 'Paper Size',
      prefix: 'Filename Prefix',
      prefixPlaceholder: 'e.g. MY_',
      prefixDescription: 'Prefix for each card filename',
      imageParams: 'Image Parameters',
      dpi: 'DPI',
      dpiRecommendation: 'Recommend 300 or higher',
      cardSize: 'Card Size',
      bleedSize: 'Bleed Size',
      noBleed: 'No Bleed',
      bleedMode: 'Bleed Mode',
      crop: 'Crop',
      stretch: 'Stretch',
      bleedModel: 'Bleed Model',
      mirror: 'Mirror Bleed',
      lama: 'LaMa Model Bleed',
      exportFormat: 'Export Format',
      imageQuality: 'Image Quality',
      outputSettings: 'Output Settings',
      outputFilename: 'Output Filename',
      outputFolderName: 'Output Folder Name',
      folderNamePlaceholder: 'pnp_images',
      folderNameDescription: 'Will create a folder with this name',
      pdfExtension: '.pdf',
      startExport: 'Start Export PNP PDF',
      exporting: 'Exporting...'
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
      poker: 'Poker Size (63.5mm × 88.9mm)'
    },
    encounterGroupMode: {
      label: 'Encounter Group Mode',
      description: 'Choose how to handle encounter group numbering',
      range: 'Range Mode',
      classic: 'Classic Mode',
      rangeDescription: 'Use range numbering (e.g., 11-13/20), duplicate card images',
      classicDescription: 'Generate individual numbers (e.g., 11/20, 12/20, 13/20), export each card separately'
    },
    exportLogs: {
      title: 'Export Logs',
      exporting: 'Exporting',
      exportComplete: 'Export Complete',
      openFileLocation: 'Open File Location'
    },
    messages: {
      exportSuccess: 'PNP PDF export successful!',
      exportImagesSuccess: 'PNP images export successful!',
      exportFailed: 'Export Failed',
      invalidPackagePath: 'Content package path invalid',
      checkDataIntegrity: 'Please check card data integrity or retry export'
    }
  }
}
