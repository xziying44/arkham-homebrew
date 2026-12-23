export default {
  artwork: 'Artwork',
  lastCard: 'Last edited · {name}',
  resume: 'Resume {name}',
  brand: 'Card Studio',
  start: 'Projects',
  confirmClear: 'Clear recent projects? Your folders and cards will be kept.',
  remove: 'Remove {name} from recent projects',
  retry: 'Retry',
  collapse: 'Collapse navigation',
  expand: 'Expand navigation',

  title: 'Arkham Card Maker',
  subtitle: 'Professional Card Design Tool',
  
  actions: {
    openProject: 'Open Project Folder',
    openProjectDesc: 'Open an existing project folder or start with an empty one.',
    selecting: 'Selecting folder...'
  },
  
  serviceStatus: {
    connected: 'Backend service connected',
    disconnected: 'Backend service offline',
    workspace: 'Workspace: {name}'
  },
  
  features: {
    lightweight: 'Lightweight JSON card format',
    workspace: 'Quick deck building in same workspace',
    autoTTS: 'Auto-generate TTS items'
  },
  
  recentProjects: {
    title: 'Recent Projects',
    subtitle: 'Select a recently used project to continue editing',
    clearRecords: 'Clear Records',
    emptyState: 'No recent projects yet',
    emptyStateTitle: 'Start Your First Project',
    emptyStateDescription: 'It looks like you haven\'t created any projects yet. Click the button below to select a folder containing card files, or choose an empty folder to start your first Arkham card design project.',
    emptyStateGuide: 'You can choose:',
    emptyStateOption1: 'A folder with existing JSON card files',
    emptyStateOption2: 'An empty folder to start a new project',
    loading: 'Loading recent projects...',
    removeSuccess: 'Removed: {name}',
    clearSuccess: 'Cleared recent project records'
  },
  
  messages: {
    folderOpened: 'Folder "{name}" opened successfully!',
    folderNotSelected: 'No folder selected',
    selectingInProgress: 'Directory selection in progress, please wait...',
    serviceOffline: 'Backend service not connected, please ensure service is running',
    openingFolder: 'Opening directory selection dialog...',
    openingRecent: 'Opening: {name}...',
    opened: 'Opened: {name}'
  },
  
  errors: {
    selectInProgress: 'Directory selection in progress, please try again later',
    timeout: 'Operation timeout, please retry',
    userCancelled: 'User cancelled selection',
    selectError: 'Error selecting directory, please retry',
    serverError: 'Server error, please check backend service',
    unknownError: 'Unknown error occurred while selecting directory',
    workspaceNotExists: 'Workspace directory does not exist, please reselect',
    accessDenied: 'Cannot access directory, please check permissions'
  },

  mobileNav: {
    openProject: 'Open Project',
    recentProjects: 'Recent Projects'
  }
}
