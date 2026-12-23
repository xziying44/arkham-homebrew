export default {
  backOrder: {
    "heading": "Deckbuilding section order",
    "reset": "Reset order",
    "up": "Move {section} up",
    "down": "Move {section} down",
    "storyLast": "The story always appears last.",
    "moved": "{section} moved to position {position}.",
    "sections": {
      "size": "Deck size",
      "option": "Deckbuilding options",
      "requirement": "Deckbuilding requirements",
      "other": "Other deckbuilding requirements"
    }
  },
  icons: {
    bank: 'Library', back: 'Adjust', search: 'Search by name or code', core: 'Core 2026',
    error: 'Could not load the local icon library', credit: 'Community collection and encounter symbols',
    saveDirectory: 'Save settings to manage icons in the new directory.',
    manage: 'Icon settings', import: 'Import SVG', pick: 'Choose an icon',
    encounter: 'Encounter icon', footer: 'Footer icon', scale: 'Scale', x: 'Horizontal', y: 'Vertical',
    contrast: 'Toggle background', reset: 'Reset', cancel: 'Cancel', save: 'Save and use',
    hint: 'Drag to reposition. Offsets are percentages of the dashed icon slot. All cards using this icon in this workspace will use the saved settings.'
  },
  // FormField component
  field: {
    dreaming: 'Dream',
    dreamingHint: 'Dreaming — enter the value at the start of the text, e.g. “Dreaming 2.”',
    pleaseEnter: 'Please enter {name}',
    pleaseSelect: 'Please select {name}',
    add: 'Add {name}',
    input: 'Enter {name}',
    addItem: 'Add',
    viewFieldDescription: 'View field description',
    selectCard: 'Select card',
    clickToSelectCard: 'Select related card',
    clear: 'Clear',
    fieldDescription: 'Field Description',
    help: 'Help',
    close: 'Close',
    delete: 'Delete',
    clickOrDragToUpload: 'Click or drag image to this area to upload',
    supportedFormats: 'Support JPG, PNG, GIF, WebP formats, max size {size}',
    noAvailableEncounterGroups: 'No available encounter groups (please check configuration)',
    loadEncounterGroupsFailed: 'Failed to load encounter groups, please check encounter group directory configuration',
    unsupportedImageFormat: 'Unsupported image format, please select JPG, PNG, GIF, WebP or SVG file',
    fileSizeExceeded: 'File size exceeds limit, maximum supported {size}',
    fileReadFailed: 'File read failed',
    imageProcessFailed: 'Image processing failed, please try again',
    code: 'Card code',
    autoCode: 'Generated on export',
    moveEarlier: 'Move earlier',
    moveLater: 'Move later',
    confirmEdit: 'Apply changes',
    skillHint: 'Type or insert icons',
    insertSkill: 'Insert {name}',
    traitHint: 'Click to edit or drag to reorder',
    editItem: 'Edit item',
    moveUp: 'Move up',
    moveDown: 'Move down',
    edit: 'Edit'
  },

  // FormEditPanel component
  titleFonts: {
    label: "Card title fonts",
    zh: "Chinese",
    latin: "Latin letters",
    digit: "Digits",
    auto: "Auto",
    reset: "Reset all to auto",
    hint: "Choose a font for each kind of character in the title. Missing characters use a fallback font.",
    loadFailed: "The font list is unavailable.",
  },
  panel: {
    loadFromCacheFailed: 'Could not load the draft',
    noUnsavedFiles: 'No unsaved files',
    saveAllSuccess: 'Saved {count} files',
    saveAllPartial: 'Saved {success} files. Failed to save {failed}.',
    saveAllFailed: 'Save failed',
    expand: 'Expand',
    collapse: 'Collapse',
    close:'close',
    cardEditor: 'Card Editor',
    importJson: 'Import JSON',
    viewJson: 'View JSON',
    selectCardFileToEdit: 'Please select a card file (.card) in the file manager to edit',
    noCardSelected: 'No Card Selected',
    createOrSelectCard: 'Create or Select a Card to Edit',
    howToCreateCard: 'How to Create a Card?',
    clickPlusButton: 'Click the "+" button at the top to create a new card',
    rightClickFileTree: 'Right-click on a file tree node to create a new card',
    selectExistingCard: 'Or select an existing .card file to edit',
    getStarted: 'Let\'s start creating your card!',

    // AI assistant
    aiAssistant: '🤖 AI Card Assistant',
    describeYourCard: 'Describe the card you want',
    cardDescriptionPlaceholder: 'e.g.: Create a fire attribute attack spell card named Fireball, dealing 5 damage, costing 3 mana...',
    generateCard: 'Generate Card',
    generating: 'Generating...',
    stopGeneration: 'Stop Generation',
    clearResult: 'Clear Result',
    aiThinking: 'AI is thinking...',
    generationComplete: 'Generation Complete',
    aiThoughtProcess: '💭 AI Thought Process:',
    generatedCardData: '📋 Generated Card Data:',
    validationSuccess: '✅ Validation Success',
    validationFailed: '❌ Validation Failed',
    cardDataValid: 'Card data format is correct and can be imported into the editor',
    importToEditor: 'Import to Editor',

    // Card type
    cardType: 'Card Type',
    selectCardType: 'Select Card Type',
    artVersion: 'Art Version',
    season1: 'Season 1',
    season2: 'Season 2',
    frontSide: 'Front',
    backSide: 'Back',

    // Card properties
    cardProperties: 'Card Properties',

    language: "Language",
    selectLanguage: "Select Language",
    chinese: "Chinese",
    english: "English",
    polski: "Polski",

    // Card info
    cardInfo: 'Card Information',
    locationNight: 'Night location (cool gray on both sides)',
    agendaNight: 'Night agenda (cool gray on both sides)',
    rewardCard: 'Reward card (gold cost and level)',
    advancedTextLayout: 'Advanced Text Layout',
    illustrator: 'Illustrator',
    encounterGroupNumber: 'Encounter Group',
    cardNumber: 'Card Number',
    cardRemarks: 'Card Notes',
    cardQuantity: 'Card Quantity',
    copyright: 'Copyright',
    footerIcon: 'Footer Icon',
    footerIconHint: 'A selected PNG or SVG overrides the workspace default.',
    footerIconPlaceholder: 'Use workspace default',
    investigatorFooterType: 'Investigator Footer Style',
    investigatorFooterTypeNormal: 'Normal',
    investigatorFooterTypeBigArt: 'Full-art effects',

    // Action buttons
    saveCard: 'Save Card',
    saveAll: 'Save All',
    previewCard: 'Preview Card',
    exportImage: 'Export Image',
    reset: 'Reset',
    convertToV2: 'Convert to V2',

    // JSON modal
    currentJsonData: 'Current JSON Data',
    copyJson: 'Copy JSON',

    // Import JSON modal
    importJsonData: 'Import JSON Data',
    pasteJsonData: 'Please paste JSON data',
    pasteJsonPlaceholder: 'Please paste the JSON data to import...',
    cancel: 'Cancel',
    import: 'Import',

    // Save confirmation dialog
    saveConfirmation: 'Save Confirmation',
    unsavedChanges: 'Unsaved Changes',
    hasUnsavedChangesMessage: 'The current file has unsaved changes, do you want to save?',
    changesWillBeLost: 'If you don\'t save, your changes will be lost.',
    dontSave: 'Don\'t Save',
    save: 'Save',

    // Shortcuts
    ctrlS: 'Ctrl+S',

    // Message prompts
    noFileSelected: 'No file selected',
    cardSavedSuccessfully: 'Card saved successfully',
    saveCardFailed: 'Failed to save card',
    loadCardDataFailed: 'Failed to load card data',
    cardDataValidationFailed: 'Card data validation failed',
    generateCardImageFailed: 'Failed to generate card image',
    pleaseEnterCardNameAndType: 'Please enter card name and type first',
    cardPreviewGenerated: 'Card preview generated successfully',
    previewCardImageFailed: 'Failed to preview card image',
    noCardFileSelected: 'No card file selected',
    imageExported: 'Image exported: {filename}',
    exportImageFailed: 'Failed to export image',
    formReset: 'Form reset',
    jsonCopiedToClipboard: 'JSON copied to clipboard',
    copyFailed: 'Copy failed, please manually select text to copy',
    pleaseEnterJsonData: 'Please enter JSON data',
    jsonDataImportedSuccessfully: 'JSON data imported successfully',
    importFailed: 'Import failed',
    invalidJsonFormat: 'Invalid JSON format',

    // AI related messages
    pleaseEnterPrompt: 'Please enter prompt',
    aiGenerationFailed: 'AI generation failed',
    validationError: 'Validation failed',
    noValidAiResult: 'No valid AI generation result to import',
    aiDataImportedSuccessfully: 'AI generated card data successfully imported to editor',
    importAiResultFailed: 'Failed to import AI result',
    aiGenerationCompleted: 'AI generation completed but no valid content returned',
    aiReturnedError: 'AI returned error',
    missingRequiredFields: 'Missing required fields',
    jsonParseError: 'JSON parse error',

    // Version conversion
    convertToV2Confirm: 'Convert to Version 2.0',
    versionConvertInfo: 'Version Conversion Info',
    versionConvertDescription: 'Convert the current card to version 2.0 (double-sided card), which will create a back side for the card.',
    convertWillCreateBack: 'The system will automatically set an appropriate back type based on the card type.',
    currentCard: 'Current Card',
    currentType: 'Current Type',
    autoSetBackType: 'Will automatically set back type',
    confirmConvert: 'Confirm Convert',
    needCardNameAndType: 'Please enter card name and type first',
    versionConvertSuccess: 'Successfully converted to version 2.0!',
    versionConvertFailed: 'Version conversion failed'
  },

  // Quick Navigation
  nav: {
    jump: 'Jump to section',
    cardType: 'Card Type',
    properties: 'Properties',
    illustration: 'Illustration',
    textLayout: 'Text Layout',
    cardInfo: 'Deckbuilding & links',
    ttsScript: 'TTS Options',
    tags: 'Tags',
    deckOptions: 'Deck Options'
  },

  // Card property groups
  shortGroups: {
    basic: 'Basic',
    stats: 'Stats',
    text: 'Text',
    location: 'Site',
    encounter: 'Set',
    art: 'Art',
    other: 'More',
    deck: 'Deck',
    tts: 'TTS',
  },
  groups: {
    deck: 'Deck rules',
    tts: 'TTS',
    basic: 'Basic',
    stats: 'Stats',
    text: 'Text',
    location: 'Location',
    encounter: 'Encounter',
    art: 'Art & Assets',
    other: 'Other'
  },

  // IllustrationLayoutEditor component
  illustrationLayout: {
    title: 'Illustration Layout Settings',
    showSettings: '🎨 Show Layout Settings',
    hideSettings: '🎨 Hide Layout Settings',
    layoutMode: 'Layout Mode',
    autoCenter: 'Auto Center',
    custom: 'Custom',
    zoomHint: 'Hold Alt + Scroll to zoom',
    offset: 'Offset',
    xAxis: 'X Axis',
    yAxis: 'Y Axis',
    crop: 'Crop (px) - Original {width}x{height}',
    top: 'Top',
    bottom: 'Bottom',
    left: 'Left',
    right: 'Right',
    scale: 'Scale',
    ratio: 'Ratio',
    rotation: 'Rotation',
    angle: 'Angle',
    flip: 'Flip',
    horizontal: 'Horizontal',
    vertical: 'Vertical'
  },

  // TextBoundaryEditor component
  textBoundary: {
    title: 'Text Boundary Adjustment',
    body: {
      title: 'Body Boundary',
      top: 'Top Boundary',
      bottom: 'Bottom Boundary',
      left: 'Left Boundary',
      right: 'Right Boundary'
    },
    flavor: {
      title: 'Flavor Text Padding',
      padding: 'Padding'
    },
    helpTitle: 'Usage Tips',
    helpText: 'Body boundary: Positive values expand outward, negative values shrink inward (Range: -50px ~ +50px). Flavor padding: Controls the padding value for flavor text (Range: 0px ~ 100px)'
  },
  locationActions: {
    applyToOtherSide: 'Apply location icons to the other side',
    applySuccess: 'Applied to the other side',
  },

  // Class Selector
  scenarioGroups: {
    title: 'Combined token effects',
    tokensLabel: 'Tokens',
    tokensPlaceholder: 'Select tokens for this group',
    tokensHint: 'Each token can only be used once',
    textLabel: 'Effect text',
    textPlaceholder: 'Enter the effect for this group',
    add: 'Add group',
    remove: 'Remove group',
    groupLabel: 'Group {index}',
    allUsedHint: 'All available tokens are in use',
    tokenSkull: 'Skull',
    tokenCultist: 'Cultist',
    tokenTablet: 'Tablet',
    tokenElderThing: 'Elder Thing',
  },
  classSelector: {
    selectedSubclasses: 'Selected classes (click to remove)',
    guardian: 'Guardian',
    seeker: 'Seeker',
    rogue: 'Rogue',
    mystic: 'Mystic',
    survivor: 'Survivor',
    neutral: 'Neutral',
    weakness: 'Weakness',
    multiclass: 'Multiclass',
    selectSubclasses: 'Select subclasses (max 3)'
  },

  // Slot Selector
  slotSelector: {
    none: 'None',
    ally: 'Ally',
    body: 'Body',
    accessory: 'Accessory',
    hand: 'Hand',
    twoHands: 'Two-Handed',
    arcane: 'Arcane',
    twoArcane: 'Two Arcane',
    head: 'Head',
    tarot: 'Tarot'
  },

  // Stat Badge
  statBadge: {
    none: 'None',
    infinite: 'Infinite',
    custom: 'Custom',
    enterValue: 'Enter Value',
    valuePlaceholder: 'Enter a value from 0-99'
  },

  // Cost Coin
  costCoin: {
    noCost: 'No Cost',
    xCost: 'X Cost',
    none: 'No Cost',
    variable: 'Variable Cost',
    custom: 'Custom',
    enterValue: 'Enter Cost',
    valuePlaceholder: 'Enter a value from 0-99'
  },

  // Level Ring
  levelRing: {
    customize: 'Customize',
    customizable: 'Customizable',
    none: 'No Level'
  },

  // Tags Editor
  tags: {
    title: 'Card Tags',
    description: 'Included in exports',
    permanent: {
      label: 'Permanent Card',
      name: 'Permanent',
      description: 'Permanent cards do not count towards deck size, are not removed from the game, and are set up on the field at the start of the game'
    },
    exceptional: {
      label: 'Exceptional Card',
      name: 'Exceptional',
      description: 'Exceptional cards cost double the experience points, and only one copy can be purchased'
    },
    myriad: {
      label: 'Myriad Card',
      name: 'Myriad',
      description: 'Myriad cards can have 3 copies in a deck, and purchasing multiple copies only costs experience once'
    },
    limit_one_per_deck: {
      label: 'Limit 1 per deck',
      description: 'Set the exported deck limit to 1 without changing the number of copies in the pack.'
    },
    exile: {
      label: 'Exile',
      name: 'Exile',
      description: 'Exile cards can be removed from the game under specific conditions'
    },
    preview: 'Tags Preview'
  },
}
