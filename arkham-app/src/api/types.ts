// src/api/types.ts
// API响应基础类型
export interface BaseResponse<T = any> {
  code: number;
  msg: string;
  data: T | null;
}

// 错误码枚举
export enum ErrorCode {
  SUCCESS = 0,
  // 目录选择相关错误
  SELECTING_IN_PROGRESS = 1001,
  TIMEOUT = 1002,
  USER_CANCELLED = 1003,
  SELECT_ERROR = 1004,
  NO_RESULT = 1005,
  SERVER_ERROR = 1006,
  WORKSPACE_CREATE_FAILED = 1007,
  // 最近目录管理相关错误 (2001-2008)
  RECENT_DIRECTORY_ERROR = 2001,
  // 工作空间相关错误
  NO_WORKSPACE = 3001,
  WORKSPACE_ERROR_START = 3002,
  WORKSPACE_ERROR_END = 3020,
  // 卡牌生成相关错误 (4001-4006)
  CARD_MISSING_DATA = 4001,
  CARD_GENERATE_ERROR = 4002,
  CARD_GENERATE_DETAILED_ERROR = 4003,
  CARD_MISSING_DATA_AND_FILENAME = 4004,
  CARD_SAVE_ERROR = 4005,
  CARD_SAVE_DETAILED_ERROR = 4006,
  // 图片和文件信息相关错误 (5001-5006)
  IMAGE_MISSING_PATH = 5001,
  IMAGE_NOT_FOUND = 5002,
  IMAGE_READ_ERROR = 5003,
  FILE_INFO_MISSING_PATH = 5004,
  FILE_INFO_NOT_FOUND = 5005,
  FILE_INFO_READ_ERROR = 5006,
  // 系统错误
  NOT_FOUND = 9001,
  METHOD_NOT_ALLOWED = 9002,
  INTERNAL_ERROR = 9003,
  // 配置管理相关错误 (6001-6999)
  CONFIG_GET_ERROR = 6001,
  CONFIG_MISSING_DATA = 6002,
  CONFIG_SAVE_ERROR = 6003,
  CONFIG_SAVE_DETAILED_ERROR = 6004,
  ENCOUNTER_GROUPS_ERROR = 6005,
}

// 目录选择响应数据类型
export interface DirectorySelectData {
  directory: string;
}

// 最近目录项类型
export interface RecentDirectoryItem {
  path: string;
  name: string;
  timestamp: number;
  formatted_time: string;
}

// 最近目录列表响应数据类型
export interface RecentDirectoriesData {
  directories: RecentDirectoryItem[];
}

// 文件树节点类型
export interface TreeOption {
  label: string;
  key: string;
  type: 'directory' | 'folder' | 'card-category' | 'image-category' | 'other-category' | 'card' | 'image' | 'config' | 'text' | 'style' | 'data' | 'workspace' | 'error';
  path?: string;
  children?: TreeOption[];
  // 强制元数据字段 (CON-002: mtime/size/level 必填)
  level: number;        // 目录层级 (1-5)
  mtime: number;        // 文件修改时间戳 (Unix timestamp)
  size: number;         // 文件大小 (字节数)
  // 可选字段
  card_type?: string | null;  // 卡牌类型 (初始为null, 异步加载后更新)
  error?: ErrorInfo;          // 错误信息 (仅失败节点)
}

// 文件树响应数据类型
export interface FileTreeData {
  fileTree: TreeOption;
  scanId?: string; // 扫描ID，用于渐进式加载
}

// 渐进式文件树更新响应数据类型
/**
 * @deprecated 请使用 FileScanResponse 作为统一的轮询返回结构。
 * 前端应读取 `data: FileNodeData[]` 和 `status: 'scanning' | 'completed'`。
 */
export interface FileTreeIncrementalData {
  updates: TreeOption[]; // 增量更新的节点列表（已废弃）
  completed: boolean;    // 扫描是否完成（已废弃）
  scanId: string;        // 当前扫描ID（已废弃）
}

// 文件扫描进度响应数据类型 (EP-001 完整Schema)
export interface FileScanResponse {
  status: 'scanning' | 'completed';  // 扫描状态
  progress: {
    total: number;        // 总文件数
    scanned: number;      // 已扫描数
    percentage: number;   // 完成百分比
  };
  data: FileNodeData[];   // 扫描结果数据
  timestamp: number;      // 响应时间戳
}

