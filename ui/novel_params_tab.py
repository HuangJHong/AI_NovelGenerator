# ui/novel_params_tab.py
# -*- coding: utf-8 -*-
import customtkinter as ctk
from tkinter import filedialog, messagebox
from ui.context_menu import TextWidgetContextMenu
from tooltips import tooltips

def build_novel_params_area(self, start_row=3):
    # 参数区域标题
    params_header = ctk.CTkLabel(
        self.right_frame,
        text="📝 小说参数设置",
        font=("Microsoft YaHei", 13, "bold")
    )
    params_header.grid(row=start_row-1, column=0, padx=5, pady=(10, 5), sticky="w")
    
    self.params_frame = ctk.CTkScrollableFrame(
        self.right_frame, 
        orientation="vertical",
        corner_radius=8,
        border_width=1,
        border_color=("gray70", "gray30")
    )
    self.params_frame.grid(row=start_row, column=0, sticky="nsew", padx=5, pady=(0, 5))
    self.params_frame.columnconfigure(1, weight=1)

    # 1) 主题(Topic) - 美化
    topic_label_frame = ctk.CTkFrame(self.params_frame, fg_color="transparent")
    topic_label_frame.grid(row=0, column=0, padx=5, pady=8, sticky="ne")
    topic_label = ctk.CTkLabel(
        topic_label_frame, 
        text="📖 主题(Topic):", 
        font=("Microsoft YaHei", 12, "bold")
    )
    topic_label.pack(side="left")
    help_btn = ctk.CTkButton(
        topic_label_frame,
        text="?",
        width=22,
        height=22,
        font=("Microsoft YaHei", 10),
        command=lambda: messagebox.showinfo("参数说明", tooltips.get("topic", "暂无说明")),
        fg_color=("gray70", "gray30"),
        hover_color=("gray60", "gray40")
    )
    help_btn.pack(side="left", padx=3)
    
    self.topic_text = ctk.CTkTextbox(
        self.params_frame, 
        height=80, 
        wrap="word", 
        font=("Microsoft YaHei", 12),
        corner_radius=6,
        border_width=1
    )
    TextWidgetContextMenu(self.topic_text)
    self.topic_text.grid(row=0, column=1, padx=5, pady=8, sticky="nsew")
    if hasattr(self, 'topic_default') and self.topic_default:
        self.topic_text.insert("0.0", self.topic_default)

    # 2) 类型(Genre) - 美化
    create_label_with_help_for_novel_params(
        self, parent=self.params_frame, 
        label_text="🏷️ 类型(Genre):", 
        tooltip_key="genre", 
        row=1, column=0, 
        font=("Microsoft YaHei", 12)
    )
    genre_entry = ctk.CTkEntry(
        self.params_frame, 
        textvariable=self.genre_var, 
        font=("Microsoft YaHei", 12),
        corner_radius=6,
        border_width=1
    )
    genre_entry.grid(row=1, column=1, padx=5, pady=8, sticky="ew")

    # 3) 章节数 & 每章字数 - 美化
    row_for_chapter_and_word = 2
    create_label_with_help_for_novel_params(
        self, parent=self.params_frame, 
        label_text="📚 章节数 & 每章字数:", 
        tooltip_key="num_chapters", 
        row=row_for_chapter_and_word, column=0, 
        font=("Microsoft YaHei", 12)
    )
    chapter_word_frame = ctk.CTkFrame(
        self.params_frame,
        corner_radius=6,
        fg_color=("gray95", "gray15")
    )
    chapter_word_frame.grid(row=row_for_chapter_and_word, column=1, padx=5, pady=8, sticky="ew")
    chapter_word_frame.columnconfigure((0, 1, 2, 3), weight=0)
    num_chapters_label = ctk.CTkLabel(chapter_word_frame, text="章节数:", font=("Microsoft YaHei", 12))
    num_chapters_label.grid(row=0, column=0, padx=5, pady=5, sticky="e")
    num_chapters_entry = ctk.CTkEntry(chapter_word_frame, textvariable=self.num_chapters_var, width=60, font=("Microsoft YaHei", 12))
    num_chapters_entry.grid(row=0, column=1, padx=5, pady=5, sticky="w")
    word_number_label = ctk.CTkLabel(chapter_word_frame, text="每章字数:", font=("Microsoft YaHei", 12))
    word_number_label.grid(row=0, column=2, padx=(15, 5), pady=5, sticky="e")
    word_number_entry = ctk.CTkEntry(chapter_word_frame, textvariable=self.word_number_var, width=60, font=("Microsoft YaHei", 12))
    word_number_entry.grid(row=0, column=3, padx=5, pady=5, sticky="w")

    # 4) 保存路径 - 美化
    row_fp = 3
    create_label_with_help_for_novel_params(
        self, parent=self.params_frame, 
        label_text="📁 保存路径:", 
        tooltip_key="filepath", 
        row=row_fp, column=0, 
        font=("Microsoft YaHei", 12)
    )
    self.filepath_frame = ctk.CTkFrame(
        self.params_frame,
        corner_radius=6,
        fg_color=("gray95", "gray15")
    )
    self.filepath_frame.grid(row=row_fp, column=1, padx=5, pady=8, sticky="nsew")
    self.filepath_frame.columnconfigure(0, weight=1)
    filepath_entry = ctk.CTkEntry(
        self.filepath_frame, 
        textvariable=self.filepath_var, 
        font=("Microsoft YaHei", 11),
        corner_radius=6,
        border_width=1
    )
    filepath_entry.grid(row=0, column=0, padx=5, pady=5, sticky="ew")
    browse_btn = ctk.CTkButton(
        self.filepath_frame, 
        text="📂 浏览", 
        command=self.browse_folder, 
        width=70, 
        font=("Microsoft YaHei", 11, "bold"),
        corner_radius=6,
        fg_color=("gray70", "gray30"),
        hover_color=("gray60", "gray40")
    )
    browse_btn.grid(row=0, column=1, padx=5, pady=5, sticky="e")

    # 5) 章节号 - 美化
    row_chap_num = 4
    create_label_with_help_for_novel_params(
        self, parent=self.params_frame, 
        label_text="🔢 章节号:", 
        tooltip_key="chapter_num", 
        row=row_chap_num, column=0, 
        font=("Microsoft YaHei", 12)
    )
    chapter_num_entry = ctk.CTkEntry(
        self.params_frame, 
        textvariable=self.chapter_num_var, 
        width=100, 
        font=("Microsoft YaHei", 12, "bold"),
        corner_radius=6,
        border_width=1,
        justify="center"
    )
    chapter_num_entry.grid(row=row_chap_num, column=1, padx=5, pady=8, sticky="w")

    # 6) 内容指导 - 美化
    row_user_guide = 5
    create_label_with_help_for_novel_params(
        self, parent=self.params_frame, 
        label_text="💡 内容指导:", 
        tooltip_key="user_guidance", 
        row=row_user_guide, column=0, 
        font=("Microsoft YaHei", 12), 
        sticky="ne"
    )
    self.user_guide_text = ctk.CTkTextbox(
        self.params_frame, 
        height=80, 
        wrap="word", 
        font=("Microsoft YaHei", 12),
        corner_radius=6,
        border_width=1
    )
    TextWidgetContextMenu(self.user_guide_text)
    self.user_guide_text.grid(row=row_user_guide, column=1, padx=5, pady=8, sticky="nsew")
    if hasattr(self, 'user_guidance_default') and self.user_guidance_default:
        self.user_guide_text.insert("0.0", self.user_guidance_default)

    # 分隔线 - 可选元素区域
    separator1 = ctk.CTkFrame(self.params_frame, height=2, fg_color=("gray70", "gray30"))
    separator1.grid(row=6, column=0, columnspan=2, sticky="ew", padx=10, pady=10)
    
    optional_label = ctk.CTkLabel(
        self.params_frame,
        text="🎭 可选元素（增强章节细节）",
        font=("Microsoft YaHei", 11, "bold"),
        text_color=("gray50", "gray60")
    )
    optional_label.grid(row=7, column=0, columnspan=2, padx=5, pady=(0, 5), sticky="w")
    
    # 7) 可选元素：核心人物/关键道具/空间坐标/时间压力 - 美化
    row_idx = 8
    create_label_with_help_for_novel_params(
        self, parent=self.params_frame, 
        label_text="👥 核心人物:", 
        tooltip_key="characters_involved", 
        row=row_idx, column=0, 
        font=("Microsoft YaHei", 12)
    )
    
    # 核心人物输入框+按钮容器
    char_inv_frame = ctk.CTkFrame(
        self.params_frame,
        corner_radius=6,
        fg_color=("gray95", "gray15")
    )
    char_inv_frame.grid(row=row_idx, column=1, padx=5, pady=8, sticky="nsew")
    char_inv_frame.columnconfigure(0, weight=1)
    char_inv_frame.rowconfigure(0, weight=1)
    
    # 三行文本输入框
    self.char_inv_text = ctk.CTkTextbox(
        char_inv_frame, 
        height=60, 
        wrap="word", 
        font=("Microsoft YaHei", 12),
        corner_radius=6,
        border_width=1
    )
    self.char_inv_text.grid(row=0, column=0, padx=(5,5), pady=5, sticky="nsew")
    if hasattr(self, 'characters_involved_var'):
        self.char_inv_text.insert("0.0", self.characters_involved_var.get())
    
    # 导入按钮
    import_btn = ctk.CTkButton(
        char_inv_frame, 
        text="📥 导入", 
        width=70, 
        command=self.show_character_import_window,
        font=("Microsoft YaHei", 11, "bold"),
        corner_radius=6,
        fg_color=("gray70", "gray30"),
        hover_color=("gray60", "gray40")
    )
    import_btn.grid(row=0, column=1, padx=(0,5), pady=5, sticky="e")
    
    row_idx += 1
    create_label_with_help_for_novel_params(
        self, parent=self.params_frame, 
        label_text="🔑 关键道具:", 
        tooltip_key="key_items", 
        row=row_idx, column=0, 
        font=("Microsoft YaHei", 12)
    )
    key_items_entry = ctk.CTkEntry(
        self.params_frame, 
        textvariable=self.key_items_var, 
        font=("Microsoft YaHei", 12),
        corner_radius=6,
        border_width=1
    )
    key_items_entry.grid(row=row_idx, column=1, padx=5, pady=8, sticky="ew")
    
    row_idx += 1
    create_label_with_help_for_novel_params(
        self, parent=self.params_frame, 
        label_text="📍 空间坐标:", 
        tooltip_key="scene_location", 
        row=row_idx, column=0, 
        font=("Microsoft YaHei", 12)
    )
    scene_loc_entry = ctk.CTkEntry(
        self.params_frame, 
        textvariable=self.scene_location_var, 
        font=("Microsoft YaHei", 12),
        corner_radius=6,
        border_width=1
    )
    scene_loc_entry.grid(row=row_idx, column=1, padx=5, pady=8, sticky="ew")
    
    row_idx += 1
    create_label_with_help_for_novel_params(
        self, parent=self.params_frame, 
        label_text="⏰ 时间压力:", 
        tooltip_key="time_constraint", 
        row=row_idx, column=0, 
        font=("Microsoft YaHei", 12)
    )
    time_const_entry = ctk.CTkEntry(
        self.params_frame, 
        textvariable=self.time_constraint_var, 
        font=("Microsoft YaHei", 12),
        corner_radius=6,
        border_width=1
    )
    time_const_entry.grid(row=row_idx, column=1, padx=5, pady=8, sticky="ew")

