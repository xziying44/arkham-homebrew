import json
import mimetypes
import os
import platform
import queue
import sys
import threading
import time
import traceback
from typing import Optional
from functools import wraps

from PIL import Image
from flask import Flask, jsonify, request, send_from_directory, Response

from bin.config_directory_manager import config_dir_manager
from bin.file_manager import QuickStart
from bin.card_icons import IconStore, MAX_SVG, png_url
from bin.watermark import Watermark, export_size
from bin.card_templates import TemplateStore, TemplateError
from bin.gitHub_image import GitHubImageHost
from bin.logger import logger_manager
from bin.workspace_manager import WorkspaceManager, ScanProgressTracker
from bin.tts_script_generator import TtsScriptGenerator
from bin.image_uploader import create_uploader
from ResourceManager import get_resource_path, load_filename_mapping

mimetypes.init()
mimetypes.add_type('application/javascript', '.js')
mimetypes.add_type('application/javascript', '.mjs')
mimetypes.add_type('text/css', '.css')
mimetypes.add_type('image/svg+xml', '.svg')
mimetypes.add_type('application/json', '.json')
mimetypes.add_type('font/woff', '.woff')
mimetypes.add_type('font/woff2', '.woff2')
mimetypes.add_type('font/ttf', '.ttf')
mimetypes.add_type('font/otf', '.otf')


# 导入日志系统
# ============================================
# 辅助函数：获取用户可写的配置目录
# ============================================
def get_user_config_directory():
    return config_dir_manager.get_global_config_dir()


app = Flask(__name__)
if not hasattr(app, 'window'):
    app.window = None

# 全局状态锁，防止同时打开多个选择对话框
selection_lock = threading.Lock()
is_selecting = False

# 全局实例
quick_start = QuickStart(config_dir_manager.get_recent_directories_file_path())
current_workspace: WorkspaceManager = None
github_image_host = None
scan_tracker = ScanProgressTracker()  # 全局扫描进度追踪器

# ArkhamDB导入管理器
arkham_builder = {}

# PNP导出实时日志缓存
# 使用字典存储不同任务的日志，key为任务ID，value为日志列表和状态
pnp_export_logs = {}
pnp_export_logs_lock = threading.Lock()

# 记录服务启动
logger_manager.info("=" * 60)
logger_manager.info("阿卡姆印牌姬")
logger_manager.info("=" * 60)


# ================= 错误处理装饰器 =================

def handle_api_error(func):
    """
    API错误处理装饰器
    - 捕获所有异常
    - 返回具体的异常信息给用户
    - 在日志中记录完整的异常栈
    """

    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            # 获取完整的异常堆栈信息
            exc_type = type(e).__name__
            exc_message = str(e)
            exc_traceback = traceback.format_exc()

            # 在日志中记录完整的异常信息
            logger_manager.error(
                f"API错误 [{func.__name__}]: {exc_type}: {exc_message}\n{exc_traceback}"
            )

            # 构建用户友好的错误响应
            error_response = {
                "code": 9999,
                "msg": f"{exc_type}: {exc_message}",
                "data": {
                    "error_type": exc_type,
                    "error_detail": exc_message,
                    "endpoint": func.__name__
                }
            }

            return jsonify(error_response), 500

    return wrapper


def create_response(code=0, msg="操作成功", data=None):
    """创建统一的响应格式"""
    return {
        "code": code,
        "msg": msg,
        "data": data
    }


# ================= 辅助函数 =================

def _handle_directory_selection(selected_directory: Optional[str]):
    """处理选定的目录，无论是来自pywebview还是tkinter"""
    global current_workspace
    if selected_directory:
        logger_manager.info(f"用户选择目录: {selected_directory}")
        # 添加到最近记录
        quick_start.add_recent_directory(selected_directory)
        # 创建工作空间实例
        try:
            current_workspace = WorkspaceManager(selected_directory)
            logger_manager.info(f"工作空间创建成功: {selected_directory}")
            return jsonify(create_response(
                msg="目录选择成功",
                data={"directory": selected_directory}
            ))
        except Exception as e:
            logger_manager.exception(f"创建工作空间失败: {selected_directory}")
            return jsonify(create_response(
                code=1007,
                msg=f"创建工作空间失败: {type(e).__name__}: {str(e)}"
            )), 500
    else:
        logger_manager.info("用户取消了目录选择")
        return jsonify(create_response(
            code=1003,
            msg="用户取消了选择"
        ))


def check_workspace():
    """检查工作空间是否已初始化"""
    if current_workspace is None:
        logger_manager.warning("尝试访问未初始化的工作空间")
        return jsonify(create_response(
            code=3001,
            msg="请先选择或打开工作目录"
        )), 400
    return None


def build_steam_host_config(config: dict) -> dict:
    """为 Steam 云本地 HTTP 图床补充运行时配置。"""
    host_url = getattr(request, 'host_url', 'http://127.0.0.1:5000/')
    steam_base_url = str(host_url).rstrip('/')
    merged = config.copy()
    merged['steam_base_url'] = steam_base_url
    if current_workspace is not None:
        merged['workspace_path'] = getattr(current_workspace, 'workspace_path', '')
    return merged


def is_allowed_steam_export_path(relative_path: str) -> bool:
    """限制 Steam 静态资源只能访问导出目录。"""
    if not isinstance(relative_path, str) or not relative_path:
        return False

    normalized = relative_path.replace('\\', '/')
    while normalized.startswith('./'):
        normalized = normalized[2:]
    allowed_prefixes = ('.cards/', '.banner/', '.encounters/')
    return any(normalized.startswith(prefix) for prefix in allowed_prefixes)


def get_or_create_github_host():
    """获取或创建GitHub图床实例（改进版）"""
    global github_image_host, current_workspace

    if not current_workspace:
        return None, "请先选择工作空间"

    # 如果全局对象存在且已认证，直接返回
    if github_image_host and github_image_host.is_authenticated:
        return github_image_host, None

    # 获取GitHub配置进行静默登录
    config = current_workspace.get_config()
    github_token = config.get("github_token", "")

    if not github_token:
        return None, "请先配置GitHub Token"

    # 创建新实例并尝试静默登录
    temp_github_host = GitHubImageHost()
    if not temp_github_host.silent_login(github_token):
        return None, temp_github_host.get_last_error()

    # 只有登录成功后才赋值给全局变量（新登录替换旧登录）
    github_image_host = temp_github_host
    return github_image_host, None


# ================= 快速开始相关接口 =================

def _select_directory_with_tkinter(timeout: int = 300) -> Optional[str]:
    """通过 tkinter 打开目录选择对话框。

    无图形环境、未安装 Tk 共享库或对话框异常时抛出异常，由调用方降级到其他方式。
    """
    import tkinter as tk
    from tkinter import filedialog

    result_queue = queue.Queue()

    def worker():
        root = None
        try:
            root = tk.Tk()
            root.withdraw()
            root.lift()
            root.attributes("-topmost", True)
            directory = filedialog.askdirectory(
                title="请选择目录 (调试模式)",
                initialdir=os.getcwd()
            )
            result_queue.put(('success', directory))
        except Exception as e:
            logger_manager.exception("tkinter 目录选择对话框出错")
            result_queue.put(('error', f"{type(e).__name__}: {e}"))
        finally:
            try:
                if root is not None:
                    root.destroy()
            except Exception:
                pass

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    thread.join(timeout=timeout)

    if thread.is_alive():
        raise TimeoutError("操作超时，请重试")

    try:
        status, result = result_queue.get_nowait()
    except queue.Empty:
        raise RuntimeError("未能获取选择结果")

    if status != 'success':
        raise RuntimeError(result)
    return result or None


def _select_directory_with_zenity(timeout: int = 300) -> Optional[str]:
    """通过 zenity 打开系统目录选择对话框（Linux 桌面回退方案）。"""
    import shutil
    import subprocess

    zenity = shutil.which('zenity')
    if not zenity:
        raise RuntimeError("zenity 未安装")

    initial_dir = os.getcwd().rstrip(os.sep) + os.sep
    command = [
        zenity,
        '--file-selection',
        '--directory',
        '--title=请选择工作目录',
        f'--filename={initial_dir}',
    ]

    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout
        )
    except subprocess.TimeoutExpired:
        raise TimeoutError("操作超时，请重试")

    # zenity 退出码：0=确认，1=取消/关闭，5=超时
    if completed.returncode == 0:
        return completed.stdout.strip() or None
    if completed.returncode in (1, 5):
        return None
    raise RuntimeError(completed.stderr.strip() or f"zenity 退出码 {completed.returncode}")


@app.route('/api/select-directory', methods=['GET'])
@handle_api_error
def api_select_directory():
    """API接口：打开目录选择对话框"""
    global is_selecting
    logger_manager.info("收到目录选择请求")
    # 检测 Android 环境
    IS_ANDROID = 'ANDROID_ARGUMENT' in os.environ

    if IS_ANDROID:
        logger_manager.debug("Android 环境：使用原生目录选择器")

        # 防止重复调用
        if not selection_lock.acquire(blocking=False):
            logger_manager.warning("目录选择操作已在进行中")
            return jsonify(create_response(
                code=1001,
                msg="目录选择操作正在进行中，请稍后再试"
            )), 409

        try:
            is_selecting = True
            result_queue = queue.Queue()

            def on_directory_selected(path):
                """目录选择回调"""
                logger_manager.info(f"Android 目录选择回调: {path}")
                result_queue.put(path)

            # 调用 Android 目录选择器
            if hasattr(app, 'android_directory_picker'):
                app.android_directory_picker.pick_directory(on_directory_selected)

                # 等待用户选择（最多60秒）
                try:
                    selected_path = result_queue.get(timeout=60)
                    return _handle_directory_selection(selected_path)
                except queue.Empty:
                    logger_manager.error("Android 目录选择超时")
                    return jsonify(create_response(
                        code=1002,
                        msg="目录选择超时，请重试"
                    )), 408
            else:
                logger_manager.error("Android 目录选择器未初始化")
                # 降级方案：使用默认路径
                from android.storage import primary_external_storage_path
                default_path = os.path.join(
                    primary_external_storage_path(),
                    "ArkhamCardMaker"
                )
                os.makedirs(default_path, exist_ok=True)
                return _handle_directory_selection(default_path)

        finally:
            is_selecting = False
            selection_lock.release()

    # 判断是否在 pywebview 环境中运行
    if hasattr(app, 'window') and app.window:
        import webview
        # --- pywebview 模式 ---
        logger_manager.debug("使用 pywebview 模式打开目录选择对话框")
        result = app.window.create_file_dialog(webview.FOLDER_DIALOG)
        selected_dir = result[0] if result and len(result) > 0 else None
        return _handle_directory_selection(selected_dir)
    else:
        # --- server 模式：优先 tkinter，失败后回退 zenity ---
        if not selection_lock.acquire(blocking=False):
            logger_manager.warning("目录选择操作已在进行中")
            return jsonify(create_response(
                code=1001,
                msg="目录选择操作正在进行中，请稍后再试"
            )), 409
        try:
            is_selecting = True
            selected_dir = None

            try:
                logger_manager.debug("使用 tkinter 模式打开目录选择对话框")
                selected_dir = _select_directory_with_tkinter()
            except TimeoutError:
                logger_manager.error("目录选择操作超时")
                return jsonify(create_response(code=1002, msg="操作超时，请重试")), 408
            except Exception as tk_error:
                logger_manager.warning(
                    f"tkinter 目录选择不可用，尝试 zenity: {type(tk_error).__name__}: {tk_error}"
                )
                try:
                    logger_manager.debug("使用 zenity 模式打开目录选择对话框")
                    selected_dir = _select_directory_with_zenity()
                except TimeoutError:
                    logger_manager.error("目录选择操作超时")
                    return jsonify(create_response(code=1002, msg="操作超时，请重试")), 408
                except Exception as zenity_error:
                    logger_manager.exception(f"zenity 目录选择失败: {zenity_error}")
                    return jsonify(create_response(
                        code=1004,
                        msg=(
                            "当前环境无法打开目录选择对话框 "
                            f"(tkinter: {tk_error}; zenity: {zenity_error})"
                        )
                    )), 500

            return _handle_directory_selection(selected_dir)
        finally:
            is_selecting = False
            selection_lock.release()