// 文件节点数据类型 (EP-001)
export interface FileNodeData {
  path: string;                // 文件路径
  card_type: string | null;    // 卡牌类型 (失败时为null)
  level: number;               // 目录层级 (1-5)
  mtime: number;               // 文件修改时间戳 (Unix timestamp)
  size: number;                // 文件大小 (字节)
  error?: ErrorInfo;           // 错误信息 (仅失败节点)
}

// 文件扫描错误码枚举 (EP-003)
export type FileScanErrorCode =
  | 'PERMISSION_DENIED'   // 权限拒绝
  | 'JSON_PARSE_ERROR'    // JSON格式错误
  | 'FILE_NOT_FOUND'      // 文件不存在
  | 'FILE_TOO_LARGE'      // 文件过大
  | 'UNKNOWN_ERROR';      // 未知错误

// 错误信息接口 (EP-003)
export interface ErrorInfo {
  code: FileScanErrorCode;  // 错误码
  message: string;          // 用户友好的错误描述
}

// 文件内容响应数据类型
export interface FileContentData {
  content: string;
}

// 图片内容响应数据类型
export interface ImageContentData {
  content: string; // base64编码的图片数据，包含data URL前缀
}

// 文件信息类型
export interface FileInfo {
  path: string;
  type: string;
  is_file: boolean;
  is_directory: boolean;
  is_image: boolean;
  size: number;
  modified: number;
  modified_formatted: string;
}

// 文件信息响应数据类型
export interface FileInfoData {
  fileInfo: FileInfo;
}

// 服务状态响应数据类型
export interface ServiceStatusData {
  service: string;
  version: string;
  is_selecting: boolean;
  has_workspace: boolean;
  workspace_path: string | null;
}

// 卡牌数据类型
export type CardTranslations = Record<string, Partial<Record<'front' | 'back', Record<string, string>>>>;
export type CardTitleFonts = Partial<Record<'zh' | 'latin' | 'digit', string>>;

export interface CardData {
  language?: string;
  translations?: CardTranslations;
  type?: string;
  name?: string;
  title_fonts?: CardTitleFonts;
  id?: string;
  build_code?: string;      // arkham.build / ArkhamHorror 链路使用的卡牌 code（:slug:NNN）
  signature_base?: string;
  signature_variant?: string; // 签名卡变体：'' | '进阶' | '替换'（导出时写入 Advanced./Replacement. 标记）
  created_at?: string;
  version?: string;
  subtitle?: string;
  class?: string;
  subclass?: string[];
  health?: number;
  horror?: number;
  slots?: string;
  slots2?: string;
  level?: number;
  cost?: number;
  submit_icon?: string[];
  traits?: string[];
  body?: string;
  flavor?: string;
  picture_path?: string;

  // 新增字段 - 卡片基本信息
  illustrator?: string;        // 插画作者
  encounter_group?: string;    // 遭遇组
  encounter_sequence?: string; // 遭遇组序号
  card_sequence?: string;      // 卡牌序号

  /**
   * 文本边界偏移配置（可选）
   * 用于精确控制正文和风味文本的渲染边界
   * 数值单位：像素，正数表示扩展边界，负数表示收缩边界
   */
  text_boundary?: {
    /**
     * 正文文本边界偏移
     */
    body?: {
      top: number;    // 上边界偏移（正数向上扩展，负数向下收缩）
      bottom: number; // 下边界偏移（正数向下扩展，负数向上收缩）
      left: number;   // 左边界偏移（正数向左扩展，负数向右收缩）
      right: number;  // 右边界偏移（正数向右扩展，负数向左收缩）
    };
    /**
     * 风味文本边界偏移
     */
    flavor?: {
      top: number;    // 上边界偏移（正数向上扩展，负数向下收缩）
      bottom: number; // 下边界偏移（正数向下扩展，负数向上收缩）
      left: number;   // 左边界偏移（正数向左扩展，负数向右收缩）
      right: number;  // 右边界偏移（正数向右扩展，负数向左收缩）
    };
  };

