import type { CardLayout, PackageSort } from '@/types/content-package'
// content-package-service.ts
import {httpClient, ApiError} from './http-client';

/**
 * 内容包导出TTS物品的请求数据结构
 */
export interface ExportContentPackageTtsRequest {
    /** 内容包文件的相对路径 */
    package_path: string;
}

/**
 * 内容包导出TTS物品的响应数据结构
 */
export interface ExportContentPackageTtsData {
    copies: number;
    /** 操作日志信息 */
    logs: string[];
    /** TTS保存目录的文件路径（Windows系统） */
    tts_path?: string;
    /** 内容包目录的文件路径 */
    local_path?: string;
}

/**
 * 内容包导出ArkhamDB格式的请求数据结构
 */
export interface ExportContentPackageArkhamdbRequest {
    /** 内容包文件的相对路径 */
    package_path: string;
    /** 可选的输出文件路径 */
    output_path?: string;
}

/**
 * 内容包导出ArkhamDB格式的响应数据结构
 */
export interface ExportContentPackageArkhamdbData {
    /** 操作日志信息 */
    logs: string[];
    /** ArkhamDB格式数据 */
    arkhamdb_data?: any;
    /** 输出文件路径 */
    output_path?: string;
}

/**
 * 内容包导出arkham.build自定义内容JSON的请求数据结构
 */
export interface ExportContentPackageArkhambuildRequest {
    /** 内容包文件的相对路径 */
    package_path: string;
    /** 可选的输出文件路径 */
    output_path?: string;
    /** 是否同时导出 AVIF 卡图（false = 只导出 JSON） */
    export_avif?: boolean;
}

/**
 * 内容包导出arkham.build自定义内容JSON的响应数据结构
 */
export interface ExportContentPackageArkhambuildData {
    /** 操作日志信息 */
    logs: string[];
    /** arkham.build自定义内容数据 */
    arkhamdb_data?: any;
    /** 输出文件路径 */
    output_path?: string;
    json_stats?: { converted: number; reused: number; removed: number; written: boolean };
    image_stats?: { rendered: number; reused: number; output_dir: string } | null;
    avif_files?: string[];
}

/**
 * 一键导出 ARKPACK1 (.pack) MOD 内容包的请求数据结构
 */
export interface ExportContentPackageModPackRequest {
    /** 内容包文件的相对路径 */
    package_path: string;
    /** 资源包分型：auto 自动识别拆分、story 故事包、investigator 调查员包 */
    kind?: 'auto' | 'story' | 'investigator';
    /** 故事包子类型 */
    story_kind?: 'campaign' | 'standalone' | 'challenge' | 'variant';
    /** 包版本号 */
    version?: string;
    /** 可选直装同步目录（如 ArkhamDesktop/mod-assets） */
    sync_mod_assets_dir?: string;
    /** 可选分组子目录（如 official-content 或 homebrew） */
    mod_group?: string;
}

/**
 * 一键导出 ARKPACK1 (.pack) MOD 内容包的响应数据结构
 */
export interface ExportContentPackageModPackData {
    slug: string;
    version: string;
    output_dir: string;
    core_dir: string;
    packs: Array<{
        path: string;
        id: string;
        version: string;
        kind: 'story' | 'investigator';
        storyKind?: 'campaign' | 'standalone' | 'challenge' | 'variant';
        series?: string;
        mount: string;
        digest: string;
        files: number;
        sizeBytes: number;
        format: 'pack';
    }>;
    synced_paths: string[];
    logs: string[];
}

/**
 * 内容包获取遭遇组的请求数据结构
 */
export interface GetContentPackageEncounterGroupsRequest {
    /** 内容包文件的相对路径 */
    package_path: string;
}

/**
 * 遭遇组数据结构
 */
export interface EncounterGroup {
    /** 遭遇组名称 */
    name: string;
    /** 遭遇组图片base64数据 */
    base64: string;
    /** 遭遇组图片相对路径 */
    relative_path: string;
}

/**
 * 内容包获取遭遇组的响应数据结构
 */
export interface GetContentPackageEncounterGroupsData {
    /** 工作空间路径 */
    workspace_path?: string;
    /** 内容包路径 */
    package_path?: string;
    /** 遭遇组总数 */
    encounter_groups_count?: number;
    /** 遭遇组列表 */
    encounter_groups: EncounterGroup[];
    /** 操作日志信息 */
    logs: string[];
}

/**
 * 卡牌编号方案项
 */
export interface CardNumberingPlanItem {
    level?: number | string;
    file_created?: number | null;
    creation_source?: 'file' | 'card' | 'unknown' | null;
    /** 卡牌文件路径 */
    filename: string;
    /** 卡牌名称 */
    name: string;
    /** 卡牌类型 */
    type: string;
    /** 职阶 */
    class: string;
    /** 遭遇组 */
    encounter_group: string;
    /** 遭遇组编号 */
    encounter_group_number: string;
    /** 卡牌序号 */
    card_number: string;
    /** 卡牌数量 */
    quantity: number;
}

