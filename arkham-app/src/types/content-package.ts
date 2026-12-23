import { version } from '../../package.json'
// 内容包类型定义文件

/**
 * 内容包元数据
 */
export type SortKey = 'class' | 'type' | 'created' | 'level' | 'name'
export interface PackageSort {
  investigators_first?: boolean
  keys: SortKey[]
  newest_first: boolean
  keep_related: boolean
  position: 'before' | 'after'
}

export interface PackageDefaults {
  sort?: PackageSort;
  start_number?: number;
  footer_copyright?: string;
  footer_icon_path?: string;
}

export interface CardLayout {
  range_override?: string;
  card_number?: string;
  quantity?: number;
  encounter_group?: string;
  encounter_group_number?: string;
  footer_copyright?: string;
  footer_icon_path?: string;
  build_code?: string;
}

export interface ContentPackageMeta {
  layout?: PackageDefaults;
  code: string;           // UUID生成的唯一标识ID
  slug?: string;          // 稳定人类可读内容包标识（如 local-dev / TKXXX），用于卡牌 build_code 前缀
  arkhambuild_image_base?: string; // 本地卡图 base URL（如 http://localhost:8080/img/arkham），导出时自动生成 image_url
  arkhamhorror_homebrew_root?: string; // ArkhamHorror 本地图源根目录（如 .../ArkhamHorror/frontend/homebrew），AVIF 直出到此
  mod_pack_kind?: 'auto' | 'story' | 'investigator'; // ARKPACK1 导出分型
  mod_story_kind?: 'campaign' | 'standalone' | 'challenge' | 'variant'; // 故事包子类型
  mod_version?: string; // MOD 包版本号
  arkhamdesktop_mod_assets_dir?: string; // 可选本机 ArkhamDesktop/mod-assets 直装目录
  arkhamdesktop_mod_group?: string; // 可选分组子目录（最多3层，如 official-content 或 homebrew）
  name: string;           // 名称
  description: string;    // 描述内容
  author: string;         // 作者
  language: string;  // 语言
  banner_url: string;     // 封面URL
  types: PackageType[];   // 内容包类型
  status: 'draft' | 'alpha' | 'beta' | 'complete' | 'final'; // 状态，默认为final
  date_updated: string;   // 标准时间字符串
  generator: string;      // 导出备注信息，默认为"Arkham Card Maker 3.9"
  external_link?: string; // 外部地址（可选）
}

/**
 * 内容包卡牌信息
 */
export interface ContentPackageCard {
  layout?: CardLayout;
  layout_image_dirty?: boolean;
  filename: string;    // 相对于工作目录的文件名
  build_code?: string; // arkham.build / ArkhamHorror 链路使用的卡牌 code（:slug:NNN）
  version?: string;    // 卡牌版本号（读取自卡牌文件）
  front_url?: string;  // 卡牌正面图片URL（本地file://或远程http://）
  back_url?: string;   // 卡牌背面图片URL（本地file://或远程http://）
  original_front_url?: string;
  original_back_url?: string;
  front_thumbnail_url?: string;
  back_thumbnail_url?: string;
  permanent?: boolean; // 永久卡牌
  exceptional?: boolean; // 卓越卡牌
  myriad?: boolean;    // 无数卡牌
  exile?: boolean;     // 可放逐
  /**
   * 最近一次成功上传（非本地模式）时记录的卡牌内容哈希
   * 用于与卡牌文件中的 content_hash 进行对比，判断是否发生修改
   */
  uploaded_hash?: string;
}

/**
 * 遭遇组信息
 */
export interface EncounterSet {
  code: string;        // UUID生成的唯一标识ID
  name: string;        // 遭遇组名称（唯一）
  icon_url?: string;   // 遭遇组图标URL（本地file://或远程http://）
  base64?: string;     // 遭遇组图标base64数据
  relative_path?: string; // 图标相对路径
  order?: number;      // 排序顺序，数字越小越靠前
}

/**
 * 内容包数据结构
 */
