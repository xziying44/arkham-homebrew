# bin/config_directory_manager.py
import os
import platform
import sys
from typing import Optional


class ConfigDirectoryManager:
    """
    配置目录管理器
    统一管理应用的各种配置和数据目录
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ConfigDirectoryManager, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._initialized = True
        self._system = platform.system()
        self._is_frozen = getattr(sys, 'frozen', False)
        self._app_name = "ArkhamCardMaker"

        # 初始化所有目录路径
        self._init_directories()

    def _init_directories(self):
        """初始化所有目录路径"""
        try:
            # 确保所有目录都存在
            self._ensure_directory_exists(self.get_global_config_dir())
            self._ensure_directory_exists(self.get_logs_dir())
        except Exception as e:
            print(f"初始化配置目录失败: {e}")

    def _ensure_directory_exists(self, directory: str) -> bool:
        """确保目录存在，不存在则创建"""
        try:
            os.makedirs(directory, exist_ok=True)

            # 检查目录是否可写
            if not os.access(directory, os.W_OK):
                print(f"警告: 目录没有写入权限: {directory}")
                return False

            return True
        except Exception as e:
            print(f"创建目录失败 {directory}: {e}")
            return False

    def _get_user_data_dir(self) -> str:
        """获取用户数据目录的基础路径"""
        # 容器化/自定义部署：允许通过环境变量指定可写的配置与日志目录
        env_dir = os.environ.get('ARKHAM_CONFIG_DIR')
        if env_dir:
            return os.path.abspath(os.path.expanduser(env_dir))
        if self._is_frozen:
            # 打包应用
            if self._system == 'Darwin':  # macOS
                return os.path.join(os.path.expanduser('~'), 'Documents', self._app_name)
            elif self._system == 'Windows':  # Windows
                # Windows便携模式：使用exe同级目录
                exe_dir = os.path.abspath(".")
                return exe_dir
            else:  # Linux
                return os.path.expanduser(f'~/.config/{self._app_name.lower()}')
        else:
            return os.path.abspath(".")

    def get_global_config_dir(self) -> str:
        """获取全局配置目录"""
        return self._get_user_data_dir()

    def get_global_config_file_path(self) -> str:
        """获取全局配置文件路径"""
        return os.path.join(self.get_global_config_dir(), 'global_config.json')

    def get_logs_dir(self) -> str:
        """获取日志目录"""
        return os.path.join(self._get_user_data_dir(), 'logs')

    def get_user_font_dir(self) -> str:
        """获取日志目录"""
        return os.path.join(self._get_user_data_dir(), 'fonts')

    def get_recent_directories_file_path(self) -> str:
        """获取最近目录记录文件路径"""
        return os.path.join(self.get_global_config_dir(), 'recent_directories.json')

    def get_language_config_file_path(self) -> str:
        """获取全局语言配置文件路径"""
        return os.path.join(self.get_global_config_dir(), 'language_config.json')

    def get_tts_save_directory(self) -> Optional[str]:
        """Resolve Saved Objects once for deck and package exports."""
        override = os.environ.get("ARKHAM_TTS_SAVED_OBJECTS", "").strip()
        home = os.path.expanduser("~")
        if override:
            roots = [os.path.abspath(os.path.expanduser(override))]
        elif self._system == "Windows":
            docs = []
            try:
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                    r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
                    docs.append(os.path.expandvars(winreg.QueryValueEx(key, "Personal")[0]))
            except (ImportError, OSError):
                pass
            docs.extend(os.path.join(home, name) for name in ("Documents", "文档"))
            roots = [os.path.join(d, "My Games", "Tabletop Simulator", "Saves", "Saved Objects")
                     for d in docs if os.path.isdir(d)]
            roots.sort(key=lambda path: not os.path.isdir(path))
        else:
            locations = [os.environ.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share")]
            if self._system == "Darwin":
                locations.insert(0, os.path.join(home, "Library"))
                locations.insert(0, os.path.join(home, "Library", "Application Support"))
            roots = [os.path.join(d, "Tabletop Simulator", "Saves", "Saved Objects") for d in locations]
            roots = [path for path in roots if os.path.isdir(path)]
        for root in roots:
            folder = os.path.join(root, "阿卡姆姬制作")
            if self._ensure_directory_exists(folder):
                return folder
        return None

    def get_system_info(self) -> dict:
        """获取系统信息"""
        return {
            'system': self._system,
            'is_frozen': self._is_frozen,
            'app_name': self._app_name,
            'user_data_dir': self._get_user_data_dir(),
            'config_dir': self.get_global_config_dir(),
            'logs_dir': self.get_logs_dir()
        }


# 创建全局实例
config_dir_manager = ConfigDirectoryManager()