/**
 * 生成卡牌编号方案的请求数据结构
 */
export interface GenerateCardNumberingPlanRequest {
    sort_options?: PackageSort;
    draft?: { filename: string; layout: CardLayout }[];
    /** 内容包文件的相对路径 */
    package_path: string;
    /** 无遭遇组卡牌的位置，'before' 或 'after' */
    no_encounter_position?: string;
    /** 起始序号 */
    start_number?: number;
    /** 底部版权信息 */
    footer_copyright?: string;
    /** 底标图标路径 */
    footer_icon_path?: string;
}

/**
 * 生成卡牌编号方案的响应数据结构
 */
export interface GenerateCardNumberingPlanData {
    /** 编号方案列表 */
    numbering_plan: CardNumberingPlanItem[];
    /** 操作日志信息 */
    logs: string[];
}

/**
 * 应用卡牌编号的请求数据结构
 */
export interface ApplyCardNumberingRequest {
    /** 内容包文件的相对路径 */
    package_path: string;
    /** 编号方案列表 */
    numbering_plan: CardNumberingPlanItem[];
}

/**
 * 应用卡牌编号的响应数据结构
 */
export interface ApplyCardNumberingData {
    /** 更新的卡牌数量 */
    updated_count: number;
    /** 操作日志信息 */
    logs: string[];
}

/**
 * 导出PNP PDF的请求数据结构
 */
export interface ExportContentPackagePnpRequest {
    /** 内容包文件的相对路径 */
    package_path: string;
    /** 导出参数(传递给ExportHelper) */
    export_params: {
        format: string;
        dpi: number;
        size: string;
        bleed: number;
        bleed_mode: string;
        bleed_model: string;
        quality?: number;
        saturation?: number;
        brightness?: number;
        gamma?: number;
        prefix?: string;  // 新增：文件名前缀(仅在images模式下使用)
    };
    /** 输出PDF文件名 */
    output_filename?: string;
    /** 导出模式：'single_card'、'print_sheet' 或 'images' */
    mode?: string;
    /** 纸张规格(仅在print_sheet模式下使用)：'A4', 'A3', 'Letter' */
    paper_size?: string;
}

/**
 * 导出PNP PDF的响应数据结构
 */
export interface ExportContentPackagePnpData {
    /** 任务ID，用于跟踪导出进度 */
    task_id?: string;
    /** 输出文件路径 */
    output_path: string;
    /** 导出的卡牌数量 */
    cards_exported: number;
    /** 操作日志信息 */
    logs: string[];
}

/**
 * 内容包相关服务API
 */
export class ContentPackageService {
    /**
     * 导出内容包到TTS物品
     * @param packagePath 内容包文件的相对路径
     * @returns 导出结果，包含日志信息和文件路径
     * @throws {ApiError} 当导出失败时抛出错误
     */
    public static async exportToTts(
        packagePath: string
    ): Promise<ExportContentPackageTtsData> {
        try {
            const requestData: ExportContentPackageTtsRequest = {
                package_path: packagePath
            };

            const response = await httpClient.post<ExportContentPackageTtsData>(
                '/api/content-package/export-tts',
                requestData,
                {
                    timeout: 60000 // TTS导出可能较耗时，设置60秒超时
                }
            );

            const data = response.data.data;
            if (!data) throw new ApiError(14005, '导出接口未返回结果');
            return { ...data, logs: data.logs ?? [] };
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            throw new ApiError(14003, '导出内容包到TTS失败（系统错误）', error);
        }
    }

    /**
     * 导出内容包到ArkhamDB格式
     * @param packagePath 内容包文件的相对路径
     * @param outputPath 可选的输出文件路径
     * @returns 导出结果，包含日志信息、ArkhamDB数据和文件路径
     * @throws {ApiError} 当导出失败时抛出错误
     */
    public static async exportToArkhamdb(
        packagePath: string,
        outputPath?: string
    ): Promise<ExportContentPackageArkhamdbData> {
        try {
            const requestData: ExportContentPackageArkhamdbRequest = {
                package_path: packagePath,
                output_path: outputPath
            };

            const response = await httpClient.post<ExportContentPackageArkhamdbData>(
                '/api/content-package/export-arkhamdb',
                requestData,
                {
                    timeout: 120000 // ArkhamDB导出可能更耗时，设置120秒超时
                }
            );

            const data = response.data.data;
            if (!data) throw new ApiError(14005, '导出接口未返回结果');
            return { ...data, logs: data.logs ?? [] };
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            throw new ApiError(14005, '导出内容包到ArkhamDB失败（系统错误）', error);
        }
    }