  /**
   * 风味文本内边距配置（可选）
   * 用于控制风味文本与其边界框之间的间距
   * 数值单位：像素
   */
  flavor_padding?: {
    horizontal: number; // 水平内边距（左右）
    vertical: number;   // 垂直内边距（上下）
  };
}

// 生成卡图请求数据类型
export interface GenerateCardRequest {
  card_language?: string;
  json_data: CardData;
}

// 保存卡图请求数据类型
export interface SaveCardRequest {
  json_data: CardData;
  filename: string;
  parent_path?: string;
}

// 增强版保存卡图请求数据类型（支持格式和质量设置）
export type WatermarkOptions = {
  kind: 'ffg' | 'svg';
  svg?: string;
  opacity: number;
  scale?: number;
};

export interface SaveCardEnhancedRequest {
  watermark?: WatermarkOptions;
  card_language?: string;
  json_data: CardData;
  filename: string; // 不包含扩展名
  parent_path?: string;
  format?: 'PNG' | 'JPG'; // 导出格式，默认JPG
  quality?: number; // 图片质量1-100，仅对JPG有效，默认95
  rotate_landscape?: boolean; // 是否旋转横向图片（宽大于高），默认false
}

// 语言配置相关类型
export interface LanguageFontConfig {
  name: string;
  size_percent: number;
  vertical_offset: number;
}

export interface LanguageFontsConfig {
  title: LanguageFontConfig;
  subtitle: LanguageFontConfig;
  card_type: LanguageFontConfig;
  trait: LanguageFontConfig;
  bold: LanguageFontConfig;
  body: LanguageFontConfig;
  flavor: LanguageFontConfig;
  collection_info: LanguageFontConfig;
}

export interface LanguageConfigItem {
  name: string;
  code: string;
  fonts: LanguageFontsConfig;
  texts?: Record<string, string>;
}

export interface LanguageConfigData {
  config: LanguageConfigItem[];
  fonts: string[];
  fontsDir: string;
  fontsDirIsWorkspace: boolean;
}

// 保存卡图响应数据类型
export interface SaveCardData {
  saved_files: {
    saved_files: string[];
    front_url?: string;
    back_url?: string;
    original_front_url?: string;
    original_back_url?: string;
    front_thumbnail_url?: string;
    back_thumbnail_url?: string;
  };
}

// 生成卡图响应数据类型
export interface GenerateCardData {
  image: string; // base64编码的图片数据，包含data URL前缀
}

// 请求参数类型
export interface OpenWorkspaceRequest {
  directory: string;
}

export interface CreateDirectoryRequest {
  name: string;
  parent_path?: string;
}

export interface CreateFileRequest {
  name: string;
  content?: string;
  parent_path?: string;
}

export interface RenameItemRequest {
  old_path: string;
  new_name: string;
}

export interface DeleteItemRequest {
  path: string;
}

export interface ReportVisibleNodesRequest {
  scan_id?: string;
  visible_paths: string[];
}

export interface FileContentRequest {
  path: string;
  content?: string; // 用于保存文件时
}

// API响应类型
export type DirectorySelectResponse = BaseResponse<DirectorySelectData>;
export type RecentDirectoriesResponse = BaseResponse<RecentDirectoriesData>;
export type FileTreeResponse = BaseResponse<FileTreeData>;
/**
 * @deprecated 请改用 FileScanProgressResponse。
 */
export type FileTreeIncrementalResponse = BaseResponse<FileTreeIncrementalData>;
export type FileScanProgressResponse = BaseResponse<FileScanResponse>; // 新增扫描进度响应类型
export type FileContentResponse = BaseResponse<FileContentData>;
export type ImageContentResponse = BaseResponse<ImageContentData>;
export type FileInfoResponse = BaseResponse<FileInfoData>;
export type ServiceStatusResponse = BaseResponse<ServiceStatusData>;
export type GenerateCardResponse = BaseResponse<GenerateCardData>;
export type SaveCardResponse = BaseResponse<null>;
export type SaveCardEnhancedResponse = BaseResponse<SaveCardData>;
export type BasicResponse = BaseResponse<null>;

// HTTP方法枚举
export enum HttpMethod {
  GET = 'GET',
  POST = 'POST',
  PUT = 'PUT',
  DELETE = 'DELETE'
}