@app.route('/api/recent-directories', methods=['GET'])
@handle_api_error
def get_recent_directories():
    """获取最近打开的目录列表"""
    logger_manager.debug("获取最近目录列表")
    records = quick_start.get_recent_directories()
    return jsonify(create_response(
        msg="获取最近目录成功",
        data={"directories": records}
    ))


@app.route('/api/recent-directories', methods=['DELETE'])
@handle_api_error
def clear_recent_directories():
    """清空最近目录记录"""
    logger_manager.info("清空最近目录记录")
    success = quick_start.clear_recent_directories()
    if success:
        logger_manager.info("最近目录记录已清空")
        return jsonify(create_response(msg="清空最近目录成功"))
    else:
        logger_manager.error("清空最近目录失败")
        return jsonify(create_response(
            code=2002,
            msg="清空最近目录失败"
        )), 500


@app.route('/api/recent-directories/<path:directory_path>', methods=['DELETE'])
@handle_api_error
def remove_recent_directory(directory_path):
    """移除指定的最近目录"""
    logger_manager.info(f"移除最近目录: {directory_path}")
    success = quick_start.remove_recent_directory(directory_path)
    if success:
        logger_manager.info(f"目录已移除: {directory_path}")
        return jsonify(create_response(msg="移除目录成功"))
    else:
        logger_manager.warning(f"目录不存在或移除失败: {directory_path}")
        return jsonify(create_response(
            code=2004,
            msg="目录不存在或移除失败"
        )), 404


@app.route('/api/open-workspace', methods=['POST'])
@handle_api_error
def open_workspace():
    """打开指定的工作空间"""
    global current_workspace

    data = request.get_json()
    if not data or 'directory' not in data:
        return jsonify(create_response(
            code=2006,
            msg="请提供目录路径"
        )), 400

    directory = data['directory']
    logger_manager.info(f"打开工作空间: {directory}")

    if not os.path.exists(directory):
        logger_manager.warning(f"目录不存在: {directory}")
        return jsonify(create_response(
            code=2007,
            msg="目录不存在"
        )), 404

    # 取消任何正在进行的扫描任务，避免并发上限与脏状态
    try:
        scan_tracker.cancel_all()
    except Exception:
        pass

    # 创建工作空间实例
    current_workspace = WorkspaceManager(directory)

    # 添加到最近记录
    quick_start.add_recent_directory(directory)

    logger_manager.info(f"工作空间已打开: {directory}")
    return jsonify(create_response(
        msg="工作空间打开成功",
        data={"directory": directory}
    ))


# ================= 工作空间相关接口 =================

@app.route('/api/file-tree', methods=['GET'])
@handle_api_error
def get_file_tree():
    """获取文件树(分层扫描: 立即返回目录结构,启动后台异步扫描card_type)"""
    global scan_tracker

    error_response = check_workspace()
    if error_response:
        return error_response

    include_hidden = request.args.get('include_hidden', 'false').lower() == 'true'
    include_card_type = request.args.get('include_card_type', 'false').lower() == 'true'
    mode = request.args.get('mode', 'normal')  # normal: 启动扫描; snapshot: 仅返回当前快照
    logger_manager.debug(f"获取文件树, include_hidden={include_hidden}, include_card_type={include_card_type}, mode={mode}")

    try:
        from bin.workspace_manager import WorkspaceScanner

        # 创建扫描器并快速返回目录结构(不含card_type)
        scanner = WorkspaceScanner(current_workspace.workspace_path)
        # 根据模式生成结构
        structure = scanner.scan_structure(include_hidden, include_card_type)

        # snapshot 模式下仅返回当前快照，不启动新的扫描任务
        if mode == 'snapshot':
            workspace_name = os.path.basename(current_workspace.workspace_path) or current_workspace.workspace_path
            file_tree = {
                'label': workspace_name,
                'key': f"workspace_{int(time.time() * 1000000)}",
                'type': 'workspace',
                'path': '.',
                'children': structure
            }

            return jsonify(create_response(
                msg="获取文件树快照成功",
                data={
                    "fileTree": file_tree,
                    "status": "snapshot",
                    "timestamp": time.time()
                }
            ))

        # 启动后台异步扫描（默认模式）
        scan_id = scan_tracker.start_scan(current_workspace.workspace_path, scanner)

        # 构建完整的根节点
        workspace_name = os.path.basename(current_workspace.workspace_path) or current_workspace.workspace_path
        file_tree = {
            'label': workspace_name,
            'key': f"workspace_{int(time.time() * 1000000)}",
            'type': 'workspace',
            'path': '.',
            'children': structure
        }

        return jsonify(create_response(
            msg="获取文件树成功",
            data={
                "fileTree": file_tree,
                "scanId": scan_id,
                "status": "scanning",
                "timestamp": time.time()
            }
        ))

    except Exception as e:
        logger_manager.error(f"获取文件树失败: {e}", exc_info=True)
        return jsonify(create_response(
            code=500,
            msg=f"获取文件树失败: {str(e)}"
        ))


@app.route('/api/workspace/scan-progress/<scan_id>', methods=['GET'])
@handle_api_error
def get_scan_progress(scan_id):
    """获取扫描进度(轮询接口)"""
    global scan_tracker

    error_response = check_workspace()
    if error_response:
        return error_response

    progress = scan_tracker.get_progress(scan_id)

    if 'error' in progress:
        return jsonify(create_response(
            code=404,
            msg=f"扫描任务未找到: {scan_id}"
        ))

    # 支持自定义返回增量条目数量，默认 200，最大 1000
    try:
        limit = int(request.args.get('limit', '200'))
    except Exception:
        limit = 200
    limit = max(1, min(limit, 1000))

    return jsonify(create_response(
        msg="获取扫描进度成功",
        data={
            "status": progress.get('status'),
            "progress": progress.get('progress'),
            "data": progress.get('data', [])[-limit:],
            "timestamp": time.time()
        }
    ))


@app.route('/api/workspace/report-visible-nodes', methods=['POST'])
@handle_api_error
def report_visible_nodes():
    """接收前端可见节点报告,调整扫描优先级(EP-002)"""
    global scan_tracker

    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    scan_id = data.get('scan_id')
    visible_paths = data.get('visible_paths', [])

    if not scan_id or not visible_paths:
        return jsonify(create_response(
            code=400,
            msg="缺少必需参数: scan_id 或 visible_paths"
        ))

    try:
        scan_tracker.prioritize_visible_nodes(scan_id, visible_paths)
    except Exception as e:
        logger_manager.warning(f"优先级调整失败: {e}")

    return jsonify(create_response(
        msg="优先级调整成功",
        data={
            "status": "priority_updated",
            "visible_count": len(visible_paths),
            "timestamp": time.time()
        }
    ))


@app.route('/api/workspace/refresh-cache', methods=['POST'])
@handle_api_error
def refresh_cache():
    """强制刷新缓存并重新扫描"""
    global scan_tracker

    error_response = check_workspace()
    if error_response:
        return error_response

    try:
        from bin.workspace_manager import WorkspaceScanner

        # 取消任何在跑的扫描任务
        try:
            scan_tracker.cancel_all()
        except Exception:
            pass

        # 创建扫描器并清除缓存
        scanner = WorkspaceScanner(current_workspace.workspace_path)
        scanner.cache_manager.clear_cache()
        scanner.cache_manager.save_cache()

        # 快速返回目录结构
        structure = scanner.scan_structure(include_hidden=False)

        # 启动新的扫描任务
        scan_id = scan_tracker.start_scan(current_workspace.workspace_path, scanner)

        # 构建完整的根节点
        workspace_name = os.path.basename(current_workspace.workspace_path) or current_workspace.workspace_path
        file_tree = {
            'label': workspace_name,
            'key': f"workspace_{int(time.time() * 1000000)}",
            'type': 'workspace',
            'path': '.',
            'children': structure
        }

        return jsonify(create_response(
            msg="缓存刷新成功",
            data={
                "fileTree": file_tree,
                "scanId": scan_id,
                "status": "refreshing",
                "timestamp": time.time()
            }
        ))

    except Exception as e:
        logger_manager.error(f"刷新缓存失败: {e}", exc_info=True)
        return jsonify(create_response(
            code=500,
            msg=f"刷新缓存失败: {str(e)}"
        ))


@app.route('/api/create-directory', methods=['POST'])
@handle_api_error
def create_directory():
    """创建目录"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'name' not in data:
        return jsonify(create_response(
            code=3003,
            msg="请提供目录名称"
        )), 400

    dir_name = data['name']
    parent_path = data.get('parent_path')

    logger_manager.info(f"创建目录: {dir_name}, parent: {parent_path}")

    success = current_workspace.create_directory(dir_name, parent_path)

    if success:
        logger_manager.info(f"目录创建成功: {dir_name}")
        return jsonify(create_response(msg="目录创建成功"))
    else:
        logger_manager.error(f"目录创建失败: {dir_name}")
        return jsonify(create_response(
            code=3004,
            msg="目录创建失败"
        )), 500


@app.route('/api/card-templates', methods=['GET', 'POST'])
@app.route('/api/card-templates/<key>', methods=['GET', 'PUT', 'DELETE'])
@handle_api_error
def card_templates(key=None):
    error = check_workspace()
    if error:
        return error
    try:
        store = TemplateStore(current_workspace.workspace_path)
        if request.method == 'GET':
            result = store.read(key) if key else store.catalog()
        elif request.method == 'DELETE':
            result = store.delete(key, request.args.get('revision'))
        else:
            data = request.get_json()
            if not isinstance(data, dict):
                raise TemplateError('模板数据无效')
            result = store.save(data, key)
        return jsonify(create_response(data=result))
    except TemplateError as exc:
        return jsonify(create_response(code=3020, msg=str(exc))), 400


@app.route('/api/create-file', methods=['POST'])
@handle_api_error
def create_file():
    """创建文件"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'name' not in data:
        return jsonify(create_response(
            code=3006,
            msg="请提供文件名称"
        )), 400

    file_name = data['name']
    content = data.get('content', '')
    parent_path = data.get('parent_path')

    logger_manager.info(f"创建文件: {file_name}, parent: {parent_path}")

    if not isinstance(file_name, str) or not file_name.strip() or any(ch in file_name for ch in ('/', '\\', '\0')):
        return jsonify(create_response(code=3006, msg="文件名称无效")), 400
    if file_name.lower().endswith('.card'):
        path = current_workspace._get_absolute_path(os.path.join(parent_path or '', file_name))
        if os.path.exists(path):
            return jsonify(create_response(code=3007, msg="同名卡牌已存在，请使用其他名称")), 400
    success = current_workspace.create_file(file_name, content, parent_path)

    if not success and file_name.rstrip().lower().endswith('.pack'):
        path = current_workspace._get_absolute_path(os.path.join(parent_path or '', file_name))
        if os.path.lexists(path):
            return jsonify(create_response(code=3021, msg="同名内容包已存在，请使用其他名称")), 400

    if success:
        logger_manager.info(f"文件创建成功: {file_name}")
        return jsonify(create_response(msg="文件创建成功"))
    else:
        logger_manager.error(f"文件创建失败: {file_name}")
        return jsonify(create_response(
            code=3007,
            msg="文件创建失败"
        )), 500


@app.route('/api/rename-item', methods=['PUT'])
@handle_api_error
def rename_item():
    """重命名文件或目录"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'old_path' not in data or 'new_name' not in data:
        return jsonify(create_response(
            code=3009,
            msg="请提供原路径和新名称"
        )), 400

    old_path = data['old_path']
    new_name = data['new_name']

    logger_manager.info(f"重命名: {old_path} -> {new_name}")

    success = current_workspace.rename_item(old_path, new_name)

    if success:
        logger_manager.info(f"重命名成功: {old_path} -> {new_name}")
        return jsonify(create_response(msg="重命名成功"))
    else:
        logger_manager.warning(f"重命名失败: {old_path} -> {new_name}")
        return jsonify(create_response(
            code=3010,
            msg="重命名失败，可能是目标名称已存在或路径无效"
        )), 400


@app.route('/api/delete-item', methods=['DELETE'])
@handle_api_error
def delete_item():
    """删除文件或目录"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'path' not in data:
        return jsonify(create_response(
            code=3012,
            msg="请提供要删除的路径"
        )), 400

    item_path = data['path']

    logger_manager.info(f"删除项目: {item_path}")

    success = current_workspace.delete_item(item_path)

    if success:
        logger_manager.info(f"删除成功: {item_path}")
        return jsonify(create_response(msg="删除成功"))
    else:
        logger_manager.warning(f"删除失败: {item_path}")
        return jsonify(create_response(
            code=3013,
            msg="删除失败，路径可能无效或不存在"
        )), 400