    /**
     * 导出内容包到 arkham.build 自定义内容 JSON 格式
     * @param packagePath 内容包文件的相对路径
     * @param outputPath 可选的输出文件路径
     * @returns 导出结果，包含日志信息和文件路径
     * @throws {ApiError} 当导出失败时抛出错误
     */
    public static async exportToArkhambuild(
        packagePath: string,
        outputPath?: string,
        exportAvif: boolean = true
    ): Promise<ExportContentPackageArkhambuildData> {
        try {
            const requestData: ExportContentPackageArkhambuildRequest = {
                package_path: packagePath,
                output_path: outputPath,
                export_avif: exportAvif
            };

            const response = await httpClient.post<ExportContentPackageArkhambuildData>(
                '/api/content-package/export-arkhambuild',
                requestData,
                {
                    timeout: 120000 // 导出可能较耗时，设置120秒超时
                }
            );

            const data = response.data.data;
            if (!data) throw new ApiError(14005, '导出接口未返回结果');
            return { ...data, logs: data.logs ?? [] };
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            throw new ApiError(14005, '导出内容包到arkham.build失败（系统错误）', error);
        }
    }

    /**
     * 一键导出符合 ARKPACK1 (.pack) 与 story/investigator 规范的 MOD 内容包
     */
    public static async exportToModPack(
        request: ExportContentPackageModPackRequest
    ): Promise<ExportContentPackageModPackData> {
        try {
            const response = await httpClient.post<ExportContentPackageModPackData>(
                '/api/content-package/export-mod-pack',
                request,
                {
                    timeout: 180000
                }
            );
            const data = response.data.data;
            if (!data) throw new ApiError(14005, 'MOD 包导出接口未返回结果');
            return { ...data, logs: data.logs ?? [] };
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            throw new ApiError(14005, '导出 MOD 内容包 (.pack) 失败（系统错误）', error);
        }
    }

    /**
     * 获取内容包中的遭遇组图片
     * @param packagePath 内容包文件的相对路径
     * @returns 遭遇组数据，包含工作空间路径、内容包路径、遭遇组列表和操作日志
     * @throws {ApiError} 当获取遭遇组失败时抛出错误
     */
    public static async getEncounterGroups(
        packagePath: string
    ): Promise<GetContentPackageEncounterGroupsData> {
        try {
            const requestData: GetContentPackageEncounterGroupsRequest = {
                package_path: packagePath
            };

            const response = await httpClient.post<GetContentPackageEncounterGroupsData>(
                '/api/content-package/encounter-groups',
                requestData,
                {
                    timeout: 60000 // 遭遇组获取可能较耗时，设置60秒超时
                }
            );

            // 确保响应有logs属性
            if (!response.logs) {
                response.logs = [];
            }

            // 确保遭遇组列表是数组
            if (!response.encounter_groups) {
                response.encounter_groups = [];
            }

            // 不要动这里，这里不是BUG
            return response.data.data;
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            throw new ApiError(14006, '获取内容包遭遇组失败（系统错误）', error);
        }
    }

    /**
     * 生成卡牌编号方案
     * @param packagePath 内容包文件的相对路径
     * @param noEncounterPosition 无遭遇组卡牌的位置，'before' 或 'after'，默认 'before'
     * @param startNumber 起始序号，默认 1
     * @param footerCopyright 底部版权信息，可选
     * @param footerIconPath 底标图标路径，可选
     * @returns 编号方案数据，包含编号方案列表和操作日志
     * @throws {ApiError} 当生成编号方案失败时抛出错误
     */
    public static async generateCardNumberingPlan(
        packagePath: string,
        noEncounterPosition: string = 'before',
        startNumber: number = 1,
        footerCopyright?: string,
        footerIconPath?: string,
        draft?: {filename: string; layout: CardLayout}[],
        sortOptions?: PackageSort
    ): Promise<GenerateCardNumberingPlanData> {
        try {
            const requestData: GenerateCardNumberingPlanRequest = {
                draft,
                sort_options: sortOptions,
                package_path: packagePath,
                no_encounter_position: noEncounterPosition,
                start_number: startNumber,
                footer_copyright: footerCopyright,
                footer_icon_path: footerIconPath
            };

            const response = (await httpClient.post<GenerateCardNumberingPlanData>(
                '/api/content-package/generate-numbering-plan',
                requestData,
                {
                    timeout: 30000 // 生成编号方案较快，设置30秒超时
                }
            )).data.data;

            // 确保响应有logs属性
            if (!response.logs) {
                response.logs = [];
            }

            // 确保编号方案列表是数组
            if (!response.numbering_plan) {
                response.numbering_plan = [];
            }

            return response;
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            throw new ApiError(14006, '生成卡牌编号方案失败（系统错误）', error);
        }
    }