export interface ContentPackage {
  meta: ContentPackageMeta;
  banner_base64: string;  // 封面base64数据
  cards?: ContentPackageCard[]; // 卡牌列表
  encounter_sets?: EncounterSet[]; // 遭遇组列表
}

/**
 * 内容包类型枚举
 */
export type PackageType = 'investigators' | 'player_cards' | 'campaign';

/**
 * 内容包文件信息
 */
export interface ContentPackageFile {
  name: string;
  path: string;
  meta: ContentPackageMeta;
  banner_base64: string;
  cards?: ContentPackageCard[]; // 卡牌列表
  encounter_sets?: EncounterSet[]; // 遭遇组列表
}

/**
 * 新建内容包表单数据
 */
export interface CreatePackageForm {
  slug: string;
  name: string;
  description: string;
  author: string;
  language: string;
  types: PackageType[];
  external_link: string;
  banner_url: string;
  banner_base64: string;
}

/**
 * 内容包表单验证规则
 */
export interface PackageFormRules {
  name: string;
  description: string;
  author: string;
  language: string;
  types: string;
}

/**
 * 默认内容包元数据
 */
export const createDefaultMeta = (): ContentPackageMeta => ({
  code: '',
  name: '',
  description: '',
  author: '',
  language: 'zh',
  banner_url: '',
  types: [],
  status: 'final',
  date_updated: new Date().toISOString(),
  generator: `Arkham Card Maker v${version}`
});

/**
 * 默认内容包数据
 */
export const createDefaultPackage = (): ContentPackage => ({
  meta: createDefaultMeta(),
  banner_base64: '',
  cards: [],
  encounter_sets: []
});

/**
 * 生成内容包类型选项（支持本地化）
 */
export const getPackageTypeOptions = (t: (key: string) => string) => [
  { label: t('contentPackage.packageTypes.investigators'), value: 'investigators' as PackageType },
  { label: t('contentPackage.packageTypes.player_cards'), value: 'player_cards' as PackageType },
  { label: t('contentPackage.packageTypes.campaign'), value: 'campaign' as PackageType }
];

/**
 * 生成语言选项（支持本地化）
 */
export const getLanguageOptions = (t: (key: string) => string) => [
  { label: t('contentPackage.languages.zh'), value: 'zh' as const },
  { label: t('contentPackage.languages.en'), value: 'en' as const }
];

/**
 * 生成状态选项（支持本地化）
 */
export const getStatusOptions = (t: (key: string) => string) => [
  { label: t('contentPackage.statusOptions.draft'), value: 'draft' as const },
  { label: t('contentPackage.statusOptions.alpha'), value: 'alpha' as const },
  { label: t('contentPackage.statusOptions.beta'), value: 'beta' as const },
  { label: t('contentPackage.statusOptions.complete'), value: 'complete' as const },
  { label: t('contentPackage.statusOptions.final'), value: 'final' as const }
];

/**
 * 内容包类型选项（向后兼容的静态版本）
 */
export const PACKAGE_TYPE_OPTIONS = [
  { label: '调查员卡', value: 'investigators' as PackageType },
  { label: '玩家卡', value: 'player_cards' as PackageType },
  { label: '剧本卡', value: 'campaign' as PackageType }
];

/**
 * 语言选项（向后兼容的静态版本）
 */
export const LANGUAGE_OPTIONS = [
  { label: '中文', value: 'zh' as const },
  { label: '英文', value: 'en' as const }
];

/**
 * 状态选项（向后兼容的静态版本）
 */
export const STATUS_OPTIONS = [
  { label: '草稿', value: 'draft' as const },
  { label: 'Alpha版', value: 'alpha' as const },
  { label: 'Beta版', value: 'beta' as const },
  { label: '完成版', value: 'complete' as const },
  { label: '最终版', value: 'final' as const }
];

// 本地文件和图床对象按包隔离，避免同名卡复用另一套页脚。
export function packageImageId(pack: ContentPackageFile) {
  return String(pack.meta.code || pack.meta.slug || pack.path).replace(/[^a-zA-Z0-9_-]/g, '_')
}
