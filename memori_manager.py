# memori_manager.py
# -*- coding: utf-8 -*-
"""
Memori 记忆引擎管理器
用于为 AI 小说生成器提供上下文记忆功能
"""
import os
import logging
from typing import Optional
from pathlib import Path

try:
    from memori import Memori
    MEMORI_AVAILABLE = True
except ImportError:
    MEMORI_AVAILABLE = False
    logging.warning("Memori 未安装，记忆功能将不可用。请运行: pip install memori>=2.1.1")


class MemoriManager:
    """
    Memori 管理器，负责初始化和管理 Memori 实例
    """
    _instances = {}  # 按命名空间存储实例
    
    def __init__(self):
        self.enabled = False
        self.memori_instance: Optional[Memori] = None
        
    @classmethod
    def get_instance(cls, namespace: str, config: dict) -> Optional['MemoriManager']:
        """
        获取指定命名空间的 Memori 实例
        
        参数:
            namespace: 命名空间（通常是小说的文件路径或项目ID）
            config: Memori 配置字典
        
        返回:
            MemoriManager 实例，如果 Memori 不可用则返回 None
        """
        if not MEMORI_AVAILABLE:
            return None
            
        # 如果已存在该命名空间的实例，直接返回
        if namespace in cls._instances:
            return cls._instances[namespace]
        
        manager = cls()
        
        # 从配置中获取参数
        enabled = config.get("enabled", False)
        database_connection = config.get("database_connection", "")
        conscious_ingest = config.get("conscious_ingest", True)
        auto_ingest = config.get("auto_ingest", True)
        openai_api_key = config.get("openai_api_key", "")
        
        if not enabled:
            logging.info(f"Memori 未启用（命名空间: {namespace}）")
            return None
        
        if not database_connection:
            # 默认使用 SQLite，数据库文件存储在项目目录下
            project_path = Path(namespace)
            if project_path.is_file():
                project_path = project_path.parent
            db_path = project_path / "memori_memory.db"
            database_connection = f"sqlite:///{db_path}"
            logging.info(f"使用默认 SQLite 数据库: {database_connection}")
        
        try:
            # 初始化 Memori
            memori = Memori(
                database_connect=database_connection,
                conscious_ingest=conscious_ingest,
                auto_ingest=auto_ingest,
                openai_api_key=openai_api_key,
                namespace=namespace  # 为每个小说项目创建独立的命名空间
            )
            
            # 启用 Memori（这会拦截 OpenAI 调用）
            memori.enable()
            
            manager.memori_instance = memori
            manager.enabled = True
            
            logging.info(f"✅ Memori 已启用（命名空间: {namespace}）")
            logging.info(f"   - 数据库: {database_connection}")
            logging.info(f"   - 工作记忆模式: {conscious_ingest}")
            logging.info(f"   - 自动检索模式: {auto_ingest}")
            
            cls._instances[namespace] = manager
            return manager
            
        except Exception as e:
            logging.error(f"初始化 Memori 失败: {e}")
            return None
    
    @classmethod
    def disable_instance(cls, namespace: str):
        """禁用指定命名空间的 Memori 实例"""
        if namespace in cls._instances:
            manager = cls._instances[namespace]
            if manager.memori_instance:
                try:
                    manager.memori_instance.disable()
                except:
                    pass
            del cls._instances[namespace]
            logging.info(f"Memori 已禁用（命名空间: {namespace}）")
    
    @classmethod
    def disable_all(cls):
        """禁用所有 Memori 实例"""
        for namespace in list(cls._instances.keys()):
            cls.disable_instance(namespace)
    
    def is_enabled(self) -> bool:
        """检查 Memori 是否已启用"""
        return self.enabled and self.memori_instance is not None


def setup_memori_for_novel(filepath: str, config: dict) -> Optional[MemoriManager]:
    """
    为小说项目设置 Memori
    
    参数:
        filepath: 小说项目的保存路径
        config: Memori 配置字典
    
    返回:
        MemoriManager 实例，如果设置失败则返回 None
    """
    if not MEMORI_AVAILABLE:
        logging.warning("Memori 未安装，无法启用记忆功能")
        return None
    
    if not filepath:
        logging.warning("文件路径为空，无法设置 Memori")
        return None
    
    # 使用文件路径作为命名空间
    namespace = os.path.abspath(filepath)
    
    return MemoriManager.get_instance(namespace, config)

