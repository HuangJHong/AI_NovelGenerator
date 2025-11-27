# ui/main_tab.py
# -*- coding: utf-8 -*-
import customtkinter as ctk
from tkinter import messagebox
from ui.context_menu import TextWidgetContextMenu

def build_main_tab(self):
    """
    主Tab包含左侧的"本章内容"编辑框和输出日志，以及右侧的主要操作和参数设置区
    """
    self.main_tab = self.tabview.add("🏠 主要功能")
    self.main_tab.rowconfigure(0, weight=1)
    self.main_tab.columnconfigure(0, weight=1)
    self.main_tab.columnconfigure(1, weight=0)

    self.left_frame = ctk.CTkFrame(self.main_tab)
    self.left_frame.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)

    self.right_frame = ctk.CTkFrame(self.main_tab)
    self.right_frame.grid(row=0, column=1, sticky="nsew", padx=2, pady=2)

    build_left_layout(self)
    build_right_layout(self)

def build_left_layout(self):
    """
    左侧区域：本章内容(可编辑) + Step流程按钮 + 输出日志(只读)
    """
    self.left_frame.grid_rowconfigure(0, weight=0)  # 章节标题
    self.left_frame.grid_rowconfigure(1, weight=2)  # 章节内容
    self.left_frame.grid_rowconfigure(2, weight=0)  # 流程标签
    self.left_frame.grid_rowconfigure(3, weight=0)  # 流程按钮
    self.left_frame.grid_rowconfigure(4, weight=0)  # 日志标题
    self.left_frame.grid_rowconfigure(5, weight=1)  # 日志内容
    self.left_frame.columnconfigure(0, weight=1)

    # 章节标题区域 - 美化
    chapter_header_frame = ctk.CTkFrame(self.left_frame, corner_radius=8, fg_color=("gray90", "gray13"))
    chapter_header_frame.grid(row=0, column=0, sticky="ew", padx=5, pady=(5, 0))
    chapter_header_frame.columnconfigure(0, weight=1)
    
    self.chapter_label = ctk.CTkLabel(
        chapter_header_frame, 
        text="📝 本章内容（可编辑）", 
        font=("Microsoft YaHei", 13, "bold")
    )
    self.chapter_label.grid(row=0, column=0, padx=10, pady=8, sticky="w")
    
    self.word_count_label = ctk.CTkLabel(
        chapter_header_frame, 
        text="字数：0", 
        font=("Microsoft YaHei", 12),
        text_color=("gray50", "gray70")
    )
    self.word_count_label.grid(row=0, column=1, padx=10, pady=8, sticky="e")

    # 章节文本编辑框 - 美化
    self.chapter_result = ctk.CTkTextbox(
        self.left_frame, 
        wrap="word", 
        font=("Microsoft YaHei", 13),
        corner_radius=8,
        border_width=2,
        border_color=("gray70", "gray30")
    )
    TextWidgetContextMenu(self.chapter_result)
    self.chapter_result.grid(row=1, column=0, sticky="nsew", padx=5, pady=(0, 5))



    def update_word_count(event=None):
        text = self.chapter_result.get("0.0", "end")
        count = len(text) - 1  # 减去最后一个换行符
        self.word_count_label.configure(text=f"字数：{count:,}")  # 添加千位分隔符

    self.chapter_result.bind("<KeyRelease>", update_word_count)
    self.chapter_result.bind("<ButtonRelease>", update_word_count)

    # Step 按钮区域 - 美化
    step_label = ctk.CTkLabel(
        self.left_frame, 
        text="🚀 创作流程", 
        font=("Microsoft YaHei", 12, "bold")
    )
    step_label.grid(row=2, column=0, padx=5, pady=(10, 5), sticky="w")
    
    self.step_buttons_frame = ctk.CTkFrame(self.left_frame, corner_radius=8, fg_color=("gray90", "gray13"))
    self.step_buttons_frame.grid(row=3, column=0, sticky="ew", padx=5, pady=(0, 10))
    self.step_buttons_frame.columnconfigure((0, 1, 2, 3, 4), weight=1)

    # 按钮颜色配置
    button_colors = {
        "step1": ("#4A90E2", "#357ABD"),  # 蓝色
        "step2": ("#50C878", "#3FA068"),  # 绿色
        "step3": ("#FF6B6B", "#E55555"),  # 红色
        "step4": ("#9B59B6", "#8E44AD"),  # 紫色
        "batch": ("#F39C12", "#E67E22"),  # 橙色
    }

    self.btn_generate_architecture = ctk.CTkButton(
        self.step_buttons_frame,
        text="📐 Step1. 生成架构",
        command=self.generate_novel_architecture_ui,
        font=("Microsoft YaHei", 12, "bold"),
        fg_color=button_colors["step1"],
        hover_color=button_colors["step1"][1],
        corner_radius=6,
        height=35
    )
    self.btn_generate_architecture.grid(row=0, column=0, padx=3, pady=5, sticky="ew")

    self.btn_generate_directory = ctk.CTkButton(
        self.step_buttons_frame,
        text="📋 Step2. 生成目录",
        command=self.generate_chapter_blueprint_ui,
        font=("Microsoft YaHei", 12, "bold"),
        fg_color=button_colors["step2"],
        hover_color=button_colors["step2"][1],
        corner_radius=6,
        height=35
    )
    self.btn_generate_directory.grid(row=0, column=1, padx=3, pady=5, sticky="ew")

    self.btn_generate_chapter = ctk.CTkButton(
        self.step_buttons_frame,
        text="✍️ Step3. 生成草稿",
        command=self.generate_chapter_draft_ui,
        font=("Microsoft YaHei", 12, "bold"),
        fg_color=button_colors["step3"],
        hover_color=button_colors["step3"][1],
        corner_radius=6,
        height=35
    )
    self.btn_generate_chapter.grid(row=0, column=2, padx=3, pady=5, sticky="ew")

    self.btn_finalize_chapter = ctk.CTkButton(
        self.step_buttons_frame,
        text="✅ Step4. 定稿章节",
        command=self.finalize_chapter_ui,
        font=("Microsoft YaHei", 12, "bold"),
        fg_color=button_colors["step4"],
        hover_color=button_colors["step4"][1],
        corner_radius=6,
        height=35
    )
    self.btn_finalize_chapter.grid(row=0, column=3, padx=3, pady=5, sticky="ew")

    self.btn_batch_generate = ctk.CTkButton(
        self.step_buttons_frame,
        text="⚡ 批量生成",
        command=self.generate_batch_ui,
        font=("Microsoft YaHei", 12, "bold"),
        fg_color=button_colors["batch"],
        hover_color=button_colors["batch"][1],
        corner_radius=6,
        height=35
    )
    self.btn_batch_generate.grid(row=0, column=4, padx=3, pady=5, sticky="ew")


    # 日志文本框 - 美化
    log_header_frame = ctk.CTkFrame(self.left_frame, corner_radius=8, fg_color=("gray90", "gray13"))
    log_header_frame.grid(row=4, column=0, sticky="ew", padx=5, pady=(10, 0))
    
    log_label = ctk.CTkLabel(
        log_header_frame, 
        text="📊 输出日志", 
        font=("Microsoft YaHei", 12, "bold")
    )
    log_label.grid(row=0, column=0, padx=10, pady=8, sticky="w")
    
    # 清空日志按钮
    def clear_log():
        self.log_text.configure(state="normal")
        self.log_text.delete("0.0", "end")
        self.log_text.configure(state="disabled")
    
    clear_log_btn = ctk.CTkButton(
        log_header_frame,
        text="清空",
        width=60,
        height=25,
        font=("Microsoft YaHei", 10),
        command=clear_log,
        fg_color=("gray70", "gray30"),
        hover_color=("gray60", "gray40")
    )
    clear_log_btn.grid(row=0, column=1, padx=10, pady=5, sticky="e")

    self.log_text = ctk.CTkTextbox(
        self.left_frame, 
        wrap="word", 
        font=("Consolas", 11),  # 使用等宽字体
        corner_radius=8
    )
    TextWidgetContextMenu(self.log_text)
    self.log_text.grid(row=5, column=0, sticky="nsew", padx=5, pady=(0, 5))
    self.log_text.configure(state="disabled")