// API接口配置类型
export interface ApiConfig {
  url: string;
  method: HttpMethod;
  timeout?: number;
}

// 在 types.ts 文件末尾添加以下类型定义

// 配置项对象类型
export interface ConfigData {
  encounter_groups_dir?: string;
  other_setting?: string;
  advanced_export_params?: ExportCardParams;
  pnp_export_params?: {
    format?: string;
    dpi?: number;
    size?: string;
    bleed?: number;
    bleed_mode?: string;
    bleed_model?: string;
    quality?: number;
    saturation?: number;
    brightness?: number;
    gamma?: number;
    encounter_group_mode?: string;
    prefix?: string;
  };
  [key: string]: any; // 允许其他配置项
}

// 获取配置响应数据类型
export interface GetConfigData {
  config: ConfigData;
}

// 保存配置请求数据类型
export interface SaveConfigRequest {
  config: ConfigData;
}

// 遭遇组列表响应数据类型
export interface EncounterGroupsData {
  encounter_groups: string[];
}

// API响应类型
export type GetConfigResponse = BaseResponse<GetConfigData>;
export type SaveConfigResponse = BaseResponse<null>;
export type EncounterGroupsResponse = BaseResponse<EncounterGroupsData>;


// OpenAI卡牌生成相关类型定义已移除


// TTS导出相关类型定义

// 在资源管理器中打开目录请求类型
export interface OpenDirectoryRequest {
  directory_path: string;
}

// 导出牌库图片请求类型
export interface ExportDeckImageRequest {
  deck_name: string;
  format?: 'JPG' | 'PNG';
  quality?: number;
}

// 牌库卡片项类型
export interface DeckCardItem {
  index: number;
  type: 'image' | 'card' | 'cardback';
  path: string;
}

// 牌库JSON数据类型
export interface DeckData {
  name: string;
  width: number;
  height: number;
  frontCards: DeckCardItem[];
  backCards: DeckCardItem[];
}

// TTS导出物品请求类型
export interface ExportTtsItemRequest {
  deck_name: string;
  face_url: string;
  back_url: string;
}

// 导出牌库PDF请求类型
export interface ExportDeckPdfRequest {
  deck_name: string;
  pdf_filename?: string; // 可选的自定义PDF文件名
}

// 导出牌库PDF响应数据类型
export interface ExportDeckPdfData {
  pdf_filename: string;
  deck_name: string;
}

// TTS导出相关错误码扩展
export enum TtsExportErrorCode {
  // 目录操作相关错误码 (9001-9099)
  DIRECTORY_PATH_MISSING = 9001,
  DIRECTORY_OPEN_FAILED = 9002,
  DIRECTORY_SYSTEM_ERROR = 9003,
  WORKSPACE_OPEN_FAILED = 9004,
  WORKSPACE_SYSTEM_ERROR = 9005,
  FILE_PATH_MISSING = 9006,
  FILE_LOCATION_OPEN_FAILED = 9007,
  FILE_LOCATION_SYSTEM_ERROR = 9008,
  // 牌库导出相关错误码 (8001-8099)
  DECK_NAME_MISSING = 8001,
  EXPORT_FORMAT_INVALID = 8002,
  QUALITY_INVALID = 8003,
  DECK_EXPORT_FAILED = 8004,
  DECK_EXPORT_SYSTEM_ERROR = 8005,
  PDF_DECK_NAME_MISSING = 8006,
  PDF_EXPORT_FAILED = 8007,
  PDF_EXPORT_SYSTEM_ERROR = 8008,
  // TTS物品导出相关错误码 (11001-11099)
  TTS_MISSING_PARAMS = 11001,
  TTS_FACE_URL_INVALID = 11002,
  TTS_BACK_URL_INVALID = 11003,
  TTS_EXPORT_FAILED = 11004,
  TTS_EXPORT_SYSTEM_ERROR = 11005,
  // 卡牌导出相关错误码 (12001-12099)
  CARD_EXPORT_MISSING_PARAMS = 12001,
  CARD_EXPORT_FAILED = 12002,
  CARD_EXPORT_SYSTEM_ERROR = 12003,
  CARD_EXPORT_UNSUPPORTED_FORMAT = 12004,
  CARD_EXPORT_PATH_OUTSIDE_WORKSPACE = 12005,
  CARD_EXPORT_QUALITY_INVALID = 12006,
}
// 在文件末尾添加卡牌导出相关类型定义
export interface ExportCardParams {
  format?: 'PNG' | 'JPG';
  quality?: number;
  size?: string;
  dpi?: number;
  bleed?: number;
  bleed_mode?: '裁剪' | '拉伸';
  bleed_model?: '镜像出血' | 'LaMa模型出血';
  saturation?: number;
  brightness?: number;
  gamma?: number;
}
export interface ExportCardRequest {
  card_path: string;
  export_filename: string;
  export_params: ExportCardParams;
}
export type ExportCardResponse = BaseResponse<null>;