def build_optional_buttons_area(self, start_row=5):
    # 功能按钮区域标题
    func_header = ctk.CTkLabel(
        self.right_frame,
        text="🛠️ 辅助功能",
        font=("Microsoft YaHei", 13, "bold")
    )
    func_header.grid(row=start_row-1, column=0, padx=5, pady=(10, 5), sticky="w")
    
    self.optional_btn_frame = ctk.CTkFrame(
        self.right_frame,
        corner_radius=8,
        fg_color=("gray90", "gray13")
    )
    self.optional_btn_frame.grid(row=start_row, column=0, sticky="ew", padx=5, pady=(0, 5))
    self.optional_btn_frame.columnconfigure((0, 1, 2, 3, 4), weight=1)

    # 按钮样式配置
    button_style = {
        "font": ("Microsoft YaHei", 11, "bold"),
        "corner_radius": 6,
        "height": 32
    }

    self.btn_check_consistency = ctk.CTkButton(
        self.optional_btn_frame, 
        text="✅ 一致性审校", 
        command=self.do_consistency_check, 
        fg_color=("#3498DB", "#2980B9"),
        hover_color=("#2980B9", "#21618C"),
        **button_style
    )
    self.btn_check_consistency.grid(row=0, column=0, padx=3, pady=5, sticky="ew")
    
    # 一键修复冲突按钮（初始禁用）
    self.btn_fix_conflict = ctk.CTkButton(
        self.optional_btn_frame, 
        text="🔧 一键修复冲突", 
        command=self.do_fix_conflict,
        state="disabled",  # 初始禁用
        fg_color=("#E67E22", "#D35400"),
        hover_color=("#D35400", "#BA4A00"),
        **button_style
    )
    self.btn_fix_conflict.grid(row=1, column=0, padx=3, pady=5, sticky="ew")

    self.btn_import_knowledge = ctk.CTkButton(
        self.optional_btn_frame, 
        text="📚 导入知识库", 
        command=self.import_knowledge_handler,
        fg_color=("#27AE60", "#229954"),
        hover_color=("#229954", "#1E8449"),
        **button_style
    )
    self.btn_import_knowledge.grid(row=0, column=1, padx=3, pady=5, sticky="ew")
    
    self.btn_manage_knowledge = ctk.CTkButton(
        self.optional_btn_frame, 
        text="📖 管理知识库", 
        command=self.manage_knowledge_handler,
        fg_color=("#16A085", "#138D75"),
        hover_color=("#138D75", "#117A65"),
        **button_style
    )
    self.btn_manage_knowledge.grid(row=1, column=1, padx=3, pady=5, sticky="ew")

    self.btn_clear_vectorstore = ctk.CTkButton(
        self.optional_btn_frame, 
        text="🗑️ 清空向量库", 
        fg_color=("#E74C3C", "#C0392B"),
        hover_color=("#C0392B", "#A93226"),
        command=self.clear_vectorstore_handler, 
        **button_style
    )
    self.btn_clear_vectorstore.grid(row=0, column=2, padx=3, pady=5, sticky="ew")

    self.plot_arcs_btn = ctk.CTkButton(
        self.optional_btn_frame, 
        text="📊 查看剧情要点", 
        command=self.show_plot_arcs_ui,
        fg_color=("#9B59B6", "#8E44AD"),
        hover_color=("#8E44AD", "#7D3C98"),
        **button_style
    )
    self.plot_arcs_btn.grid(row=0, column=3, padx=3, pady=5, sticky="ew")

    # 新增角色库按钮
    self.role_library_btn = ctk.CTkButton(
        self.optional_btn_frame, 
        text="👤 角色库", 
        command=self.show_role_library,
        fg_color=("#F39C12", "#E67E22"),
        hover_color=("#E67E22", "#D35400"),
        **button_style
    )
    self.role_library_btn.grid(row=0, column=4, padx=3, pady=5, sticky="ew")

def create_label_with_help_for_novel_params(self, parent, label_text, tooltip_key, row, column, font=None, sticky="e", padx=5, pady=5):
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    frame.grid(row=row, column=column, padx=padx, pady=pady, sticky=sticky)
    frame.columnconfigure(0, weight=0)
    label = ctk.CTkLabel(frame, text=label_text, font=font)
    label.pack(side="left")
    btn = ctk.CTkButton(
        frame, 
        text="?", 
        width=22, 
        height=22, 
        font=("Microsoft YaHei", 10),
        command=lambda: messagebox.showinfo("参数说明", tooltips.get(tooltip_key, "暂无说明")),
        fg_color=("gray70", "gray30"),
        hover_color=("gray60", "gray40"),
        corner_radius=4
    )
    btn.pack(side="left", padx=3)
    return frame