@app.route('/api/file-content', methods=['GET'])
@handle_api_error
def get_file_content():
    """获取文件内容"""
    error_response = check_workspace()
    if error_response:
        return error_response

    file_path = request.args.get('path')
    if not file_path:
        return jsonify(create_response(
            code=3015,
            msg="请提供文件路径"
        )), 400

    logger_manager.debug(f"获取文件内容: {file_path}")

    content = current_workspace.get_file_content(file_path)

    if content is not None:
        return jsonify(create_response(
            msg="获取文件内容成功",
            data={"content": content}
        ))
    else:
        logger_manager.warning(f"文件不存在或无法读取: {file_path}")
        return jsonify(create_response(
            code=3016,
            msg="文件不存在或无法读取"
        )), 404


@app.route('/api/file-content', methods=['PUT'])
@handle_api_error
def save_file_content():
    """保存文件内容"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'path' not in data or 'content' not in data:
        return jsonify(create_response(
            code=3018,
            msg="请提供文件路径和内容"
        )), 400

    file_path = data['path']
    content = data['content']

    logger_manager.info(f"保存文件: {file_path}")

    success = current_workspace.save_file_content(file_path, content)

    if success:
        logger_manager.info(f"文件保存成功: {file_path}")
        return jsonify(create_response(msg="保存文件成功"))
    else:
        logger_manager.error(f"文件保存失败: {file_path}")
        return jsonify(create_response(
            code=3019,
            msg="保存文件失败"
        )), 500


@app.route('/api/image-content', methods=['GET'])
@handle_api_error
def get_image_content():
    """获取图片内容（base64格式）"""
    error_response = check_workspace()
    if error_response:
        return error_response

    image_path = request.args.get('path')
    if not image_path:
        return jsonify(create_response(
            code=5001,
            msg="请提供图片路径"
        )), 400

    logger_manager.debug(f"获取图片内容: {image_path}")

    image_base64 = current_workspace.get_image_as_base64(image_path)

    if image_base64 is not None:
        return jsonify(create_response(
            msg="获取图片内容成功",
            data={"content": image_base64}
        ))
    else:
        logger_manager.warning(f"图片文件不存在或无法读取: {image_path}")
        return jsonify(create_response(
            code=5002,
            msg="图片文件不存在或无法读取"
        )), 404


@app.route('/api/file-info', methods=['GET'])
@handle_api_error
def get_file_info():
    """获取文件信息"""
    error_response = check_workspace()
    if error_response:
        return error_response

    file_path = request.args.get('path')
    if not file_path:
        return jsonify(create_response(
            code=5004,
            msg="请提供文件路径"
        )), 400

    logger_manager.debug(f"获取文件信息: {file_path}")

    file_info = current_workspace.get_file_info(file_path)

    if file_info is not None:
        return jsonify(create_response(
            msg="获取文件信息成功",
            data={"fileInfo": file_info}
        ))
    else:
        logger_manager.warning(f"文件不存在或无法访问: {file_path}")
        return jsonify(create_response(
            code=5005,
            msg="文件不存在或无法访问"
        )), 404


@app.route('/api/ai/settings', methods=['GET', 'PUT'])
@app.route('/api/ai/test', methods=['POST'])
@app.route('/api/ai/translate', methods=['POST'])
def workspace_ai():
    from bin.workspace_ai import WorkspaceAI
    workspace = current_workspace
    if not workspace:
        return jsonify(create_response(code=3001, msg='请先打开工作区'))
    if request.headers.get('Sec-Fetch-Site') == 'cross-site' or request.headers.get('X-Card-Editor') != '1':
        return jsonify(create_response(code=6002, msg='请从制卡器发起请求')), 403
    try:
        client = WorkspaceAI(get_user_config_directory(), workspace.workspace_path)
        if request.method == 'GET':
            result = client.public()
        else:
            if not request.is_json or not 0 < (request.content_length or 0) <= 131072:
                raise ValueError('请选择少量文字后重试')
            data = request.get_json(silent=True)
            handler = {'settings':client.save, 'test':client.test, 'translate':client.translate}
            result = handler[request.path.split('/')[-1]](data)
        response = jsonify(create_response(data=result))
    except ValueError as exc:
        response = jsonify(create_response(code=6002, msg=str(exc)))
    except Exception:
        # Do not include transport errors, request bodies or authorization headers in logs.
        response = jsonify(create_response(code=6002, msg='无法访问 AI 配置或本地缓存，请检查存储权限'))
    response.cache_control.no_store = True
    return response


@app.route('/api/localizer/import', methods=['POST'])
@handle_api_error
def import_card_face():
    from pathlib import Path
    from localizer.import_service import import_face
    from localizer.recognition import catalog, MAX_FILE
    error = check_workspace()
    if error:
        return error
    root = Path(get_user_config_directory())
    if (request.content_length or 0) > MAX_FILE + 65536:
        return jsonify(create_response(code=6002, msg='上传的图片超过 16 MB'))
    upload = request.files.get('image')
    if upload is None:
        return jsonify(create_response(code=6002, msg='请选择一张完整的卡牌正面'))
    try:
        records = catalog(root, current_workspace.workspace_path)
        result = import_face(root, records, upload.stream.read(MAX_FILE + 1), request.form)
    except ValueError as exc:
        return jsonify(create_response(code=6002, msg=str(exc)))
    return jsonify(create_response(data=result))


@app.route('/api/localizer/core/<code>', methods=['GET'])
@handle_api_error
def core_card_sample(code):
    from pathlib import Path
    if code not in {str(n) for n in range(12001, 12016)}:
        return jsonify(create_response(code=404, msg='无此样本')), 404
    return send_from_directory(Path(get_user_config_directory()) / 'build-images', code + '.webp')


@app.route('/api/localizer/catalog', methods=['GET'])
@app.route('/api/localizer/<code>', methods=['GET'])
@app.route('/api/localizer/<code>/kit', methods=['GET'])
@app.route('/api/localizer/<code>/restore', methods=['POST'])
@handle_api_error
def novella_localizer(code=None):
    from pathlib import Path
    from flask import send_file
    from localizer.service import available, catalog, process
    error = check_workspace()
    if error:
        return error
    root = Path(get_user_config_directory())
    records = catalog(root, current_workspace.workspace_path)
    if not code:
        cards = [{key: r.get(key) for key in ('code', 'name', 'real_name', 'type_code')}
                 for r in records.values()]
        from localizer.recognition import catalog as import_catalog
        core = [dict(code=c, name=r.get('name'), real_name=r.get('real_name'))
                for c, r in sorted(import_catalog(root, current_workspace.workspace_path).items())
                if '12001' <= c <= '12015' and (root / 'build-images' / (c + '.webp')).is_file()]
        return jsonify(create_response(data=dict(cards=cards, core=core, ai=available(root / 'localizer'))))
    if code not in records:
        return jsonify(create_response(code=404, msg='未找到该小说卡')), 404
    action = request.path.rsplit('/', 1)[-1]
    result = process(root, records[code], action)
    if action == 'kit':
        return send_file(result, mimetype='application/zip', as_attachment=True,
                         download_name=code + '-agent.zip')
    return jsonify(create_response(data=result))


@app.route('/api/deck/cards', methods=['GET'])
def deck_card_pool():
    """Prefer the active workspace's catalog, then the local application catalog."""
    roots = [get_user_config_directory()]
    if current_workspace:
        roots.insert(0, current_workspace.workspace_path)
    for root in roots:
        path = os.path.join(root, 'cards.json')
        if os.path.isfile(path) and not os.path.islink(path):
            response = send_from_directory(root, 'cards.json', mimetype='application/json')
            response.headers['X-Card-Source'] = 'workspace' if root != roots[-1] else 'local'
            response.cache_control.no_store = True
            return response
    return jsonify(error='cards.json'), 404


@app.route('/api/status', methods=['GET'])
@handle_api_error
def get_status():
    """获取服务状态"""
    return jsonify(create_response(
        msg="服务正常运行",
        data={
            "service": "file-manager",
            "version": "2.0.0",
            "is_selecting": is_selecting,
            "has_workspace": current_workspace is not None,
            "workspace_path": current_workspace.workspace_path if current_workspace else None
        }
    ))


# ================= 卡牌生成相关接口 =================

def _preview_rgb(image):
    # JPEG 不支持透明通道，未放置插画的区域按白纸显示。
    if image.mode == 'RGBA':
        paper = Image.new('RGB', image.size, 'white')
        paper.paste(image, mask=image.getchannel('A'))
        return paper
    return image.convert('RGB')


def _layout_manager(data):
    path = data.get('package_path')
    if not isinstance(path, str) or not path.endswith('.pack'):
        raise ValueError('需要有效的内容包路径')
    manager = current_workspace.get_content_package(path)
    if not manager:
        raise ValueError('内容包不存在或无法读取')
    return manager


def _resolve_pack_card(data):
    from bin.card_translations import localized_card
    language = data.get('card_language')
    if not data.get('package_path'):
        return localized_card(data['json_data'], language, force=True)
    manager = _layout_manager(data)
    filename = data.get('card_filename')
    if filename not in manager.entries:
        raise ValueError('卡牌不属于指定的内容包')
    return manager.resolve_card(filename, data['json_data'], language)


@app.route('/api/content-package/layout', methods=['POST'])
@handle_api_error
def package_layout():
    """仅返回编排需要的原始字段，不向浏览器传输整包插画。"""
    from bin.package_layout import LAYOUT_FIELDS
    error = check_workspace()
    if error:
        return error
    manager = _layout_manager(request.get_json())
    cards = []
    for filename in manager.entries:
        source = manager._read_source(filename)
        fields = {k: source[k] for k in ('type', 'name', *LAYOUT_FIELDS)
                  if source and k in source}
        cards.append(dict(fields, filename=filename, missing=not source))
    return jsonify(create_response(data={'cards': cards}))


@app.route('/api/illustration-region', methods=['POST'])
@handle_api_error
def illustration_region():
    error = check_workspace()
    if error:
        return error
    data = request.get_json()
    creator = current_workspace.creator
    fields = creator._preprocessing_json({k: data[k] for k in ('type', 'special_type', 'image_mode', 'mini_style', 'is_back', 's1_variant', 'art_version') if k in data})
    region = creator.illustration_regions(fields, (int(data['width']), int(data['height'])))
    return jsonify(create_response(data=region))