// API响应类型
export type ExportDeckPdfResponse = BaseResponse<ExportDeckPdfData>;
export type OpenDirectoryResponse = BaseResponse<null>;
export type ExportDeckImageResponse = BaseResponse<null>;
export type ExportTtsItemResponse = BaseResponse<null>;



// GitHub 相关错误码
export enum GitHubErrorCode {
  // GitHub相关错误码 (10001-10099)
  GITHUB_TOKEN_MISSING = 10001,
  GITHUB_LOGIN_FAILED = 10002,
  GITHUB_LOGIN_SYSTEM_ERROR = 10003,
  GITHUB_TOKEN_NOT_CONFIGURED = 10004,
  GITHUB_REPOSITORIES_FETCH_FAILED = 10005,
  GITHUB_REPOSITORIES_SYSTEM_ERROR = 10006,
  GITHUB_IMAGE_PATH_MISSING = 10007,
  GITHUB_INSTANCE_ERROR = 10008,
  GITHUB_REPO_NOT_CONFIGURED = 10009,
  GITHUB_IMAGE_PATH_INVALID = 10010,
  GITHUB_UPLOAD_FAILED = 10011,
  GITHUB_UPLOAD_SYSTEM_ERROR = 10012,
  GITHUB_STATUS_SYSTEM_ERROR = 10013,
}
// GitHub 登录请求类型
export interface GitHubLoginRequest {
  token: string;
}
// GitHub 登录响应数据类型
export interface GitHubLoginData {
  username: string;
}
// GitHub 仓库信息类型
export interface GitHubRepository {
  name: string;
  full_name: string;
  private: boolean;
  description: string;
  updated_at: string;
}
// GitHub 仓库列表响应数据类型
export interface GitHubRepositoriesData {
  repositories: GitHubRepository[];
}
// GitHub 上传图片请求类型
export interface GitHubUploadRequest {
  image_path: string;
}
// GitHub 上传图片响应数据类型
export interface GitHubUploadData {
  url: string;
  repo: string;
  branch: string;
  folder: string;
}
// GitHub 状态信息类型
export interface GitHubStatus {
  is_logged_in: boolean;
  username: string | null;
  has_config: boolean;
  last_error: string;
}
// GitHub 状态响应数据类型
export interface GitHubStatusData {
  status: GitHubStatus;
}
// GitHub 配置类型
export interface GitHubConfig {
  github_token?: string;
  github_repo?: string;
  github_branch?: string;
  github_folder?: string;
}
// GitHub API响应类型
export type GitHubLoginResponse = BaseResponse<GitHubLoginData>;
export type GitHubRepositoriesResponse = BaseResponse<GitHubRepositoriesData>;
export type GitHubUploadResponse = BaseResponse<GitHubUploadData>;
export type GitHubStatusResponse = BaseResponse<GitHubStatusData>;

// 图床上传相关错误码
export enum ImageHostErrorCode {
  // 图床上传相关错误码 (13001-13099)
  IMAGE_HOST_MISSING_PARAMS = 13001,
  IMAGE_HOST_TYPE_UNSUPPORTED = 13002,
  CLOUDINARY_CONFIG_MISSING = 13003,
  IMGBB_API_KEY_MISSING = 13004,
  IMAGE_PATH_INVALID = 13005,
  IMAGE_FILE_NOT_FOUND = 13006,
  IMAGE_UPLOAD_FAILED = 13007,
  IMAGE_UPLOAD_SYSTEM_ERROR = 13008,
  IMAGE_CHECK_MISSING_PARAMS = 13009,
  IMAGE_CHECK_TYPE_UNSUPPORTED = 13010,
  IMAGE_CHECK_CLOUDINARY_CONFIG_MISSING = 13011,
  IMAGE_CHECK_IMGBB_API_KEY_MISSING = 13012,
  IMAGE_CHECK_SYSTEM_ERROR = 13013,
}

