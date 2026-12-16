export default {
  advancedFields: 'Remaining build fields',
  textExactPlaceholder: 'Whole-string match, press Enter',
  tagField: 'Tag',
  tagPlaceholder: 'hh / hd / pa / se / fa',
  deckSizeSelectPlaceholder: 'Offered values, press Enter',
  baseLevel: 'Base level',
  exclusiveGroup: 'Exclusive group',
  exclusiveGroupPlaceholder: 'Only one option of the group may be used',
  virtualField: 'Virtual row',
  buildqlCheatsheet: 'Fields: text / trait / type / faction / level / permanent / myriad / slot; operators: = != ? !? == !== & | (); regex as /…/.',
  pool: {
    title: 'Eligible cards', load: 'Import cards.json', reset: 'Reload', workspace: 'Workspace', local: 'Local',
    missing: 'Import cards.json or place it at the workspace root and reload.',
    invalid: 'Check the JSON file and the codes, names, types and levels of player cards.',
    blocked: 'These cards are excluded by this rule and do not count toward eligible cards.',
    summary: '{n} / {total} player cards match', excluded: '{n} excluded', all: 'All rules',
    hint: 'First matching rule wins. Limits apply to decks and do not truncate this list.',
    choice: 'All branches', limit: 'Limit {n}', review: 'Check traits', noRules: 'Add a deck option first.',
    query: 'Name, code, trait or text', type: 'Type', level: 'Level', faction: 'Faction',
    empty: 'No matches', error: 'Check the rule or verify it in arkham.build.',
    results: '{n} cards shown', open: 'Open in arkham.build'
  },
  buildqlNotVerified: 'not verified',
  buildqlNotHint: 'This is an exclusion (not): write a positive match — matching cards are forbidden, e.g. trait = /courage/. Using != turns it into a grant.',
  buildqlAdd: 'Add',
  buildqlRegex: 'Regex',
  buildqlValuePlaceholder: 'Value, e.g. Look|Search or 3',
  buildqlQuery: 'BuildQL query',
  buildqlQueryPlaceholder: 'Advanced query, leave empty normally',
  permanentPredicate: 'Permanent',
  permanentAny: 'Any (permanent or not)',
  errorMessage: 'Error message',
  errorMessagePlaceholder: 'e.g. No permanent cards allowed.',
  moveUp: 'Move up (exclusions must precede grants)',
  moveDown: 'Move down',
  // Component title
  title: 'Deck options',
  currentOptions: 'Current Deck Options',
  addOption: 'Add Option',
  noOptions: 'No deck options available',
  option: 'Option',
  editing: 'Editing',
  edit: 'Edit',
  save: 'Save',
  cancel: 'Cancel',
  delete: 'Delete',

  // Option configuration
  optionId: 'Option ID',
  optionIdPlaceholder: 'Enter option ID (optional)',
  optionName: 'Option Name',
  optionNamePlaceholder: 'Name usually matches ID, can be modified manually',

  // Basic filters
  basicFilters: '📊 Basic Filters',
  cardType: 'Card Type',
  selectCardTypes: 'Select card types',
  faction: 'Faction',
  selectFactions: 'Select factions',
  traits: 'Traits',
  addTrait: 'Add trait',
  slots: 'Slots',
  selectSlots: 'Select slots',
  uses: 'Uses',
  selectUses: 'Select uses',

  // Text match
  textMatch: '📝 Text Match',
  textContains: 'Text contains',
  regexHint: 'Matches card text by regex (both zh and en). … or ... acts as a wildcard.',
  invalidRegex: 'Invalid regex — this condition will be ignored after export',
  matchInclude: 'Include matches',
  matchExclude: 'Exclude matches',
  addText: 'Enter regex, e.g. Look|Search',
  textExact: 'Exact match',
  addExactText: 'Add exact text',

  // Level system
  levelSystem: '🎚️ Level System',
  levelRange: 'Level range',
  level: 'Level',
  minLevel: 'Min level',
  maxLevel: 'Max level',

  // Quantity limit
  quantityLimit: '🔢 Quantity Limit',
  limit: 'Limit',
  limitPlaceholder: 'Maximum selection count',

  // Selection mechanism
  selectionMechanism: '🎲 Selection Mechanism',
  selectSelectionType: 'Please select selection mechanism (only one type allowed)',
  noneSelection: 'No Selection Mechanism',
  factionSelect: 'Faction Select',
  selectFactionForSelection: 'Select selectable factions',
  deckSizeSelect: 'Deck Size Select',
  selectDeckSizes: 'Select selectable deck sizes',
  advancedSelect: 'Advanced Attribute Select',
  selectionMechanismLabel: 'Selection Mechanism',
  selectionTypeNames: {
    faction: 'Class Choice',
    deckSize: 'Deck Size',
    advanced: 'Advanced Attributes'
  },
  defaultAdvancedName: 'Advanced Attributes',
  newOptionItem: 'Option {index}',

  // Advanced rules
  advancedRules: '⚙️ Advanced Rules',
  not: 'Negative condition',
  notEnabled: 'Enable negative condition',
  notDisabled: 'Disable negative condition',
  atLeast: 'At Least',
  atLeastEnabled: 'Enable at least condition',
  atLeastDisabled: 'Disable at least condition',
  minCount: 'Min count',
  selectAtLeastTypes: 'Select at least card types',

  // Other conditions
  otherConditions: 'Other Conditions',
  negativeCondition: 'Negative Condition',
  atLeastCondition: 'At Least Condition',
  minimumCount: 'Minimum Count',
  conditionType: 'Condition Type',
  factionCount: 'Faction',
  typeCount: 'Type',
  satisfiedCount: 'Satisfied Count',

  // Optional attributes list
  optionalAttributes: 'Optional Attributes List',
  addItemOption: 'Add Option',
  noOptionalAttributes: 'No optional attributes available',

  // Deck building order instructions
  deckBuildingOrder: {
    title: 'How to order deckbuilding rules',
    description: 'In investigator deck building options, the order affects the card pool. Please set options in the correct order to ensure accurate card pool calculation.',
    exampleTitle: 'Example: Parallel Seeker',
    exampleDescription: 'The correct building order should be:',
    order1: '1. Haunted Neutral cards level 0-5',
    order2: '2. Haunted cards level 0-4',
    order3: '3. Negative conditions, Blessed, Lucky cards level 0-5',
    order4: '4. Seeker(🌐) level 0-3',
    order5: '5. Neutral cards level 0-5',
    order6: '6. Paradigm cards level 0-4',
    order7: '7. Rogue(💵) level 0, limit 5 cards',
    note: 'Note: Incorrect order may cause some cards to not be properly added to the card pool.'
  },
  removeItem: 'Delete',
  itemId: 'ID',
  itemName: 'Name',
  itemNameRequired: 'Name (required)',
  items: ' items',

  // Card type options
  cardTypes: {
    asset: 'Asset',
    event: 'Event',
    skill: 'Skill'
  },

  // Faction options
  factions: {
    guardian: 'Guardian',
    seeker: 'Seeker',
    rogue: 'Rogue',
    mystic: 'Mystic',
    survivor: 'Survivor',
    neutral: 'Neutral'
  },

  // Slot options
  slotOptions: {
    hand: 'Hand',
    arcane: 'Arcane',
    accessory: 'Accessory',
    body: 'Body',
    ally: 'Ally',
    head: 'Head',
    tarot: 'Tarot',
    sanity: 'Sanity',
    health: 'Health'
  },

  // Uses options
  usesOptions: {
    charge: 'Charge',
    ammo: 'Ammo',
    supply: 'Supply',
    secret: 'Secret',
    resource: 'Resource',
    evidence: 'Evidence',
    offering: 'Offering'
  },

  // Deck size options
  deckSizes: {
    20: '20 cards',
    25: '25 cards',
    30: '30 cards',
    35: '35 cards',
    40: '40 cards',
    50: '50 cards',
    unit: ' cards'
  },

  // JSON preview
  finalPreview: 'Preview JSON',
  copyJson: 'Copy JSON',
  refresh: 'Refresh',

  // Validation messages
  validation: {
    nameRequired: 'Option name cannot be empty',
    itemNameRequired: 'Item "{itemId}" name cannot be empty'
  },

  // Messages
  messages: {
    optionAdded: 'Deck option added',
    optionSaved: 'Deck option saved',
    optionDeleted: 'Deck option deleted',
    editCancelled: 'Edit cancelled',
    copySuccess: 'JSON copied to clipboard',
    copyError: 'Copy failed, please copy manually',
    refreshSuccess: 'Preview refreshed'
  }
}