@app.route('/api/generate-card', methods=['POST'])
@handle_api_error
def generate_card():
    """生成卡图"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'json_data' not in data:
        return jsonify(create_response(
            code=4001,
            msg="请提供卡牌JSON数据"
        )), 400

    json_data = _resolve_pack_card(data)
    card_name = json_data.get('name', 'Unknown')
    logger_manager.info(f"生成卡图: {card_name}")

    # 处理引用卡牌
    json_data = current_workspace.resolve_reference_card(json_data, allow_reference=True)

    # 检查版本号判断是否为双面卡牌
    version = json_data.get('version', '')

    card = None
    card_image = None
    back_image = None

    thumbnail = data.get('thumbnail') is True
    if version == "2.0" and not thumbnail:
        logger_manager.debug("生成双面卡牌")
        # 双面卡牌处理
        double_sided_result = current_workspace.generate_double_sided_card_image(json_data)
        if double_sided_result is None:
            logger_manager.error(f"生成双面卡图失败: {card_name}")
            return jsonify(create_response(
                code=4002,
                msg="生成双面卡图失败"
            )), 500

        front_card = double_sided_result['front']
        back_card = double_sided_result['back']

        card_image = front_card.image if front_card else None
        back_image = back_card.image if back_card else None
        card = front_card
    else:
        logger_manager.debug("生成单面卡牌")
        # 单面卡牌处理
        card = current_workspace.generate_card_image(json_data)
        card_image = card.image if card else None

        # 判断是否为勘误模式
        if os.environ.get('APP_MODE', 'normal') == 'check':
            try:
                logger_manager.debug("勘误模式: 生成对比图")
                original_image = current_workspace.get_card_base64(json_data)
                # 如果picture_path为str则读取PIL图片并复制到内存
                if isinstance(original_image, str):
                    with Image.open(original_image) as img:
                        original_image = img.copy()

                # 处理图片旋转
                if card_image.width > card_image.height and original_image.width < original_image.height:
                    original_image = original_image.rotate(90, expand=True)

                # 缩放到图片大小
                original_image = original_image.resize((card_image.width, card_image.height))

                # 判断是否为横向图片
                if card_image.width > card_image.height:
                    # 横向图片：上下拼接（原图在上，生成图在下）
                    card_errata = Image.new('RGB', (card_image.width, card_image.height * 2), (255, 255, 255))
                    card_errata.paste(original_image, (0, 0))
                    card_errata.paste(card_image, (0, card_image.height))
                else:
                    # 纵向图片：左右拼接（原图在左，生成图在右）
                    card_errata = Image.new('RGB', (card_image.width * 2, card_image.height), (255, 255, 255))
                    card_errata.paste(original_image, (0, 0))
                    card_errata.paste(card_image, (card_image.width, 0))

                card_image = card_errata
            except Exception as e:
                logger_manager.warning(f"勘误模式生成对比图失败: {str(e)}")

    if card_image is None:
        logger_manager.error(f"生成卡图失败: {card_name}")
        return jsonify(create_response(
            code=4002,
            msg="生成卡图失败"
        )), 500

    # 将图片转换为base64返回
    import io
    import base64

    img_buffer = io.BytesIO()
    card_image = _preview_rgb(card_image)
    if thumbnail:
        card_image.thumbnail((320, 360))
    card_image.save(img_buffer, format='JPEG', quality=85 if thumbnail else 95)
    img_str = base64.b64encode(img_buffer.getvalue()).decode()

    # 构建响应数据
    response_data = {
        "image": f"data:image/jpeg;base64,{img_str}",
        "box_position": card.get_upgrade_card_box_position() if card else []
    }

    # 如果有背面图片，也转换为base64并添加到响应中
    if back_image is not None:
        back_buffer = io.BytesIO()
        back_image = _preview_rgb(back_image)
        back_image.save(back_buffer, format='JPEG', quality=95)
        back_str = base64.b64encode(back_buffer.getvalue()).decode()
        response_data["back_image"] = f"data:image/jpeg;base64,{back_str}"

    logger_manager.info(f"卡图生成成功: {card_name}")
    return jsonify(create_response(
        msg="生成卡图成功",
        data=response_data
    ))


@app.route('/api/watermark-preview', methods=['POST'])
@handle_api_error
def watermark_preview():
    """Return a sanitized transparent raster, never serve the uploaded SVG."""
    from io import BytesIO
    try:
        mark = Watermark(request.get_json())
    except ValueError as exc:
        return jsonify(create_response(code=4004, msg=str(exc))), 400
    out = BytesIO()
    mark.master.save(out, format='PNG')
    return jsonify(create_response(data=dict(image=png_url(out.getvalue()),
        front=export_size(10000, False)/10000, back=export_size(10000, True)/10000)))


@app.route('/api/save-card', methods=['POST'])
@handle_api_error
def save_card():
    """保存卡图到文件（支持双面卡牌、多种格式和质量设置，以及内容包导出旋转）"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    required_fields = ['json_data', 'filename']
    missing_fields = [field for field in required_fields if field not in data]

    if missing_fields:
        return jsonify(create_response(
            code=4004,
            msg=f"请提供必要字段: {', '.join(missing_fields)}"
        )), 400

    json_data = _resolve_pack_card(data)
    filename = data['filename']
    parent_path = data.get('parent_path')

    # 新增参数：导出格式和质量
    export_format = data.get('format', 'JPG').upper()
    quality = data.get('quality', 95)
    rotate_landscape = data.get('rotate_landscape', False)

    logger_manager.info(f"保存卡图: {filename}, 格式: {export_format}, 质量: {quality}")

    # 验证格式参数
    if export_format not in ['PNG', 'JPG']:
        return jsonify(create_response(
            code=4007,
            msg="导出格式只支持PNG和JPG"
        )), 400

    # 验证质量参数
    if not isinstance(quality, int) or not (1 <= quality <= 100):
        return jsonify(create_response(
            code=4008,
            msg="图片质量必须是1-100之间的整数"
        )), 400

    try:
        watermark = Watermark(data['watermark']) if data.get('watermark') is not None else None
    except ValueError as exc:
        return jsonify(create_response(code=4004, msg=str(exc))), 400
    if watermark:
        filename += '_wm'
    saved_files = current_workspace.save_card_image_enhanced(
        json_data, filename, parent_path, export_format, quality, rotate_landscape, watermark
    )

    if saved_files and saved_files.get("saved_files"):
        logger_manager.info(f"卡图保存成功: {saved_files}")
        return jsonify(create_response(
            msg="保存卡图成功",
            data={"saved_files": saved_files}
        ))
    else:
        logger_manager.error(f"保存卡图失败: {filename}")
        return jsonify(create_response(
            code=4005,
            msg="保存卡图失败"
        )), 500


# ================= 配置项相关接口 =================

@app.route('/api/config', methods=['GET'])
@handle_api_error
def get_config():
    """获取配置项"""
    if current_workspace is None:
        # ✅ 修复：使用用户可写的配置目录
        config_dir = get_user_config_directory()
        temp_workspace = WorkspaceManager(config_dir)
        config = temp_workspace.get_global_config()
    else:
        config = current_workspace.get_config()
    logger_manager.debug("获取配置成功")
    return jsonify(create_response(
        msg="获取配置成功",
        data={"config": config}
    ))


@app.route('/api/config', methods=['PUT'])
@handle_api_error
def save_config():
    """保存配置项"""
    data = request.get_json()
    if not data or 'config' not in data:
        return jsonify(create_response(
            code=6002,
            msg="请提供配置数据"
        )), 400
    config = data['config']
    logger_manager.info("保存配置")
    if current_workspace is None:
        # ✅ 修复：使用用户可写的配置目录
        config_dir = get_user_config_directory()
        temp_workspace = WorkspaceManager(config_dir)
        success = temp_workspace.save_global_config(config)
    else:
        success = current_workspace.save_config(config)
    if success:
        logger_manager.info("配置保存成功")
        return jsonify(create_response(msg="保存配置成功"))
    else:
        logger_manager.error("配置保存失败")
        return jsonify(create_response(
            code=6003,
            msg="保存配置失败"
        )), 500


@app.route('/api/glossary', methods=['GET', 'POST'])
@handle_api_error
def glossary():
    from bin.glossary_store import MAX_BYTES, GlossaryError, import_entries, read_overrides

    config_dir = get_user_config_directory()
    if request.method == 'GET':
        return jsonify(create_response(data=read_overrides(config_dir)))
    if (request.content_length or 0) > MAX_BYTES:
        return jsonify(create_response(code=6002, msg='词汇文件不能超过 2 MiB')), 413
    try:
        entries = import_entries(config_dir, request.get_json(silent=True))
    except GlossaryError as exc:
        return jsonify(create_response(code=6002, msg=str(exc))), 400
    return jsonify(create_response(data=entries))


