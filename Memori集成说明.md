# Memori 记忆引擎集成说明

## 📋 功能概述

已成功集成 [Memori](https://github.com/GibsonAI/Memori) 开源记忆引擎到 AI 小说生成器中。Memori 可以自动为 AI 生成的内容注入上下文记忆，让 AI 能够记住之前章节的内容、角色设定、剧情发展等信息，从而生成更加连贯和一致的小说内容。

## ✨ 主要特性

1. **自动上下文注入** - Memori 会自动检索相关记忆并注入到 LLM 调用中
2. **智能记忆管理** - 自动提取和存储重要信息（角色、剧情、设定等）
3. **独立命名空间** - 每个小说项目拥有独立的记忆库，互不干扰
4. **多种记忆模式** - 支持工作记忆和自动检索两种模式
5. **透明集成** - 无需修改现有代码，自动拦截 LLM 调用

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install memori>=2.1.1
```

或者直接安装项目依赖：

```bash
pip install -r requirements.txt
```

### 2. 配置 Memori

1. 打开程序，进入 **「⚙️ 模型配置」** → **「🧠 Memori记忆引擎」** 标签页
2. 启用 Memori：
   - 勾选 **「启用 Memori」**
   - 输入 **OpenAI API Key**（Memori 需要用于记忆提取）
   - （可选）配置数据库连接，留空则使用默认 SQLite
3. 选择记忆模式：
   - **工作记忆模式**：一次性工作记忆注入（推荐开启）
   - **自动检索模式**：每次查询动态检索相关记忆（推荐开启）
4. 点击 **「💾 保存 Memori 配置」**

### 3. 使用

配置完成后，正常使用章节生成功能即可。Memori 会在后台自动工作：

- **生成章节时**：Memori 会自动检索之前章节的相关记忆并注入上下文
- **生成完成后**：Memori 会自动提取并存储本章节的重要信息
- **下次生成时**：AI 能够"记住"之前的内容，生成更连贯的章节

## 📖 详细配置说明

### 配置项说明

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| **启用 Memori** | 是否启用记忆引擎 | `false` |
| **OpenAI API Key** | Memori 用于记忆提取的 API Key | 空 |
| **数据库连接** | 记忆存储数据库（可选） | 默认 SQLite |
| **工作记忆模式** | 一次性工作记忆注入 | `true` |
| **自动检索模式** | 动态检索相关记忆 | `true` |

### 数据库配置

**默认模式（推荐）**：
- 留空数据库连接字段
- 系统会自动在项目目录下创建 `memori_memory.db` SQLite 数据库
- 简单易用，无需额外配置

**自定义数据库**：
- **SQLite**：`sqlite:///path/to/memory.db`
- **PostgreSQL**：`postgresql://user:pass@localhost/memori`
- **MySQL**：`mysql://user:pass@localhost/memori`

### 记忆模式说明

#### 工作记忆模式（Conscious Ingest）
- **作用**：在生成前一次性注入工作记忆
- **优点**：提供稳定的上下文基础
- **适用**：所有场景，推荐开启

#### 自动检索模式（Auto Ingest）
- **作用**：根据每次查询动态检索相关记忆
- **优点**：更精准的上下文匹配
- **适用**：所有场景，推荐开启

**建议**：两种模式都开启，获得最佳效果。

## 🔧 技术实现

### 架构说明

```
用户点击生成章节
    ↓
generate_chapter_draft() 函数
    ↓
检查 Memori 配置
    ↓
初始化 Memori 实例（如果启用）
    ↓
Memori 拦截 LLM 调用
    ↓
自动检索相关记忆
    ↓
注入上下文到提示词
    ↓
调用 LLM 生成内容
    ↓
Memori 提取并存储记忆
    ↓
返回生成结果
```

### 文件结构

```
AI_NovelGenerator-main/
├── memori_manager.py          # Memori 管理器
├── novel_generator/
│   └── chapter.py             # 章节生成（已集成 Memori）
├── ui/
│   ├── config_tab.py          # 配置界面（Memori 配置标签页）
│   └── generation_handlers.py  # 生成处理（传递 Memori 配置）
└── requirements.txt           # 依赖（已添加 memori）
```

### 关键代码

**Memori 管理器** (`memori_manager.py`)：
- 负责初始化和管理 Memori 实例
- 为每个小说项目创建独立的命名空间
- 支持动态启用/禁用

**章节生成集成** (`novel_generator/chapter.py`)：
- 在 `generate_chapter_draft()` 函数中添加了 `memori_config` 参数
- 生成前自动设置 Memori
- 支持 OpenAI 兼容接口的自动拦截

## 📝 使用示例

### 示例 1：首次使用

1. **配置 Memori**
   ```
   启用 Memori: ✅
   OpenAI API Key: sk-...
   数据库连接: （留空）
   工作记忆模式: ✅
   自动检索模式: ✅
   ```

2. **生成第一章**
   - 正常生成，Memori 会记录本章内容

3. **生成第二章**
   - Memori 自动检索第一章的相关信息
   - AI 生成时会"记住"第一章的内容
   - 生成更连贯的剧情

### 示例 2：查看记忆库

Memori 会在项目目录下创建数据库文件：
```
your_novel_project/
├── chapters/
├── memori_memory.db  ← Memori 记忆库
└── ...
```

## ⚠️ 注意事项

1. **API Key 要求**
   - Memori 需要 OpenAI API Key 用于记忆提取
   - 即使使用其他 LLM（如 DeepSeek），也需要提供 OpenAI API Key
   - 这是 Memori 的内部需求，用于处理记忆数据

2. **兼容性**
   - Memori 主要支持 OpenAI 兼容接口
   - 对于完全兼容 OpenAI 的接口（如 DeepSeek、Ollama 等），Memori 会自动工作
   - 对于不兼容的接口（如 Gemini），Memori 可能无法正常工作

3. **性能影响**
   - Memori 会增加少量延迟（记忆检索和存储）
   - 首次使用需要初始化数据库
   - 建议在稳定网络环境下使用

4. **数据安全**
   - 记忆数据存储在本地数据库
   - 不会上传到任何外部服务
   - 可以随时禁用或删除数据库文件

## 🐛 故障排除

### 问题 1：Memori 未生效

**检查项**：
- ✅ 是否已安装 `memori` 包：`pip install memori>=2.1.1`
- ✅ 是否在配置中启用了 Memori
- ✅ 是否提供了有效的 OpenAI API Key
- ✅ 查看日志是否有 Memori 相关错误信息

### 问题 2：导入错误

如果看到 `ImportError: No module named 'memori'`：
```bash
pip install memori>=2.1.1
```

### 问题 3：数据库错误

如果数据库连接失败：
- 检查数据库连接字符串格式
- 确保数据库服务正在运行（如 PostgreSQL/MySQL）
- 或使用默认 SQLite（留空数据库连接字段）

### 问题 4：记忆未正确注入

**可能原因**：
- LLM 接口不完全兼容 OpenAI
- Memori 配置未正确保存
- 需要重新启动程序使配置生效

**解决方案**：
- 检查使用的 LLM 是否支持 OpenAI 兼容接口
- 重新保存 Memori 配置
- 查看日志确认 Memori 是否已启用

## 📚 参考资源

- **Memori 官方文档**：https://memorilabs.ai/docs
- **Memori GitHub**：https://github.com/GibsonAI/Memori
- **Memori Discord**：https://discord.gg/abD4eGym6v

## 🎯 最佳实践

1. **首次使用**：建议先用短章节测试，确认 Memori 正常工作
2. **API Key**：使用独立的 OpenAI API Key，避免与主 LLM 配置混淆
3. **数据库**：小型项目使用默认 SQLite，大型项目考虑 PostgreSQL
4. **记忆模式**：两种模式都开启，获得最佳效果
5. **定期检查**：查看日志确认 Memori 正常工作

## 🔄 更新日志

### v1.0.0 (2025-11-27)
- ✅ 集成 Memori 记忆引擎
- ✅ 添加 Memori 配置界面
- ✅ 支持自动上下文注入
- ✅ 支持独立命名空间
- ✅ 支持多种数据库

---

**版本**：v1.0.0  
**更新时间**：2025-11-27  
**兼容性**：向后兼容，不影响原有功能