def build_right_layout(self):
    """
    右侧区域：配置区(tabview) + 小说主参数 + 可选功能按钮
    """
    self.right_frame.grid_rowconfigure(0, weight=0)  # 配置标题
    self.right_frame.grid_rowconfigure(1, weight=0)  # 配置区域
    self.right_frame.grid_rowconfigure(2, weight=0)  # 参数标题
    self.right_frame.grid_rowconfigure(3, weight=1)  # 参数内容区域
    self.right_frame.grid_rowconfigure(4, weight=0)  # 按钮标题
    self.right_frame.grid_rowconfigure(5, weight=0)  # 按钮区域
    self.right_frame.columnconfigure(0, weight=1)

    # 配置区（AI/Embedding）- 美化
    config_header = ctk.CTkLabel(
        self.right_frame,
        text="⚙️ 模型配置",
        font=("Microsoft YaHei", 13, "bold")
    )
    config_header.grid(row=0, column=0, padx=5, pady=(5, 0), sticky="w")
    
    self.config_frame = ctk.CTkFrame(
        self.right_frame, 
        corner_radius=10, 
        border_width=2, 
        border_color=("gray70", "gray30"),
        fg_color=("gray95", "gray10")
    )
    self.config_frame.grid(row=1, column=0, sticky="ew", padx=5, pady=(0, 5))
    self.config_frame.columnconfigure(0, weight=1)
    # 其余部分将在 config_tab.py 与 novel_params_tab.py 中构建