@app.route('/api/language-config', methods=['GET'])
@handle_api_error
def get_language_config():
    """获取多语言字体与文本配置"""

    # 用户配置与默认模板路径
    user_config_path = config_dir_manager.get_language_config_file_path()
    default_config_path = get_resource_path('fonts/language_config.json')

    config_data = []

    # 优先读取用户配置，其次读取默认模板
    try:
        if os.path.exists(user_config_path):
            with open(user_config_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
        elif os.path.exists(default_config_path):
            with open(default_config_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
        else:
            logger_manager.info("[LanguageConfig] 未找到任何语言配置文件，返回空配置")
    except Exception as e:
        logger_manager.error(f"[LanguageConfig] 加载语言配置失败: {e}", exc_info=True)

    # 字体列表：优先通过当前工作区的 FontManager 获取已加载字体
    default_fonts_dir = get_resource_path('fonts')
    fonts_dir_is_workspace = False
    workspace_fonts_dir = None

    if current_workspace is not None:
        workspace_fonts_dir = os.path.join(current_workspace.workspace_path, 'fonts')
        if os.path.exists(workspace_fonts_dir) and os.path.isdir(workspace_fonts_dir):
            fonts_dir_is_workspace = True

    fonts = []
    try:
        if current_workspace is not None and getattr(current_workspace, 'font_manager', None) is not None:
            fm = current_workspace.font_manager
            try:
                fm._load_fonts()
            except Exception as e:
                logger_manager.error(f"[LanguageConfig] 刷新字体列表失败: {e}", exc_info=True)

            try:
                fonts = fm.get_available_font_display_names()
            except Exception as e:
                logger_manager.error(f"[LanguageConfig] 获取 FontManager 字体名称失败: {e}", exc_info=True)

        # 如果 FontManager 不可用或获取失败，退回到空列表（前端仍可正常工作）
    except Exception as e:
        logger_manager.error(f"[LanguageConfig] 处理字体列表时异常: {e}", exc_info=True)

    return jsonify(create_response(
        msg="获取语言配置成功",
        data={
            "config": config_data,
            "fonts": fonts,
            "fontsDir": workspace_fonts_dir or default_fonts_dir,
            "fontsDirIsWorkspace": fonts_dir_is_workspace
        }
    ))


@app.route('/api/language-config', methods=['PUT'])
@handle_api_error
def save_language_config():
    """保存多语言字体与文本配置"""
    data = request.get_json()
    if not data or 'config' not in data:
        return jsonify(create_response(
            code=6002,
            msg="请提供语言配置数据"
        )), 400

    config_data = data['config']
    user_config_path = config_dir_manager.get_language_config_file_path()

    try:
        os.makedirs(os.path.dirname(user_config_path), exist_ok=True)
        with open(user_config_path, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, ensure_ascii=False, indent=2)
        logger_manager.info(f"[LanguageConfig] 语言配置保存成功: {user_config_path}")

        # 保存后尝试刷新当前工作区的字体与语言配置
        try:
            from ResourceManager import FontManager  # 仅用于类型提示，避免循环导入

            if current_workspace is not None and getattr(current_workspace, 'font_manager', None) is not None:
                fm = current_workspace.font_manager

                # 若工作区存在 fonts 目录，则作为额外字体目录附加
                workspace_fonts_dir = os.path.join(current_workspace.workspace_path, 'fonts')
                if os.path.exists(workspace_fonts_dir) and os.path.isdir(workspace_fonts_dir):
                    try:
                        fm.add_font_folder(workspace_fonts_dir)
                    except Exception as e:
                        logger_manager.error(f"[LanguageConfig] 附加工作区字体目录失败: {e}", exc_info=True)

                # 重新加载字体与语言配置
                fm._load_fonts()
                fm._load_language_configs()
                logger_manager.info("[LanguageConfig] 已刷新 FontManager 字体与语言配置")
        except Exception as e:
            logger_manager.error(f"[LanguageConfig] 刷新 FontManager 配置失败: {e}", exc_info=True)

        return jsonify(create_response(msg="保存语言配置成功"))
    except Exception as e:
        logger_manager.error(f"[LanguageConfig] 保存语言配置失败: {e}", exc_info=True)
        return jsonify(create_response(
            code=6003,
            msg="保存语言配置失败"
        )), 500


@app.route('/api/card-icons', methods=['GET', 'POST', 'PUT'])
@handle_api_error
def card_icons():
    """列出图标、只读预览或保存图标与布局。"""
    error_response = check_workspace()
    if error_response:
        return error_response
    icons = IconStore(current_workspace)
    try:
        if request.method == 'GET':
            items = icons.choices(request.args.get('kind'))
            result = {'options': [{'label': p.name, 'value': key} for key, p in sorted(items.items())]}
        else:
            if (request.content_length or 0) > MAX_SVG * 3:
                raise ValueError('SVG 文件超过大小限制')
            data = request.get_json(silent=True)
            if not isinstance(data, dict):
                raise ValueError('无效的图标参数')
            result = icons.edit(data, save=request.method == 'PUT')
        return jsonify(create_response(data=result))
    except (ValueError, OSError) as exc:
        return jsonify(create_response(code=3020, msg=str(exc))), 400


@app.route('/api/card-icons/export', methods=['POST'])
@handle_api_error
def export_card_icon():
    error_response = check_workspace()
    if error_response:
        return error_response
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get('path'), str):
        return jsonify(create_response(code=3020, msg='请选择 SVG 图标')), 400
    try:
        path = IconStore(current_workspace).export_png(data['path'])
        return jsonify(create_response(data={'path': path}))
    except (ValueError, OSError) as exc:
        return jsonify(create_response(code=3020, msg=str(exc))), 400


@app.route('/api/encounter-groups', methods=['GET'])
@handle_api_error
def get_encounter_groups():
    """获取遭遇组列表"""
    error_response = check_workspace()
    if error_response:
        return error_response

    logger_manager.debug("获取遭遇组列表")
    encounter_groups = current_workspace.get_encounter_groups()
    return jsonify(create_response(
        msg="获取遭遇组列表成功",
        data={"encounter_groups": encounter_groups}
    ))


@app.route('/api/content-package/encounter-groups', methods=['POST'])
@handle_api_error
def get_content_package_encounter_groups():
    """获取内容包中的遭遇组图片"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'package_path' not in data:
        return jsonify(create_response(
            code=16001,
            msg="请提供内容包文件路径"
        )), 400

    package_path = data['package_path']
    workspace_path = current_workspace.workspace_path

    logger_manager.info(f"获取内容包遭遇组: {package_path}")

    # 验证内容包文件路径
    if not current_workspace._is_path_in_workspace(package_path):
        logger_manager.warning(f"内容包路径不在工作空间内: {package_path}")
        return jsonify(create_response(
            code=16002,
            msg="内容包路径不在工作空间内"
        )), 400

    abs_package_path = current_workspace._get_absolute_path(package_path)
    if not os.path.exists(abs_package_path):
        logger_manager.warning(f"内容包文件不存在: {package_path}")
        return jsonify(create_response(
            code=16003,
            msg="内容包文件不存在"
        )), 404

    try:
        # 读取内容包文件
        with open(abs_package_path, 'r', encoding='utf-8') as f:
            package_data = json.load(f)

        # 创建内容包管理器
        from bin.content_package_manager import ContentPackageManager
        package_manager = ContentPackageManager(package_data, current_workspace)

        # 获取遭遇组
        encounter_groups = package_manager.get_encounter_groups_from_package()

        logger_manager.info(f"内容包 {package_path} 找到 {len(encounter_groups)} 个遭遇组")

        return jsonify(create_response(
            msg="获取内容包遭遇组成功",
            data={
                "workspace_path": workspace_path,
                "package_path": package_path,
                "encounter_groups_count": len(encounter_groups),
                "encounter_groups": encounter_groups,
                "logs": package_manager.logs.copy()
            }
        ))

    except Exception as e:
        logger_manager.exception(f"获取内容包遭遇组失败: {e}")
        return jsonify(create_response(
            code=16004,
            msg=f"获取遭遇组失败: {type(e).__name__}: {str(e)}"
        )), 500


@app.route('/api/content-package/all-encounter-groups', methods=['GET'])
@handle_api_error
def get_all_content_package_encounter_groups():
    """获取工作空间中所有内容包的遭遇组图片"""
    error_response = check_workspace()
    if error_response:
        return error_response

    workspace_path = current_workspace.workspace_path
    logger_manager.info(f"获取工作空间中所有内容包的遭遇组: {workspace_path}")

    try:
        # 查找所有.pack文件
        content_packages = []
        for root, dirs, files in os.walk(workspace_path):
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ('node_modules', 'mod_packs')]
            for file in files:
                if file.endswith('.pack'):
                    full_path = os.path.join(root, file)
                    try:
                        with open(full_path, 'rb') as fh:
                            if fh.read(8) == b'ARKPACK\x01':
                                continue
                    except OSError:
                        continue
                    relative_path = os.path.relpath(full_path, workspace_path)
                    content_packages.append(relative_path)

        if not content_packages:
            logger_manager.warning("未找到任何内容包文件")
            return jsonify(create_response(
                code=16005,
                msg="未找到任何内容包文件"
            )), 404

        logger_manager.info(f"找到 {len(content_packages)} 个内容包文件")

        # 合并所有遭遇组
        all_encounter_groups = {}
        package_results = []

        for pack_file in content_packages:
            try:
                # 读取内容包文件
                pack_path = current_workspace._get_absolute_path(pack_file)
                with open(pack_path, 'r', encoding='utf-8') as f:
                    package_data = json.load(f)

                # 创建内容包管理器
                from bin.content_package_manager import ContentPackageManager
                package_manager = ContentPackageManager(package_data, current_workspace)

                # 获取遭遇组
                encounter_groups = package_manager.get_encounter_groups_from_package()

                # 合并到总结果中（去重）
                for group in encounter_groups:
                    group_name = group['name']
                    if group_name not in all_encounter_groups:
                        all_encounter_groups[group_name] = group

                package_results.append({
                    "package": pack_file,
                    "encounter_groups_count": len(encounter_groups),
                    "logs": package_manager.logs.copy()
                })

                logger_manager.info(f"内容包 {pack_file} 找到 {len(encounter_groups)} 个遭遇组")

            except Exception as e:
                logger_manager.error(f"处理内容包 {pack_file} 时出错: {e}")
                package_results.append({
                    "package": pack_file,
                    "encounter_groups_count": 0,
                    "error": str(e)
                })
                continue

        # 转换为列表
        result_encounter_groups = list(all_encounter_groups.values())

        logger_manager.info(f"总共获取到 {len(result_encounter_groups)} 个唯一遭遇组")

        return jsonify(create_response(
            msg="获取所有内容包遭遇组成功",
            data={
                "workspace_path": workspace_path,
                "total_encounter_groups": len(result_encounter_groups),
                "encounter_groups": result_encounter_groups,
                "package_results": package_results,
                "packages_processed": len(content_packages)
            }
        ))

    except Exception as e:
        logger_manager.exception(f"获取所有内容包遭遇组失败: {e}")
        return jsonify(create_response(
            code=16006,
            msg=f"获取遭遇组失败: {type(e).__name__}: {str(e)}"
        )), 500


# ================= 牌库导出相关接口 =================

@app.route('/api/export-deck-image', methods=['POST'])
@handle_api_error
def export_deck_image():
    """导出牌库图片"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'deck_name' not in data:
        return jsonify(create_response(
            code=8001,
            msg="请提供牌库名称"
        )), 400

    deck_name = data['deck_name']
    export_format = data.get('format', 'PNG').upper()
    quality = data.get('quality', 95)

    logger_manager.info(f"导出牌库图片: {deck_name}, 格式: {export_format}, 质量: {quality}")

    if export_format not in ['JPG', 'PNG']:
        return jsonify(create_response(
            code=8002,
            msg="导出格式只支持JPG和PNG"
        )), 400

    if not (1 <= quality <= 100):
        return jsonify(create_response(
            code=8003,
            msg="图片质量必须在1-100之间"
        )), 400

    # 导出牌库图片
    success = current_workspace.export_deck_image(deck_name, export_format, quality)

    if success:
        logger_manager.info(f"牌库图片导出成功: {deck_name}")
        return jsonify(create_response(msg="牌库图片导出成功"))
    else:
        logger_manager.error(f"牌库图片导出失败: {deck_name}")
        return jsonify(create_response(
            code=8004,
            msg="牌库图片导出失败"
        )), 500


@app.route('/api/export-deck-pdf', methods=['POST'])
@handle_api_error
def export_deck_pdf():
    """导出牌库PDF"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'deck_name' not in data:
        return jsonify(create_response(
            code=8006,
            msg="请提供牌库名称"
        )), 400

    deck_name = data['deck_name']
    pdf_filename = data.get('pdf_filename', None)

    logger_manager.info(f"导出牌库PDF: {deck_name}")

    # 导出牌库PDF
    success = current_workspace.export_deck_pdf(deck_name, pdf_filename)

    if success:
        # 构建返回的文件路径信息
        deck_base_name = os.path.splitext(deck_name)[0]
        final_pdf_filename = pdf_filename or f"{deck_base_name}.pdf"

        logger_manager.info(f"牌库PDF导出成功: {final_pdf_filename}")
        return jsonify(create_response(
            msg="牌库PDF导出成功",
            data={
                "pdf_filename": final_pdf_filename,
                "deck_name": deck_name
            }
        ))
    else:
        logger_manager.error(f"牌库PDF导出失败: {deck_name}")
        return jsonify(create_response(
            code=8007,
            msg="牌库PDF导出失败"
        )), 500


@app.route('/api/open-directory', methods=['POST'])
@handle_api_error
def open_directory():
    """打开指定目录"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'directory_path' not in data:
        return jsonify(create_response(
            code=9001,
            msg="请提供目录路径"
        )), 400

    directory_path = data['directory_path']
    logger_manager.info(f"打开目录: {directory_path}")

    # 打开目录
    success = current_workspace.open_directory_in_explorer(directory_path)

    if success:
        logger_manager.info(f"目录已在资源管理器中打开: {directory_path}")
        return jsonify(create_response(msg="目录已在资源管理器中打开"))
    else:
        logger_manager.warning(f"打开目录失败: {directory_path}")
        return jsonify(create_response(
            code=9002,
            msg="打开目录失败，目录可能不存在"
        )), 400


# ================= GitHub图床相关接口 =================

@app.route('/api/github/login', methods=['POST'])
@handle_api_error
def github_login():
    """GitHub登录"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'token' not in data:
        return jsonify(create_response(
            code=10001,
            msg="请提供GitHub Token"
        )), 400

    token = data['token']
    logger_manager.info("GitHub登录请求")

    # 创建新的GitHub图床实例
    temp_github_host = GitHubImageHost()

    # 尝试登录
    if not temp_github_host.login(token):
        logger_manager.error(f"GitHub登录失败: {temp_github_host.get_last_error()}")
        return jsonify(create_response(
            code=10002,
            msg=temp_github_host.get_last_error()
        )), 400

    # 只有登录成功后才赋值给全局变量（新登录替换旧登录）
    global github_image_host
    github_image_host = temp_github_host

    logger_manager.info(f"GitHub登录成功: {github_image_host.username}")
    return jsonify(create_response(
        msg="GitHub登录成功",
        data={
            "username": github_image_host.username
        }
    ))


@app.route('/api/github/logout', methods=['POST'])
@handle_api_error
def github_logout():
    """GitHub登出"""
    global github_image_host
    github_image_host = None
    logger_manager.info("GitHub登出成功")
    return jsonify(create_response(msg="GitHub登出成功"))


@app.route('/api/github/repositories', methods=['GET'])
@handle_api_error
def get_github_repositories():
    """获取GitHub仓库列表"""
    error_response = check_workspace()
    if error_response:
        return error_response

    logger_manager.debug("获取GitHub仓库列表")

    # 获取或创建GitHub实例（如果全局变量为空会自动静默登录）
    github_host, error_msg = get_or_create_github_host()
    if not github_host:
        logger_manager.warning(f"GitHub未登录: {error_msg}")
        return jsonify(create_response(
            code=10004,
            msg=error_msg
        )), 400

    # 获取仓库列表
    repositories, error_msg = github_host.list_repositories()
    if error_msg:
        logger_manager.error(f"获取仓库列表失败: {error_msg}")
        return jsonify(create_response(
            code=10005,
            msg=error_msg
        )), 500

    logger_manager.debug(f"获取到 {len(repositories)} 个仓库")
    return jsonify(create_response(
        msg="获取仓库列表成功",
        data={"repositories": repositories}
    ))


@app.route('/api/github/upload', methods=['POST'])
@handle_api_error
def github_upload_image():
    """上传图片到GitHub"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'image_path' not in data:
        return jsonify(create_response(
            code=10007,
            msg="请提供图片路径"
        )), 400

    image_path = data['image_path']
    logger_manager.info(f"上传图片到GitHub: {image_path}")

    # 获取或创建GitHub实例（如果全局变量为空会自动静默登录）
    github_host, error_msg = get_or_create_github_host()
    if not github_host:
        logger_manager.warning(f"GitHub未登录: {error_msg}")
        return jsonify(create_response(
            code=10008,
            msg=error_msg
        )), 400

    # 获取配置
    config = current_workspace.get_config()
    repo_name = config.get("github_repo", "")
    branch = config.get("github_branch", "main")
    folder = config.get("github_folder", "images")

    if not repo_name:
        logger_manager.warning("GitHub仓库未配置")
        return jsonify(create_response(
            code=10009,
            msg="请先在配置中设置GitHub仓库"
        )), 400

    # 转换为绝对路径
    if not current_workspace._is_path_in_workspace(image_path):
        logger_manager.warning(f"图片路径无效: {image_path}")
        return jsonify(create_response(
            code=10010,
            msg="图片路径无效"
        )), 400

    abs_image_path = current_workspace._get_absolute_path(image_path)

    # 上传图片
    download_url, error_msg = github_host.upload_image(
        image_path=abs_image_path,
        repo_name=repo_name,
        branch=branch,
        folder=folder
    )

    if error_msg:
        logger_manager.error(f"上传图片失败: {error_msg}")
        return jsonify(create_response(
            code=10011,
            msg=error_msg
        )), 500

    logger_manager.info(f"图片上传成功: {download_url}")
    return jsonify(create_response(
        msg="图片上传成功",
        data={
            "url": download_url,
            "repo": repo_name,
            "branch": branch,
            "folder": folder
        }
    ))


@app.route('/api/github/status', methods=['GET'])
@handle_api_error
def get_github_status():
    """获取GitHub状态"""
    error_response = check_workspace()
    if error_response:
        return error_response

    status = {
        "is_logged_in": False,
        "username": None,
        "has_config": False,
        "last_error": ""
    }

    # 检查配置
    config = current_workspace.get_config()
    if config.get("github_token") and config.get("github_repo"):
        status["has_config"] = True

    # 检查登录状态
    global github_image_host
    if github_image_host and github_image_host.is_authenticated:
        github_status = github_image_host.get_status()
        status["is_logged_in"] = github_status["is_authenticated"]
        status["username"] = github_status["username"]
        status["last_error"] = github_status["last_error"]

    logger_manager.debug(f"GitHub状态: {status}")
    return jsonify(create_response(
        msg="获取GitHub状态成功",
        data={"status": status}
    ))


# ================= TTS导出相关接口 =================

@app.route('/api/export-tts', methods=['POST'])
@handle_api_error
def export_tts():
    """导出TTS物品"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'deck_name' not in data or 'face_url' not in data or 'back_url' not in data:
        return jsonify(create_response(
            code=11001,
            msg="请提供牌库名称、正面URL和背面URL"
        )), 400

    deck_name = data['deck_name']
    face_url = data['face_url']
    back_url = data['back_url']

    logger_manager.info(f"导出TTS物品: {deck_name}")

    # 验证URL格式（简单验证）
    if not (face_url.startswith('http://') or face_url.startswith('https://')):
        return jsonify(create_response(
            code=11002,
            msg="正面URL格式无效"
        )), 400

    if not (back_url.startswith('http://') or back_url.startswith('https://')):
        return jsonify(create_response(
            code=11003,
            msg="背面URL格式无效"
        )), 400

    # 导出TTS物品
    success = current_workspace.export_deck_to_tts(deck_name, face_url, back_url)

    if success:
        logger_manager.info(f"TTS物品导出成功: {deck_name}")
        return jsonify(create_response(msg="TTS物品导出成功"))
    else:
        logger_manager.error(f"TTS物品导出失败: {deck_name}")
        return jsonify(create_response(
            code=11004,
            msg="TTS物品导出失败"
        )), 500

    
@app.route('/api/tts/generate', methods=['POST'])
@handle_api_error
def generate_tts_scripts():
    """根据 card_data 生成 GMNotes 与 LuaScript（后端权威生成）"""
    data = request.get_json() or {}
    card_data = data.get('card_data')
    if not isinstance(card_data, dict):
        return jsonify(create_response(
            code=11010,
            msg="请求体缺少 card_data 或格式错误"
        )), 400

    # 需要工作空间用于解析签名卡路径
    if current_workspace is None:
        return jsonify(create_response(
            code=3001,
            msg="请先选择或打开工作目录"
        )), 400

    generator = TtsScriptGenerator(workspace_manager=current_workspace)
    result = generator.generate(card_data)
    return jsonify(create_response(
        msg="TTS脚本生成成功",
        data=result
    ))


@app.route('/api/content-package/export-tts', methods=['POST'])
@handle_api_error
def export_content_package_to_tts():
    """导出内容包到TTS物品"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'package_path' not in data:
        return jsonify(create_response(
            code=14001,
            msg="请提供内容包文件路径"
        )), 400

    package_path = data['package_path']
    logger_manager.info(f"导出内容包到TTS: {package_path}")

    # 调用工作空间的导出方法
    result = current_workspace.export_content_package_to_tts(package_path)

    if result.get("success"):
        logger_manager.info(f"内容包导出TTS成功: {package_path}")
        return jsonify(create_response(
            msg="内容包导出TTS物品成功",
            data={
                "logs": result.get("logs", []),
                "copies": result["copies"],
                "tts_path": result.get("tts_path"),
                "local_path": result.get("local_path")
            }
        ))
    else:
        logger_manager.error(f"内容包导出TTS失败: {result.get('error', 'Unknown error')}")
        return jsonify(create_response(
            code=14002,
            msg=result.get("error", "内容包导出TTS物品失败"),
            data={"logs": result.get("logs", [])}
        )), 422


@app.route('/api/content-package/export-arkhamdb', methods=['POST'])
@handle_api_error
def export_content_package_to_arkhamdb():
    """导出内容包到ArkhamDB格式"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'package_path' not in data:
        return jsonify(create_response(
            code=14003,
            msg="请提供内容包文件路径"
        )), 400

    package_path = data['package_path']
    output_path = data.get('output_path')  # 可选的输出路径

    logger_manager.info(f"导出内容包到ArkhamDB: {package_path}")

    # 调用工作空间的导出方法
    result = current_workspace.export_content_package_to_arkhamdb(package_path, output_path)

    if result.get("success"):
        logger_manager.info(f"内容包导出ArkhamDB成功: {package_path}")
        return jsonify(create_response(
            msg="内容包导出ArkhamDB格式成功",
            data={
                "arkhamdb_data": result.get("arkhamdb_data"),
                "output_path": result.get("output_path"),
                "logs": result.get("logs", [])
            }
        ))
    else:
        logger_manager.error(f"内容包导出ArkhamDB失败: {result.get('error', 'Unknown error')}")
        return jsonify(create_response(
            code=14004,
            msg=result.get("error", "内容包导出ArkhamDB格式失败"),
            data={"logs": result.get("logs", [])}
        )), 422


@app.route('/api/workspace/repair-paths', methods=['POST'])
@handle_api_error
def repair_workspace_paths():
    """扫描工作区，把 .card 里失效的路径引用按同名文件重新定位

    用于在工作区外（资源管理器）挪动/重命名文件之后。
    """
    error_response = check_workspace()
    if error_response:
        return error_response

    result = current_workspace.repair_workspace_path_refs()
    return jsonify(create_response(
        msg=result.get("logs", ["完成"])[0] if result.get("logs") else "完成",
        data={
            "fixed_files": result.get("fixed_files", 0),
            "fixed_refs": result.get("fixed_refs", 0),
            "unresolved": result.get("unresolved", []),
            "logs": result.get("logs", []),
        }
    ))


@app.route('/api/content-package/export-arkhambuild', methods=['POST'])
@handle_api_error
def export_content_package_to_arkhambuild():
    """导出内容包到 arkham.build 自定义内容 JSON 格式"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'package_path' not in data:
        return jsonify(create_response(
            code=14003,
            msg="请提供内容包文件路径"
        )), 400

    package_path = data['package_path']
    output_path = data.get('output_path')  # 可选的输出路径
    # 只导出 JSON（不导出卡图）：前端勾选「只导出 JSON」时为 False
    export_avif = data.get('export_avif', True)

    logger_manager.info(f"导出内容包到arkham.build: {package_path} (export_avif={export_avif})")

    # 调用工作空间的导出方法
    result = current_workspace.export_content_package_to_arkhambuild(
        package_path, output_path, export_avif=bool(export_avif))

    if result.get("success"):
        logger_manager.info(f"内容包导出arkham.build成功: {package_path}")
        return jsonify(create_response(
            msg="内容包导出arkham.build自定义内容成功",
            data={
                "arkhamdb_data": result.get("arkhamdb_data"),
                "output_path": result.get("output_path"),
                "avif_files": result.get("avif_files", []),
                "json_stats": result.get("json_stats"),
                "image_stats": result.get("avif"),
                "failed_cards": result.get("failed_cards", []),
                "logs": result.get("logs", [])
            }
        ))
    else:
        logger_manager.error(f"内容包导出arkham.build失败: {result.get('error', 'Unknown error')}")
        return jsonify(create_response(
            code=14004,
            msg=result.get("error", "内容包导出arkham.build自定义内容失败"),
            data={"logs": result.get("logs", [])}
        )), 422


@app.route('/api/content-package/export-avif', methods=['POST'])
@handle_api_error
def export_content_package_avif():
    """按 slug 增量导出内容包卡图为 AVIF（供 ArkhamHorror 卡图服务使用）"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'package_path' not in data:
        return jsonify(create_response(
            code=14003,
            msg="请提供内容包文件路径"
        )), 400

    package_path = data['package_path']
    output_dir = data.get('output_dir', 'avif_cards')

    logger_manager.info(f"导出内容包AVIF: {package_path} -> {output_dir}")

    result = current_workspace.export_content_package_avif(package_path, output_dir)

    if result.get("success"):
        logger_manager.info(f"内容包导出AVIF成功: {package_path}")
        return jsonify(create_response(
            msg="内容包导出AVIF成功",
            data={
                "saved_files": result.get("saved_files", []),
                "output_dir": result.get("output_dir"),
                "rendered": result.get("rendered"),
                "reused": result.get("reused"),
                "logs": result.get("logs", [])
            }
        ))
    else:
        logger_manager.error(f"内容包导出AVIF失败: {result.get('error', 'Unknown error')}")
        return jsonify(create_response(
            code=14004,
            msg=result.get("error", "内容包导出AVIF失败"),
            data={"logs": result.get("logs", [])}
        )), 500


@app.route('/api/content-package/export-mod-pack', methods=['POST'])
@handle_api_error
def export_content_package_to_mod_pack():
    """一键导出内容包为 ARKPACK1 (.pack) 资源归档包与 Core 清单"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'package_path' not in data:
        return jsonify(create_response(
            code=14003,
            msg="请提供内容包文件路径"
        )), 400

    package_path = data['package_path']
    kind = data.get('kind', 'auto')
    story_kind = data.get('story_kind', 'campaign')
    version = data.get('version')
    sync_mod_assets_dir = data.get('sync_mod_assets_dir')
    mod_group = data.get('mod_group', '')

    logger_manager.info(
        f"导出 MOD 内容包 (.pack): {package_path} (kind={kind}, story_kind={story_kind}, group={mod_group})"
    )

    result = current_workspace.export_content_package_to_mod_pack(
        package_path,
        kind=kind,
        story_kind=story_kind,
        version=version,
        sync_mod_assets_dir=sync_mod_assets_dir,
        mod_group=mod_group,
    )

    if result.get("success"):
        logger_manager.info(f"MOD 内容包导出成功: {package_path}")
        return jsonify(create_response(
            msg="MOD 内容包 (.pack) 导出成功",
            data={
                "slug": result.get("slug"),
                "version": result.get("version"),
                "output_dir": result.get("output_dir"),
                "core_dir": result.get("core_dir"),
                "packs": result.get("packs", []),
                "synced_paths": result.get("synced_paths", []),
                "logs": result.get("logs", []),
            }
        ))
    else:
        logger_manager.error(f"MOD 内容包导出失败: {result.get('error', 'Unknown error')}")
        return jsonify(create_response(
            code=14004,
            msg=result.get("error", "MOD 内容包导出失败"),
            data={"logs": result.get("logs", [])}
        )), 422


@app.route('/api/content-package/packages-for-card', methods=['GET'])
@handle_api_error
def get_packages_for_card():
    """查询某张卡牌属于哪些内容包"""
    error_response = check_workspace()
    if error_response:
        return error_response

    filename = request.args.get('filename', '').strip()
    if not filename:
        return jsonify(create_response(code=14003, msg="请提供卡牌文件名")), 400

    packages = current_workspace.find_packages_for_card(filename)
    return jsonify(create_response(msg="ok", data={"packages": packages}))


@app.route('/api/content-package/regenerate-build-codes', methods=['POST'])
@handle_api_error
def regenerate_build_codes():
    """按 slug + 现有 card_number 重新生成内容包所有卡的 build_code"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'package_path' not in data:
        return jsonify(create_response(code=14003, msg="请提供内容包文件路径")), 400

    package_path = data['package_path']
    result = current_workspace.regenerate_content_package_build_codes(package_path)
    if result.get("success"):
        return jsonify(create_response(msg="build_code 已刷新", data={"logs": result.get("logs", [])}))
    else:
        return jsonify(create_response(
            code=14004,
            msg=result.get("error", "重新生成 build_code 失败"),
            data={"logs": result.get("logs", [])}
        )), 500


@app.route('/api/content-package/generate-numbering-plan', methods=['POST'])
@handle_api_error
def generate_card_numbering_plan():
    """生成卡牌编号方案"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'package_path' not in data:
        return jsonify(create_response(
            code=14006,
            msg="请提供内容包文件路径"
        )), 400

    package_path = data['package_path']
    no_encounter_position = data.get('no_encounter_position', 'before')  # 'before' 或 'after'
    start_number = data.get('start_number', 1)
    footer_copyright = data.get('footer_copyright', '')
    footer_icon_path = data.get('footer_icon_path', '')

    logger_manager.info(f"生成卡牌编号方案: {package_path}")

    content_package = _layout_manager(data)
    # 同键保留编辑器里的草稿次序。只在这次请求中应用编排，不写文件。
    draft = data.get('draft')
    if draft is not None:
        entries = content_package.entries
        filenames = [row['filename'] for row in draft]
        if len(filenames) != len(entries) or set(filenames) != set(entries):
            return jsonify(create_response(code=14007, msg="卡牌列表已变化，请重新打开编排")), 400
        content_package.content_package['cards'] = [
            {**entries[row['filename']][0], 'layout': row['layout']} for row in draft
        ]
        content_package._index_entries()

    # 调用工作空间的编号方法
    result = content_package.generate_card_numbering_plan(
        no_encounter_position,
        start_number,
        footer_copyright,
        footer_icon_path,
        sort_options=data.get('sort_options')
    )

    if result.get("success"):
        logger_manager.info(f"卡牌编号方案生成成功: {package_path}")
        return jsonify(create_response(
            msg="卡牌编号方案生成成功",
            data={
                "numbering_plan": result.get("numbering_plan"),
                "logs": result.get("logs", [])
            }
        ))
    else:
        logger_manager.error(f"卡牌编号方案生成失败: {result.get('error', 'Unknown error')}")
        return jsonify(create_response(
            code=14007,
            msg=result.get("error", "卡牌编号方案生成失败"),
            data={"logs": result.get("logs", [])}
        )), 500


@app.route('/api/content-package/apply-numbering', methods=['POST'])
@handle_api_error
def apply_card_numbering():
    """应用卡牌编号方案"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'package_path' not in data or 'numbering_plan' not in data:
        return jsonify(create_response(
            code=14008,
            msg="请提供内容包文件路径和编号方案"
        )), 400

    package_path = data['package_path']
    numbering_plan = data['numbering_plan']

    logger_manager.info(f"应用卡牌编号方案: {package_path}")

    # 获取内容包
    content_package = current_workspace.get_content_package(package_path)

    # 调用工作空间的编号应用方法
    result = content_package.apply_card_numbering(numbering_plan)

    if result.get("success"):
        logger_manager.info(f"卡牌编号应用成功: {package_path}, 更新 {result.get('updated_count')} 张卡牌")
        return jsonify(create_response(
            msg="卡牌编号应用成功",
            data={
                "updated_count": result.get("updated_count"),
                "logs": result.get("logs", [])
            }
        ))
    else:
        logger_manager.error(f"卡牌编号应用失败: {result.get('error', 'Unknown error')}")
        return jsonify(create_response(
            code=14009,
            msg=result.get("error", "卡牌编号应用失败"),
            data={"logs": result.get("logs", [])}
        )), 500


@app.route('/api/content-package/export-pnp', methods=['POST'])
@handle_api_error
def export_content_package_to_pnp():
    """导出内容包为PNP PDF"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'package_path' not in data or 'export_params' not in data:
        return jsonify(create_response(
            code=14010,
            msg="请提供内容包文件路径和导出参数"
        )), 400

    package_path = data['package_path']
    export_params = data['export_params']
    output_filename = data.get('output_filename', 'pnp_export.pdf')
    mode = data.get('mode', 'single_card')  # 'single_card' 或 'print_sheet'
    paper_size = data.get('paper_size', 'A4')  # 'A4', 'A3', 'Letter'

    # 生成任务ID
    import uuid
    task_id = str(uuid.uuid4())

    # 初始化日志缓存
    with pnp_export_logs_lock:
        pnp_export_logs[task_id] = {
            'logs': [],
            'status': 'running',
            'result': None
        }

    logger_manager.info(f"导出内容包为PNP PDF: {package_path}, 模式: {mode}, 任务ID: {task_id}")

    # 定义异步执行的导出任务
    def export_task():
        try:
            # 获取内容包
            content_package = current_workspace.get_content_package(package_path)

            # 定义日志回调函数
            def log_callback(message: str):
                with pnp_export_logs_lock:
                    if task_id in pnp_export_logs:
                        pnp_export_logs[task_id]['logs'].append(message)

            # 调用导出方法（传入task_id和log_callback用于实时日志更新）
            result = content_package.export_to_pnp(
                export_params=export_params,
                output_filename=output_filename,
                mode=mode,
                paper_size=paper_size,
                task_id=task_id,
                log_callback=log_callback
            )

            # 更新最终状态
            with pnp_export_logs_lock:
                if task_id in pnp_export_logs:
                    pnp_export_logs[task_id]['status'] = 'completed' if result.get("success") else 'failed'
                    pnp_export_logs[task_id]['result'] = result

            if result.get("success"):
                logger_manager.info(f"内容包PNP PDF导出成功: {package_path}")
            else:
                logger_manager.error(f"内容包PNP PDF导出失败: {result.get('error', 'Unknown error')}")

        except Exception as e:
            logger_manager.error(f"导出任务执行失败: {e}")
            import traceback
            traceback.print_exc()
            with pnp_export_logs_lock:
                if task_id in pnp_export_logs:
                    pnp_export_logs[task_id]['status'] = 'failed'
                    pnp_export_logs[task_id]['logs'].append(f"❌ 导出失败: {str(e)}")
                    pnp_export_logs[task_id]['result'] = {
                        'success': False,
                        'error': str(e),
                        'logs': pnp_export_logs[task_id]['logs']
                    }

    # 在新线程中启动导出任务
    import threading
    export_thread = threading.Thread(target=export_task)
    export_thread.daemon = True
    export_thread.start()

    # 立即返回task_id，不等待导出完成
    return jsonify(create_response(
        msg="PNP导出任务已启动",
        data={
            "task_id": task_id,
            "status": "running"
        }
    ))


@app.route('/api/content-package/export-pnp/logs/<task_id>', methods=['GET'])
@handle_api_error
def get_pnp_export_logs(task_id):
    """获取PNP导出任务的实时日志"""
    with pnp_export_logs_lock:
        if task_id not in pnp_export_logs:
            return jsonify(create_response(
                code=14012,
                msg="任务ID不存在"
            )), 404

        task_data = pnp_export_logs[task_id]

        # 返回日志和状态
        return jsonify(create_response(
            msg="获取日志成功",
            data={
                "logs": task_data['logs'],
                "status": task_data['status'],
                "result": task_data['result']
            }
        ))


# ================= ArkhamDB导入相关接口 =================

@app.route('/api/arkhamdb/import', methods=['POST'])
@handle_api_error
def import_arkhamdb():
    """导入ArkhamDB内容包"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'content_pack' not in data:
        return jsonify(create_response(
            code=15001,
            msg="请提供ArkhamDB内容包数据"
        )), 400

    content_pack = data['content_pack']

    logger_manager.info("开始导入ArkhamDB内容包")

    work_dir = current_workspace.workspace_path

    try:
        # 导入ArkhamCardBuilder
        from ArkhamCardBuilder import ArkhamCardBuilder

        # 创建构建器实例
        builder = ArkhamCardBuilder(content_pack, work_dir)

        # 保存构建器实例以供后续获取日志
        arkham_builder['build'] = builder

        # 处理内容包
        saved_count, cards, is_valid, errors = builder.process_content_pack()

        if not is_valid:
            logger_manager.error(f"ArkhamDB内容包验证失败: {errors}")
            return jsonify(create_response(
                code=15002,
                msg=f"内容包验证失败: {'; '.join(errors)}",
                data={
                    "errors": errors,
                    "validation_failed": True
                }
            )), 400

        logger_manager.info(f"ArkhamDB内容包导入成功: 保存{saved_count}张卡牌工作空间目录。")

        return jsonify(create_response(
            msg="ArkhamDB内容包导入成功",
            data={
                "saved_count": saved_count,
                "total_cards": len(cards),
                "work_dir_name": '',
                "work_dir": '',
                "language": builder.language,
                "sample_cards": [
                    {
                        "name": card.get('name', 'Unknown'),
                        "type": card.get('type', 'Unknown'),
                        "code": card.get('code', ''),
                        "position": card.get('position', 0)
                    }
                    for card in cards[:5]  # 显示前5张卡牌作为示例
                ] if cards else []
            }
        ))

    except ImportError as e:
        logger_manager.error(f"导入ArkhamCardBuilder模块失败: {str(e)}")
        return jsonify(create_response(
            code=15003,
            msg=f"导入模块失败: {str(e)}"
        )), 500
    except Exception as e:
        logger_manager.exception("导入ArkhamDB内容包时发生未知错误")
        return jsonify(create_response(
            code=15004,
            msg=f"导入失败: {type(e).__name__}: {str(e)}"
        )), 500


@app.route('/api/arkhamdb/logs', methods=['GET'])
@handle_api_error
def get_arkhamdb_logs():
    """获取ArkhamDB导入的日志信息"""
    error_response = check_workspace()
    if error_response:
        return error_response

    if not arkham_builder.get('build'):
        return jsonify(create_response(
            code=15005,
            msg="当前工作区没有ArkhamDB导入记录"
        )), 404

    try:
        builder = arkham_builder.get('build')
        logs = builder.get_logs()

        logger_manager.debug("获取ArkhamDB导入日志")

        return jsonify(create_response(
            msg="获取日志成功",
            data={
                "logs": logs,
                "log_length": len(logs) if logs else 0,
                "has_logs": bool(logs and logs.strip())
            }
        ))

    except Exception as e:
        logger_manager.exception("获取ArkhamDB日志时发生错误")
        return jsonify(create_response(
            code=15006,
            msg=f"获取日志失败: {type(e).__name__}: {str(e)}"
        )), 500


@app.route('/api/arkhamdb/validate', methods=['POST'])
@handle_api_error
def validate_arkhamdb():
    """验证ArkhamDB内容包结构（不进行实际导入）"""
    data = request.get_json()
    if not data or 'content_pack' not in data:
        return jsonify(create_response(
            code=15007,
            msg="请提供ArkhamDB内容包数据"
        )), 400

    content_pack = data['content_pack']

    logger_manager.info("开始验证ArkhamDB内容包结构")

    try:
        # 导入ArkhamCardBuilder
        from ArkhamCardBuilder import ArkhamCardBuilder

        # 创建临时构建器实例（仅用于验证）
        temp_builder = ArkhamCardBuilder(content_pack, os.path.join(os.getcwd(), 'temp_validation'))

        # 验证内容包结构
        is_valid, errors = temp_builder.validate_content_pack_structure()

        if is_valid:
            # 统计信息
            cards = content_pack.get('data', {}).get('cards', [])
            packs = content_pack.get('data', {}).get('packs', [])
            meta = content_pack.get('meta', {})

            logger_manager.info(f"ArkhamDB内容包验证成功: {len(cards)}张卡牌, {len(packs)}个包")

            return jsonify(create_response(
                msg="内容包验证通过",
                data={
                    "is_valid": True,
                    "errors": [],
                    "statistics": {
                        "cards_count": len(cards),
                        "packs_count": len(packs),
                        "language": meta.get('language', 'en'),
                        "name": meta.get('name', 'Unknown'),
                        "version": meta.get('version', 'Unknown')
                    }
                }
            ))
        else:
            logger_manager.warning(f"ArkhamDB内容包验证失败: {errors}")

            return jsonify(create_response(
                code=15008,
                msg=f"内容包验证失败: {'; '.join(errors)}",
                data={
                    "is_valid": False,
                    "errors": errors,
                    "statistics": None
                }
            )), 400

    except ImportError as e:
        logger_manager.error(f"导入ArkhamCardBuilder模块失败: {str(e)}")
        return jsonify(create_response(
            code=15009,
            msg=f"导入模块失败: {str(e)}"
        )), 500
    except Exception as e:
        logger_manager.exception("验证ArkhamDB内容包时发生未知错误")
        return jsonify(create_response(
            code=15010,
            msg=f"验证失败: {type(e).__name__}: {str(e)}"
        )), 500


# ================= 卡牌导出相关接口 =================

@app.route('/api/export-card', methods=['POST'])
@handle_api_error
def export_card():
    """导出卡牌"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'card_path' not in data or 'export_filename' not in data or 'export_params' not in data:
        return jsonify(create_response(
            code=12001,
            msg="请提供卡牌路径、导出文件名和导出参数"
        )), 400

    card_path = data['card_path']
    export_filename = data['export_filename']
    export_params = data['export_params']

    logger_manager.info(f"导出卡牌: {card_path} -> {export_filename}")

    # 导出卡牌
    success = current_workspace.export_card_with_params(
        card_path, export_filename, export_params
    )

    if success:
        logger_manager.info(f"卡牌导出成功: {export_filename}")
        return jsonify(create_response(msg="卡牌导出成功"))
    else:
        logger_manager.error(f"卡牌导出失败: {export_filename}")
        return jsonify(create_response(
            code=12002,
            msg="卡牌导出失败"
        )), 500


# ================= 图床上传相关接口 =================

@app.route('/api/image-host/upload', methods=['POST'])
@handle_api_error
def upload_to_image_host():
    """上传图片到图床"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'image_path' not in data or 'host_type' not in data:
        return jsonify(create_response(
            code=13001,
            msg="请提供图片路径和图床类型"
        )), 400

    image_path = data['image_path']
    host_type = data['host_type']
    online_name = data.get('online_name')

    logger_manager.info(f"上传图片到图床: {image_path}, 类型: {host_type}")

    # 验证图床类型
    if host_type not in ['cloudinary', 'imgbb', 'steam']:
        return jsonify(create_response(
            code=13002,
            msg="图床类型只支持 cloudinary、imgbb 和 steam"
        )), 400

    # 获取配置
    config = current_workspace.get_config()

    # 根据图床类型验证配置
    if host_type == 'cloudinary':
        required_fields = ['cloud_name', 'api_key', 'api_secret']
        missing_fields = [field for field in required_fields if not config.get(field)]
        if missing_fields:
            logger_manager.warning(f"Cloudinary配置缺失: {missing_fields}")
            return jsonify(create_response(
                code=13003,
                msg=f"Cloudinary配置缺失: {', '.join(missing_fields)}"
            )), 400
    elif host_type == 'imgbb':
        if not config.get('imgbb_api_key'):
            logger_manager.warning("ImgBB API Key 未配置")
            return jsonify(create_response(
                code=13004,
                msg="ImgBB API Key 未配置"
            )), 400

    # 验证图片路径
    if not current_workspace._is_path_in_workspace(image_path):
        logger_manager.warning(f"图片路径无效: {image_path}")
        return jsonify(create_response(
            code=13005,
            msg="图片路径无效"
        )), 400

    abs_image_path = current_workspace._get_absolute_path(image_path)

    if not os.path.exists(abs_image_path):
        logger_manager.warning(f"图片文件不存在: {abs_image_path}")
        return jsonify(create_response(
            code=13006,
            msg="图片文件不存在"
        )), 404

    # 准备图床配置
    host_config = config.copy()
    host_config['image_host'] = host_type
    if host_type == 'steam':
        host_config = build_steam_host_config(host_config)

    # 创建图床上传器
    uploader = create_uploader(host_config)

    # 生成在线文件名
    if not online_name:
        online_name = os.path.splitext(os.path.basename(abs_image_path))[0]

    # 上传图片
    upload_url = uploader.upload_file(online_name, abs_image_path)

    if upload_url:
        logger_manager.info(f"图片上传成功: {upload_url}")
        return jsonify(create_response(
            msg="图片上传成功",
            data={
                "url": upload_url,
                "host_type": host_type,
                "online_name": online_name
            }
        ))
    else:
        logger_manager.error(f"图片上传失败: {image_path}")
        return jsonify(create_response(
            code=13007,
            msg="图片上传失败"
        )), 500


@app.route('/api/image-host/check', methods=['POST'])
@handle_api_error
def check_image_exists():
    """检查图片是否已存在于图床"""
    error_response = check_workspace()
    if error_response:
        return error_response

    data = request.get_json()
    if not data or 'online_name' not in data or 'host_type' not in data:
        return jsonify(create_response(
            code=13009,
            msg="请提供在线文件名和图床类型"
        )), 400

    online_name = data['online_name']
    host_type = data['host_type']

    logger_manager.debug(f"检查图片是否存在: {online_name}, 类型: {host_type}")

    # 验证图床类型
    if host_type not in ['cloudinary', 'imgbb', 'steam']:
        return jsonify(create_response(
            code=13010,
            msg="图床类型只支持 cloudinary、imgbb 和 steam"
        )), 400

    # 获取配置
    config = current_workspace.get_config()

    # 根据图床类型验证配置
    if host_type == 'cloudinary':
        required_fields = ['cloud_name', 'api_key', 'api_secret']
        missing_fields = [field for field in required_fields if not config.get(field)]
        if missing_fields:
            return jsonify(create_response(
                code=13011,
                msg=f"Cloudinary配置缺失: {', '.join(missing_fields)}"
            )), 400
    elif host_type == 'imgbb':
        if not config.get('imgbb_api_key'):
            return jsonify(create_response(
                code=13012,
                msg="ImgBB API Key 未配置"
            )), 400

    # 准备图床配置
    host_config = config.copy()
    host_config['image_host'] = host_type
    if host_type == 'steam':
        host_config = build_steam_host_config(host_config)
        if isinstance(online_name, str):
            candidate_path = online_name
            if current_workspace._is_path_in_workspace(candidate_path):
                host_config['image_path_for_check'] = current_workspace._get_absolute_path(candidate_path)
            elif os.path.isabs(candidate_path) and current_workspace._is_path_in_workspace(candidate_path):
                host_config['image_path_for_check'] = candidate_path

    # 创建图床上传器
    uploader = create_uploader(host_config)

    # 检查文件是否存在
    existing_url = uploader.check_file_exists(online_name)

    logger_manager.debug(f"图片存在检查结果: {existing_url is not None}")
    return jsonify(create_response(
        msg="检查完成",
        data={
            "exists": existing_url is not None,
            "url": existing_url,
            "host_type": host_type,
            "online_name": online_name
        }
    ))


@app.route('/api/image-host/steam/<path:relative_path>', methods=['GET'])
@handle_api_error
def serve_steam_cloud_image(relative_path: str):
    """通过当前本地服务提供导出图片，供 TTS 加载后再上传到 Steam 云。"""
    error_response = check_workspace()
    if error_response:
        return error_response

    if not is_allowed_steam_export_path(relative_path):
        return jsonify(create_response(
            code=13013,
            msg="Steam 云路径无效"
        )), 400

    if not current_workspace._is_path_in_workspace(relative_path):
        return jsonify(create_response(
            code=13014,
            msg="Steam 云路径不在工作区内"
        )), 403

    abs_path = current_workspace._get_absolute_path(relative_path)
    if not os.path.exists(abs_path):
        return jsonify(create_response(
            code=13015,
            msg="Steam 云图片不存在"
        )), 404

    directory = os.path.dirname(abs_path)
    filename = os.path.basename(abs_path)
    return send_from_directory(directory, filename)


# ================= 静态文件服务 =================

@app.route('/')
def index():
    """服务Vue应用的入口文件"""
    return send_from_directory(app.static_folder, 'index.html')


@app.route('/<path:path>')
def serve_static_files(path):
    """服务Vue应用的静态文件（兼容旧浏览器）"""
    try:
        # 构建完整的文件路径
        file_path = os.path.join(app.static_folder, path)

        # 检查文件是否存在
        if not os.path.exists(file_path):
            # 对于 Vue Router 的 history 模式，返回 index.html
            return send_from_directory(app.static_folder, 'index.html', mimetype='text/html')

        # 获取文件扩展名
        _, ext = os.path.splitext(path)
        ext = ext.lower()

        # 定义 MIME 类型映射表（优先级高于 mimetypes.guess_type）
        mime_map = {
            '.js': 'application/javascript',
            '.mjs': 'application/javascript',
            '.css': 'text/css',
            '.html': 'text/html',
            '.json': 'application/json',
            '.svg': 'image/svg+xml',
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.ico': 'image/x-icon',
            '.woff': 'font/woff',
            '.woff2': 'font/woff2',
            '.ttf': 'font/ttf',
            '.otf': 'font/otf',
            '.eot': 'application/vnd.ms-fontobject',
            '.map': 'application/json',  # Source maps
        }

        # 优先使用映射表，否则使用 mimetypes.guess_type
        mimetype = mime_map.get(ext) or mimetypes.guess_type(path)[0] or 'application/octet-stream'

        # 发送文件并设置正确的 MIME 类型
        response = send_from_directory(app.static_folder, path)
        response.headers['Content-Type'] = mimetype

        # 为 JavaScript 模块添加额外的头部（提升兼容性）
        if ext in ['.js', '.mjs']:
            response.headers['X-Content-Type-Options'] = 'nosniff'

        return response

    except Exception as e:
        logger_manager.exception(f"服务静态文件失败: {path}")
        # 出错时返回 index.html
        return send_from_directory(app.static_folder, 'index.html', mimetype='text/html')


# ================= 全局错误处理 =================

@app.errorhandler(404)
def not_found(error):
    logger_manager.warning(f"404错误: {request.url}")
    return jsonify(create_response(
        code=9001,
        msg="接口不存在"
    )), 404


@app.errorhandler(405)
def method_not_allowed(error):
    logger_manager.warning(f"405错误: {request.method} {request.url}")
    return jsonify(create_response(
        code=9002,
        msg="请求方法不支持"
    )), 405


@app.errorhandler(500)
def internal_error(error):
    logger_manager.exception("500错误: 服务器内部错误")
    return jsonify(create_response(
        code=9003,
        msg=f"服务器内部错误: {type(error).__name__}: {str(error)}"
    )), 500


# ================= 主程序入口 =================

def init_workspace_from_env():
    """容器化部署：根据 ARKHAM_WORKSPACE 环境变量自动打开工作区。"""
    global current_workspace

    directory = os.environ.get('ARKHAM_WORKSPACE', '').strip()
    if not directory:
        return

    directory = os.path.abspath(os.path.expanduser(directory))
    if not os.path.isdir(directory):
        logger_manager.error(f"[启动] ARKHAM_WORKSPACE 目录不存在，跳过自动打开: {directory}")
        return

    try:
        current_workspace = WorkspaceManager(directory)
        quick_start.add_recent_directory(directory)
        logger_manager.info(f"[启动] 已自动打开工作区: {directory}")
    except Exception as e:
        logger_manager.exception(f"[启动] 自动打开工作区失败: {directory}: {e}")


if __name__ == '__main__':
    # 设置控制台编码为UTF-8
    if sys.platform == 'win32':
        os.system('chcp 65001 >nul')

    # 强制刷新输出缓冲区
    sys.stdout.reconfigure(line_buffering=True, encoding='utf-8')
    sys.stderr.reconfigure(line_buffering=True, encoding='utf-8')

    # 允许通过环境变量覆盖监听地址/端口/调试模式（容器部署使用）
    host = os.environ.get('ARKHAM_HOST', '127.0.0.1')
    port = int(os.environ.get('ARKHAM_PORT', '5000'))
    debug = os.environ.get('ARKHAM_DEBUG', 'true').strip().lower() in ('1', 'true', 'yes', 'on')

    init_workspace_from_env()

    logger_manager.info("启动Flask服务...")
    logger_manager.info(f"Host: {host}, Port: {port}, Debug: {debug}")

    app.run(
        host=host,
        port=port,
        debug=debug,
        threaded=True
    )
