# main.py
# -*- coding: utf-8 -*-
import customtkinter as ctk
from ui import NovelGeneratorGUI

def main():
    # 设置外观模式和颜色主题
    ctk.set_appearance_mode("dark")  # 可选: "light", "dark", "system"
    ctk.set_default_color_theme("blue")  # 可选: "blue", "green", "dark-blue"
    
    app = ctk.CTk()
    gui = NovelGeneratorGUI(app)
    app.mainloop()

if __name__ == "__main__":
    main()