    /**
     * 应用卡牌编号方案
     * @param packagePath 内容包文件的相对路径
     * @param numberingPlan 编号方案列表
     * @returns 应用结果，包含更新的卡牌数量和操作日志
     * @throws {ApiError} 当应用编号方案失败时抛出错误
     */
    public static async applyCardNumbering(
        packagePath: string,
        numberingPlan: CardNumberingPlanItem[]
    ): Promise<ApplyCardNumberingData> {
        try {
            const requestData: ApplyCardNumberingRequest = {
                package_path: packagePath,
                numbering_plan: numberingPlan
            };

            const response = (await httpClient.post<ApplyCardNumberingData>(
                '/api/content-package/apply-numbering',
                requestData,
                {
                    timeout: 60000 // 应用编号方案可能涉及文件写入，设置60秒超时
                }
            )).data.data;

            // 确保响应有logs属性
            if (!response.logs) {
                response.logs = [];
            }

            // 确保updated_count存在
            if (typeof response.updated_count !== 'number') {
                response.updated_count = 0;
            }

            return response;
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            throw new ApiError(14008, '应用卡牌编号方案失败（系统错误）', error);
        }
    }

    /**
     * 导出内容包为PNP PDF或图片
     * @param packagePath 内容包文件的相对路径
     * @param exportParams 导出参数（传递给ExportHelper），包含prefix字段用于图片模式
     * @param outputFilename 输出文件名，PDF模式默认'pnp_export.pdf'，图片模式作为内容包名称
     * @param mode 导出模式：'single_card'(单卡PDF)、'print_sheet'(打印纸PDF) 或 'images'(图片)，默认'single_card'
     * @param paperSize 纸张规格（仅在print_sheet模式下使用），默认'A4'
     * @returns 导出结果，包含输出路径、导出的卡牌数量和操作日志
     * @throws {ApiError} 当导出失败时抛出错误
     */
    public static async exportToPnp(
        packagePath: string,
        exportParams: ExportContentPackagePnpRequest['export_params'],
        outputFilename: string = 'pnp_export.pdf',
        mode: string = 'single_card',
        paperSize: string = 'A4'
    ): Promise<ExportContentPackagePnpData> {
        try {
            const requestData: ExportContentPackagePnpRequest = {
                package_path: packagePath,
                export_params: exportParams,
                output_filename: outputFilename,
                mode: mode,
                paper_size: paperSize
            };

            const response = (await httpClient.post<ExportContentPackagePnpData>(
                '/api/content-package/export-pnp',
                requestData,
                {
                    timeout: 0 // PNP导出可能非常耗时，设置用不超时
                }
            )).data.data;

            // 确保响应有logs属性
            if (!response.logs) {
                response.logs = [];
            }

            return response;
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            throw new ApiError(14010, '导出内容包为PNP失败（系统错误）', error);
        }
    }

    /**
     * 获取PNP导出实时日志
     * @param taskId 任务ID
     * @returns 日志数据
     */
    public static async getPnpExportLogs(taskId: string): Promise<{
        logs: string[];
        status: 'running' | 'completed' | 'failed';
        result: ExportContentPackagePnpData | null;
    }> {
        try {
            const response = (await httpClient.get(`/api/content-package/export-pnp/logs/${taskId}`)).data.data;
            return response;
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            throw new ApiError(14012, '获取PNP导出日志失败', error);
        }
    }

    /**
     * 按 slug + 现有 card_number 刷新内容包所有卡的 build_code
     * @param packagePath 内容包文件相对路径
     */
    public static async regenerateBuildCodes(packagePath: string): Promise<{ logs: string[] }> {
        try {
            const response = (await httpClient.post(
                '/api/content-package/regenerate-build-codes',
                { package_path: packagePath },
                { timeout: 60000 }
            )).data.data;
            return response;
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            throw new ApiError(14014, '刷新 build_code 失败', error);
        }
    }

    /**
     * 查询某张卡牌属于哪些内容包
     * @param filename 卡牌相对路径
     */
    public static async getPackagesForCard(filename: string): Promise<{
        packages: Array<{ path: string; name: string; code?: string; slug?: string }>;
    }> {
        try {
            const response = (await httpClient.get(
                `/api/content-package/packages-for-card?filename=${encodeURIComponent(filename)}`
            )).data.data;
            return response;
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            throw new ApiError(14013, '查询卡牌所属内容包失败', error);
        }
    }
}

// 导出便捷方法
export const {
    exportToTts,
    exportToArkhamdb,
    exportToArkhambuild,
    exportToModPack,
    getEncounterGroups,
    generateCardNumberingPlan,
    applyCardNumbering,
    exportToPnp,
    getPnpExportLogs
} = ContentPackageService;

export default ContentPackageService;