// 图床类型枚举
export enum ImageHostType {
  CLOUDINARY = 'cloudinary',
  IMGBB = 'imgbb',
  STEAM = 'steam',
  LOCAL = 'local',
}

// 图床上传请求类型
export interface ImageHostUploadRequest {
  image_path: string;
  host_type: ImageHostType;
  online_name?: string;
}

// 图床上传响应数据类型
export interface ImageHostUploadData {
  url: string;
  host_type: ImageHostType;
  online_name: string;
}

// 图床检查请求类型
export interface ImageHostCheckRequest {
  online_name: string;
  host_type: ImageHostType;
}

// 图床检查响应数据类型
export interface ImageHostCheckData {
  exists: boolean;
  url: string | null;
  host_type: ImageHostType;
  online_name: string;
}

// 图床配置类型
export interface ImageHostConfig {
  // Cloudinary配置
  cloud_name?: string;
  api_key?: string;
  api_secret?: string;
  folder?: string;
  // ImgBB配置
  imgbb_api_key?: string;
  imgbb_expiration?: number;
}

// 图床API响应类型
export type ImageHostUploadResponse = BaseResponse<ImageHostUploadData>;
export type ImageHostCheckResponse = BaseResponse<ImageHostCheckData>;

// ArkhamDB导入相关类型定义

// ArkhamDB导入错误码
export enum ArkhamDBErrorCode {
  // ArkhamDB导入相关错误码 (15001-15099)
  ARKHAMDB_MISSING_DATA = 15001,
  ARKHAMDB_VALIDATION_FAILED = 15002,
  ARKHAMDB_MODULE_IMPORT_FAILED = 15003,
  ARKHAMDB_IMPORT_FAILED = 15004,
  ARKHAMDB_NO_LOGS = 15005,
  ARKHAMDB_LOGS_FAILED = 15006,
  ARKHAMDB_VALIDATE_MISSING_DATA = 15007,
  ARKHAMDB_VALIDATE_FAILED = 15008,
  ARKHAMDB_VALIDATE_MODULE_FAILED = 15009,
  ARKHAMDB_VALIDATE_ERROR = 15010,
}

// ArkhamDB内容包类型
export interface ArkhamDBContentPack {
  meta: {
    name: string;
    version?: string;
    language?: string;
    [key: string]: any;
  };
  data: {
    cards: any[];
    packs: any[];
    [key: string]: any;
  };
  [key: string]: any;
}

// ArkhamDB导入请求类型
export interface ArkhamDBImportRequest {
  content_pack: ArkhamDBContentPack;
  parent_path?: string; // 可选的父目录路径
}

// ArkhamDB导入响应数据类型
export interface ArkhamDBImportData {
  saved_count: number;
  total_cards: number;
  work_dir_name: string;
  work_dir: string;
  language: string;
  sample_cards: {
    name: string;
    type: string;
    code: string;
    position: number;
  }[];
}

// ArkhamDB日志响应数据类型
export interface ArkhamDBLogsData {
  logs: string;
  log_length: number;
  has_logs: boolean;
}

// ArkhamDB验证请求类型
export interface ArkhamDBValidateRequest {
  content_pack: ArkhamDBContentPack;
}

// ArkhamDB验证响应数据类型
export interface ArkhamDBValidateData {
  is_valid: boolean;
  errors: string[];
  statistics?: {
    cards_count: number;
    packs_count: number;
    language: string;
    name: string;
    version: string;
  };
}

// ArkhamDB API响应类型
export type ArkhamDBImportResponse = BaseResponse<ArkhamDBImportData>;
export type ArkhamDBLogsResponse = BaseResponse<ArkhamDBLogsData>;
export type ArkhamDBValidateResponse = BaseResponse<ArkhamDBValidateData>;
