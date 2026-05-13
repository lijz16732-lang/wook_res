import customtkinter as ctk
from tkinter import messagebox, font as tkfont
import json
import os
from datetime import datetime
from PIL import Image, ImageTk

# 设置外观和主题
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


class CenteredDialog(ctk.CTkToplevel):
    """居中显示的对话框基类"""

    def __init__(self, parent, title="对话框", width=500, height=400):
        super().__init__(parent)

        self.title(title)
        self.width = width
        self.height = height
        self.parent = parent

        # 设置窗口大小
        self.geometry(f"{width}x{height}")
        self.minsize(width - 100, height - 100)

        # 居中显示
        self.center_window()

        # 设置模态
        self.grab_set()
        self.focus_set()

    def center_window(self):
        """将窗口居中显示"""
        self.update_idletasks()

        # 获取父窗口位置和大小
        parent_x = self.parent.winfo_x()
        parent_y = self.parent.winfo_y()
        parent_width = self.parent.winfo_width()
        parent_height = self.parent.winfo_height()

        # 获取屏幕大小
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()

        # 计算相对于父窗口居中
        x = parent_x + (parent_width - self.width) // 2
        y = parent_y + (parent_height - self.height) // 2

        # 确保不超出屏幕边界
        x = max(0, min(x, screen_width - self.width))
        y = max(0, min(y, screen_height - self.height))

        self.geometry(f"+{x}+{y}")


class DetailDialog(CenteredDialog):
    """详情查看对话框"""

    def __init__(self, parent, app, record):
        super().__init__(parent, title="记录详情", width=650, height=600)
        self.app = app
        self.record = record
        self.create_widgets()

    def create_widgets(self):
        """创建对话框内容"""
        main_frame = ctk.CTkFrame(self, corner_radius=15)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        title_color = "#e63946" if self.record.get("important") else "#1a73e8"
        title_text = f"{'⭐ ' if self.record.get('important') else ''}{self.record.get('title', '无标题')}"
        ctk.CTkLabel(
            main_frame, text=title_text,
            font=self.app.font_large,
            text_color=title_color
        ).pack(anchor="w", padx=20, pady=(20, 15))

        # 获取状态文本
        status_map = {
            "pending": "🟡 未开始",
            "in_progress": "🔵 进行中",
            "completed": "✅ 已完成"
        }
        status_text = status_map.get(self.record.get("completion_status", "pending"), "🟡 未开始")
        percentage = self.record.get("completion_percentage", 0)

        info_text = f"📅 {self.record.get('date', '未知日期')}  |  📂 {self.record.get('type', '其他')}  |  {status_text}  |  📊 {percentage}%  |  🆔 #{self.record.get('id', 0)}"
        ctk.CTkLabel(
            main_frame, text=info_text,
            font=self.app.font_small,
            text_color=("gray50", "gray60")
        ).pack(anchor="w", padx=20, pady=(0, 15))

        # 显示进度条
        if percentage > 0:
            progress_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
            progress_frame.pack(fill="x", padx=20, pady=(0, 15))

            progress_bar = ctk.CTkProgressBar(
                progress_frame, width=300, height=10,
                corner_radius=5
            )
            progress_bar.pack(side="left")
            progress_bar.set(percentage / 100)

            ctk.CTkLabel(
                progress_frame, text=f"{percentage}%",
                font=self.app.font_normal
            ).pack(side="left", padx=(10, 0))

        separator = ctk.CTkFrame(main_frame, height=1, fg_color=("gray80", "gray30"))
        separator.pack(fill="x", padx=20, pady=(0, 15))

        ctk.CTkLabel(
            main_frame, text="详细内容:",
            font=self.app.font_medium
        ).pack(anchor="w", padx=20, pady=(0, 10))

        text_area = ctk.CTkTextbox(
            main_frame, wrap="word",
            font=self.app.font_normal,
            corner_radius=10,
            height=200
        )
        text_area.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        text_area.insert("1.0", self.record.get("content", "无内容"))
        text_area.configure(state="disabled")

        # 显示完成备注
        if self.record.get("completion_note"):
            ctk.CTkLabel(
                main_frame, text="📝 完成备注:",
                font=self.app.font_medium
            ).pack(anchor="w", padx=20, pady=(0, 5))

            note_area = ctk.CTkTextbox(
                main_frame, wrap="word",
                font=self.app.font_small,
                corner_radius=10,
                height=80
            )
            note_area.pack(fill="x", padx=20, pady=(0, 15))
            note_area.insert("1.0", self.record.get("completion_note", ""))
            note_area.configure(state="disabled")

        close_btn = ctk.CTkButton(
            main_frame, text="关闭", width=120, height=38,
            corner_radius=19, font=self.app.font_normal,
            fg_color="#1a73e8", command=self.destroy
        )
        close_btn.pack(pady=(0, 20))


class EditDialog(CenteredDialog):
    """编辑记录对话框"""

    def __init__(self, parent, app, record, callback):
        super().__init__(parent, title="编辑记录", width=650, height=800)
        self.app = app
        self.record = record
        self.callback = callback

        # 设置可以最小化
        self.attributes('-toolwindow', False)

        self.create_widgets()

    def create_widgets(self):
        """创建编辑界面"""
        main_frame = ctk.CTkFrame(self, corner_radius=15)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            main_frame, text="✏️ 编辑工作记录",
            font=self.app.font_large
        ).pack(anchor="w", padx=20, pady=(20, 20))

        # 标题
        ctk.CTkLabel(
            main_frame, text="工作标题",
            font=self.app.font_medium
        ).pack(anchor="w", padx=20, pady=(0, 5))

        self.title_entry = ctk.CTkEntry(
            main_frame, height=40,
            font=self.app.font_normal,
            corner_radius=10
        )
        self.title_entry.pack(fill="x", padx=20, pady=(0, 15))
        self.title_entry.insert(0, self.record.get("title", ""))

        # 内容
        ctk.CTkLabel(
            main_frame, text="详细内容",
            font=self.app.font_medium
        ).pack(anchor="w", padx=20, pady=(0, 5))

        self.content_text = ctk.CTkTextbox(
            main_frame, height=150,
            font=self.app.font_normal,
            corner_radius=10
        )
        self.content_text.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        self.content_text.insert("1.0", self.record.get("content", ""))

        # 完成情况
        completion_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        completion_frame.pack(fill="x", padx=20, pady=(0, 15))

        ctk.CTkLabel(
            completion_frame, text="📊 完成情况",
            font=self.app.font_medium
        ).pack(anchor="w", pady=(0, 10))

        # 状态
        status_frame = ctk.CTkFrame(completion_frame, fg_color="transparent")
        status_frame.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(
            status_frame, text="状态:",
            font=self.app.font_normal
        ).pack(side="left", padx=(0, 10))

        self.status_var = ctk.StringVar(value=self.record.get("completion_status", "pending"))
        for text, value in [("🟡 未开始", "pending"), ("🔵 进行中", "in_progress"), ("✅ 已完成", "completed")]:
            radio = ctk.CTkRadioButton(
                status_frame, text=text, value=value,
                variable=self.status_var,
                font=self.app.font_normal
            )
            radio.pack(side="left", padx=10)

        # 百分比
        self.percentage_var = ctk.IntVar(value=self.record.get("completion_percentage", 0))
        percentage_label = ctk.CTkLabel(
            completion_frame, text=f"完成进度: {self.percentage_var.get()}%",
            font=self.app.font_normal
        )
        percentage_label.pack(anchor="w", pady=(10, 5))

        def update_percentage(value):
            percentage_label.configure(text=f"完成进度: {int(value)}%")

        percentage_slider = ctk.CTkSlider(
            completion_frame, from_=0, to=100,
            variable=self.percentage_var,
            command=update_percentage,
            width=400
        )
        percentage_slider.pack(fill="x", pady=(0, 10))

        # 备注
        ctk.CTkLabel(
            completion_frame, text="备注:",
            font=self.app.font_normal
        ).pack(anchor="w", pady=(5, 5))

        self.note_entry = ctk.CTkTextbox(
            completion_frame, height=60,
            font=self.app.font_small,
            corner_radius=10
        )
        self.note_entry.pack(fill="x", pady=(0, 5))
        self.note_entry.insert("1.0", self.record.get("completion_note", ""))

        # 重要标记
        self.important_var = ctk.BooleanVar(value=self.record.get("important", False))
        important_switch = ctk.CTkSwitch(
            main_frame, text="标记为重要工作",
            variable=self.important_var,
            font=self.app.font_normal,
            progress_color="#e63946"
        )
        important_switch.pack(anchor="w", padx=20, pady=(0, 20))

        # 按钮
        btn_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=(0, 20))

        save_btn = ctk.CTkButton(
            btn_frame, text="💾 保存修改", width=120, height=38,
            corner_radius=19, font=self.app.font_medium,
            fg_color="#1a73e8", command=self.save_edit
        )
        save_btn.pack(side="left", padx=(0, 10))

        cancel_btn = ctk.CTkButton(
            btn_frame, text="取消", width=100, height=38,
            corner_radius=19, font=self.app.font_normal,
            fg_color="transparent", border_width=1, border_color=("gray70", "gray40"),
            command=self.destroy
        )
        cancel_btn.pack(side="left")

    def save_edit(self):
        """保存编辑"""
        new_title = self.title_entry.get().strip()
        new_content = self.content_text.get("1.0", "end-1c").strip()
        if not new_title:
            messagebox.showwarning("警告", "标题不能为空")
            return
        self.record["title"] = new_title
        self.record["content"] = new_content
        self.record["important"] = self.important_var.get()
        self.record["completion_status"] = self.status_var.get()
        self.record["completion_percentage"] = self.percentage_var.get()
        if self.note_entry.get("1.0", "end-1c").strip():
            self.record["completion_note"] = self.note_entry.get("1.0", "end-1c").strip()
        self.app.save_records()
        self.callback()
        self.destroy()
        messagebox.showinfo("成功", "记录已更新")


class ProgressUpdateDialog(CenteredDialog):
    """进度更新对话框"""

    def __init__(self, parent, app, record, callback):
        super().__init__(parent, title="更新进度", width=500, height=500)
        self.app = app
        self.record = record
        self.callback = callback
        # 设置可以最小化
        self.attributes('-toolwindow', False)
        self.create_widgets()

    def create_widgets(self):
        """创建进度更新界面"""
        main_frame = ctk.CTkFrame(self, corner_radius=15)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            main_frame, text=f"更新进度: {self.record.get('title', '')}",
            font=self.app.font_medium
        ).pack(anchor="w", padx=20, pady=(20, 20))

        # 状态选择
        ctk.CTkLabel(
            main_frame, text="完成状态:",
            font=self.app.font_normal
        ).pack(anchor="w", padx=20, pady=(0, 10))

        self.status_var = ctk.StringVar(value=self.record.get("completion_status", "pending"))
        status_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        status_frame.pack(fill="x", padx=20, pady=(0, 15))

        for text, value in [("🟡 未开始", "pending"), ("🔵 进行中", "in_progress"), ("✅ 已完成", "completed")]:
            radio = ctk.CTkRadioButton(
                status_frame, text=text, value=value,
                variable=self.status_var,
                font=self.app.font_normal
            )
            radio.pack(side="left", padx=10)

        # 进度百分比
        ctk.CTkLabel(
            main_frame, text="完成进度:",
            font=self.app.font_normal
        ).pack(anchor="w", padx=20, pady=(0, 10))

        self.percentage_var = ctk.IntVar(value=self.record.get("completion_percentage", 0))
        percentage_label = ctk.CTkLabel(
            main_frame, text=f"{self.percentage_var.get()}%",
            font=self.app.font_normal
        )
        percentage_label.pack(anchor="w", padx=20, pady=(0, 5))

        def update_label(value):
            percentage_label.configure(text=f"{int(value)}%")

        percentage_slider = ctk.CTkSlider(
            main_frame, from_=0, to=100,
            variable=self.percentage_var,
            command=update_label,
            width=400
        )
        percentage_slider.pack(padx=20, pady=(0, 15), fill="x")

        # 备注
        ctk.CTkLabel(
            main_frame, text="备注:",
            font=self.app.font_normal
        ).pack(anchor="w", padx=20, pady=(0, 5))

        self.note_entry = ctk.CTkTextbox(
            main_frame, height=80,
            font=self.app.font_small,
            corner_radius=10
        )
        self.note_entry.pack(fill="x", padx=20, pady=(0, 20))
        self.note_entry.insert("1.0", self.record.get("completion_note", ""))

        save_btn = ctk.CTkButton(
            main_frame, text="保存更新", width=120, height=38,
            corner_radius=19, font=self.app.font_medium,
            fg_color="#1a73e8", command=self.save_progress
        )
        save_btn.pack(pady=(10, 20))

    def save_progress(self):
        """保存进度更新"""
        self.record["completion_status"] = self.status_var.get()
        self.record["completion_percentage"] = self.percentage_var.get()
        if self.note_entry.get("1.0", "end-1c").strip():
            old_note = self.record.get("completion_note", "")
            new_note = f"{datetime.now().strftime('%Y-%m-%d %H:%M')} - {self.note_entry.get('1.0', 'end-1c').strip()}"
            self.record["completion_note"] = f"{old_note}\n{new_note}" if old_note else new_note
        self.app.save_records()
        self.callback()
        self.destroy()
        messagebox.showinfo("成功", "进度已更新")


class WorkRecordApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # 窗口基础设置
        self.title("工作记录软件 - 专业版")
        self.geometry("1200x700")
        self.minsize(900, 900)

        # 窗口居中显示
        self.center_window()

        # 设置窗口图标
        self.iconbitmap('logo/logo_new.ico')

        # 获取系统默认字体
        self.system_font = tkfont.nametofont("TkDefaultFont")
        self.font_family = self.system_font.actual()["family"]

        # 创建自定义字体
        self.font_small = ctk.CTkFont(family=self.font_family, size=11)
        self.font_normal = ctk.CTkFont(family=self.font_family, size=13)
        self.font_medium = ctk.CTkFont(family=self.font_family, size=15, weight="bold")
        self.font_large = ctk.CTkFont(family=self.font_family, size=20, weight="bold")
        self.font_title = ctk.CTkFont(family=self.font_family, size=24, weight="bold")

        # 数据文件路径
        self.data_file = "work_records.json"
        self.records = self.load_records()

        # 配置网格布局权重
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # 创建界面组件
        self.create_navigation_frame()
        self.create_content_frame()

        # 默认选中"新建记录"
        self.select_nav_item("new_record")

    def center_window(self):
        """将窗口居中显示"""
        self.update_idletasks()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        window_width = 1200
        window_height = 900
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        self.geometry(f"{window_width}x{window_height}+{x}+{y}")


    def load_records(self):
        """加载工作记录数据"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    records = json.load(f)
                    for record in records:
                        if "important" not in record:
                            record["important"] = False
                        if "date" not in record:
                            record["date"] = "未知日期"
                        if "type" not in record:
                            record["type"] = "其他"
                        if "title" not in record:
                            record["title"] = "无标题"
                        if "content" not in record:
                            record["content"] = "无内容"
                        if "completion_status" not in record:
                            record["completion_status"] = "pending"
                        if "completion_percentage" not in record:
                            record["completion_percentage"] = 0
                        if "completion_note" not in record:
                            record["completion_note"] = ""
                    return records
            except Exception as e:
                print(f"加载数据出错: {e}")
                return []
        return []

    def save_records(self):
        """保存工作记录数据"""
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(self.records, f, ensure_ascii=False, indent=2)

    def create_navigation_frame(self):
        """创建左侧导航栏"""
        self.nav_frame = ctk.CTkFrame(
            self, width=260, corner_radius=15
        )
        self.nav_frame.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        self.nav_frame.grid_propagate(False)

        # Logo区域
        logo_label = ctk.CTkLabel(
            self.nav_frame, text="📋 WorkLog",
            font=self.font_large,
            text_color=("#1a73e8", "#5a9eff")
        )
        logo_label.pack(pady=(25, 5))

        subtitle_label = ctk.CTkLabel(
            self.nav_frame, text="工作记录管理系统",
            font=self.font_small,
            text_color=("gray40", "gray60")
        )
        subtitle_label.pack(pady=(0, 20))

        # 分隔线
        separator = ctk.CTkFrame(self.nav_frame, height=2, fg_color=("gray80", "gray25"))
        separator.pack(fill="x", padx=20, pady=(10, 20))

        # 导航按钮列表
        nav_items = [
            ("new_record", "📝", "新建记录"),
            ("search", "🔍", "搜索记录"),
            ("list", "📋", "所有记录"),
            ("progress", "📊", "进度看板"),
            ("settings", "⚙️", "设置")
        ]

        self.nav_buttons = {}
        for item_id, icon, text in nav_items:
            btn = ctk.CTkButton(
                self.nav_frame, text=f"{icon}  {text}", height=45, corner_radius=10,
                anchor="w", font=self.font_normal,
                fg_color="transparent", text_color=("gray20", "gray85"),
                hover_color=("gray85", "gray28")
            )
            btn.pack(fill="x", padx=15, pady=5)
            self.nav_buttons[item_id] = btn
            btn.configure(command=lambda i=item_id: self.select_nav_item(i))

        # 底部主题切换区域
        theme_frame = ctk.CTkFrame(self.nav_frame, fg_color="transparent")
        theme_frame.pack(side="bottom", pady=30, padx=20, fill="x")

        theme_label = ctk.CTkLabel(
            theme_frame, text="🌓 深色模式",
            font=self.font_normal
        )
        theme_label.pack(side="left")

        self.theme_switch = ctk.CTkSwitch(
            theme_frame, text="", width=50,
            command=self.toggle_theme,
            switch_width=50, switch_height=24,
            progress_color="#1a73e8"
        )
        self.theme_switch.pack(side="right")

        current_mode = ctk.get_appearance_mode()
        if current_mode == "Dark":
            self.theme_switch.select()
        else:
            self.theme_switch.deselect()

    def toggle_theme(self):
        if self.theme_switch.get() == 1:
            ctk.set_appearance_mode("Dark")
        else:
            ctk.set_appearance_mode("Light")

    def select_nav_item(self, item_id):
        for btn in self.nav_buttons.values():
            btn.configure(fg_color="transparent", text_color=("gray20", "gray85"))
        self.nav_buttons[item_id].configure(
            fg_color=("#e8f0fe", "#2a2a2a"),
            text_color=("#1a73e8", "#5a9eff")
        )
        self.show_content(item_id)

    def create_content_frame(self):
        self.content_frame = ctk.CTkFrame(self, corner_radius=15)
        self.content_frame.grid(row=0, column=1, sticky="nsew", padx=(0, 12), pady=12)
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)
        self.current_content = None

    def show_content(self, content_id):
        if self.current_content:
            self.current_content.destroy()

        if content_id == "new_record":
            self.current_content = NewRecordPanel(self.content_frame, self)
        elif content_id == "search":
            self.current_content = SearchPanel(self.content_frame, self)
        elif content_id == "list":
            self.current_content = ListRecordsPanel(self.content_frame, self)
        elif content_id == "progress":
            self.current_content = ProgressPanel(self.content_frame, self)
        elif content_id == "settings":
            self.current_content = SettingsPanel(self.content_frame, self)

        self.current_content.pack(fill="both", expand=True, padx=20, pady=20)


class NewRecordPanel(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, corner_radius=12, fg_color="transparent")
        self.app = app

        # 标题
        title_label = ctk.CTkLabel(
            self, text="✍️ 创建新工作记录",
            font=self.app.font_title
        )
        title_label.pack(anchor="w", pady=(0, 20))

        # 表单容器
        form_frame = ctk.CTkFrame(
            self, corner_radius=15,
            fg_color=("white", "gray15"),
            border_width=1,
            border_color=("gray90", "gray25")
        )
        form_frame.pack(fill="both", expand=True)

        # 工作类型
        ctk.CTkLabel(
            form_frame, text="工作类型",
            font=self.app.font_medium
        ).pack(anchor="w", padx=25, pady=(20, 5))

        self.type_var = ctk.StringVar(value="开发任务")
        type_menu = ctk.CTkOptionMenu(
            form_frame, values=["开发任务", "会议记录", "文档撰写", "客户沟通", "其他"],
            variable=self.type_var, width=250, height=40,
            font=self.app.font_normal,
            corner_radius=10
        )
        type_menu.pack(anchor="w", padx=25, pady=(0, 15))

        # 标题
        ctk.CTkLabel(
            form_frame, text="工作标题",
            font=self.app.font_medium
        ).pack(anchor="w", padx=25, pady=(0, 5))

        self.title_entry = ctk.CTkEntry(
            form_frame, height=42,
            placeholder_text="请输入工作标题...",
            font=self.app.font_normal,
            corner_radius=10
        )
        self.title_entry.pack(fill="x", padx=25, pady=(0, 15))

        # 详细内容
        ctk.CTkLabel(
            form_frame, text="详细内容",
            font=self.app.font_medium
        ).pack(anchor="w", padx=25, pady=(0, 5))

        self.content_text = ctk.CTkTextbox(
            form_frame, height=200,
            font=self.app.font_normal,
            corner_radius=10,
            border_width=1,
            border_color=("gray85", "gray30")
        )
        self.content_text.pack(fill="both", expand=True, padx=25, pady=(0, 15))

        # 完成情况设置
        completion_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        completion_frame.pack(fill="x", padx=25, pady=(0, 15))

        ctk.CTkLabel(
            completion_frame, text="📊 完成情况",
            font=self.app.font_medium
        ).pack(anchor="w", pady=(0, 10))

        # 完成状态
        status_frame = ctk.CTkFrame(completion_frame, fg_color="transparent")
        status_frame.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(
            status_frame, text="状态:",
            font=self.app.font_normal
        ).pack(side="left", padx=(0, 10))

        self.status_var = ctk.StringVar(value="pending")
        status_options = [
            ("🟡 未开始", "pending"),
            ("🔵 进行中", "in_progress"),
            ("✅ 已完成", "completed")
        ]

        for text, value in status_options:
            radio = ctk.CTkRadioButton(
                status_frame, text=text, value=value,
                variable=self.status_var,
                font=self.app.font_normal
            )
            radio.pack(side="left", padx=10)

        # 完成百分比
        percentage_frame = ctk.CTkFrame(completion_frame, fg_color="transparent")
        percentage_frame.pack(fill="x", pady=(10, 10))

        ctk.CTkLabel(
            percentage_frame, text="完成进度:",
            font=self.app.font_normal
        ).pack(side="left", padx=(0, 15))

        self.percentage_var = ctk.IntVar(value=0)
        self.percentage_label = ctk.CTkLabel(
            percentage_frame, text="0%",
            font=self.app.font_normal
        )
        self.percentage_label.pack(side="right", padx=(10, 0))

        self.percentage_slider = ctk.CTkSlider(
            percentage_frame, from_=0, to=100,
            variable=self.percentage_var,
            command=self.update_percentage_label,
            width=300
        )
        self.percentage_slider.pack(side="left", padx=10, fill="x", expand=True)

        # 完成备注
        ctk.CTkLabel(
            completion_frame, text="完成备注:",
            font=self.app.font_normal
        ).pack(anchor="w", pady=(10, 5))

        self.completion_note = ctk.CTkEntry(
            completion_frame, height=40,
            placeholder_text="可选：记录完成情况说明...",
            font=self.app.font_normal,
            corner_radius=10
        )
        self.completion_note.pack(fill="x")

        # 重要开关
        self.important_switch = ctk.CTkSwitch(
            form_frame, text="标记为重要工作",
            font=self.app.font_normal,
            progress_color="#e63946"
        )
        self.important_switch.pack(anchor="w", padx=25, pady=(0, 20))

        # 按钮
        btn_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=25, pady=(0, 25))

        save_btn = ctk.CTkButton(
            btn_frame, text="💾 保存记录", width=140, height=42,
            corner_radius=21, font=self.app.font_medium,
            fg_color="#1a73e8", hover_color="#1557b0"
        )
        save_btn.pack(side="left", padx=(0, 15))
        save_btn.configure(command=self.save_record)

        clear_btn = ctk.CTkButton(
            btn_frame, text="🗑️ 清空表单", width=140, height=42,
            corner_radius=21, font=self.app.font_normal,
            fg_color="transparent", text_color=("gray50", "gray70"),
            border_width=1, border_color=("gray70", "gray40"),
            hover_color=("gray90", "gray25")
        )
        clear_btn.pack(side="left")
        clear_btn.configure(command=self.clear_form)

    def update_percentage_label(self, value):
        self.percentage_label.configure(text=f"{int(value)}%")

    def save_record(self):
        title = self.title_entry.get().strip()
        if not title:
            messagebox.showwarning("警告", "请填写标题")
            return
        content = self.content_text.get("1.0", "end-1c").strip()
        if not content:
            messagebox.showwarning("警告", "请填写详细内容")
            return

        new_id = max([r["id"] for r in self.app.records], default=0) + 1

        record = {
            "id": new_id,
            "type": self.type_var.get(),
            "title": title,
            "content": content,
            "important": self.important_switch.get() == 1,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "completion_status": self.status_var.get(),
            "completion_percentage": self.percentage_var.get(),
            "completion_note": self.completion_note.get().strip()
        }
        self.app.records.append(record)
        self.app.save_records()
        messagebox.showinfo("成功", "工作记录已保存！")
        self.clear_form()

    def clear_form(self):
        self.title_entry.delete(0, "end")
        self.content_text.delete("1.0", "end")
        self.type_var.set("开发任务")
        self.important_switch.deselect()
        self.status_var.set("pending")
        self.percentage_var.set(0)
        self.percentage_label.configure(text="0%")
        self.completion_note.delete(0, "end")


class SearchPanel(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, corner_radius=12, fg_color="transparent")
        self.app = app
        self.current_results = []

        # 标题
        title_label = ctk.CTkLabel(
            self, text="🔎 搜索工作记录",
            font=self.app.font_title
        )
        title_label.pack(anchor="w", pady=(0, 20))

        # 搜索卡片
        search_card = ctk.CTkFrame(
            self, corner_radius=15,
            fg_color=("white", "gray15"),
            border_width=1,
            border_color=("gray90", "gray25")
        )
        search_card.pack(fill="x", pady=(0, 20))

        # 搜索框
        search_container = ctk.CTkFrame(search_card, fg_color="transparent")
        search_container.pack(fill="x", padx=20, pady=(15, 10))

        self.search_entry = ctk.CTkEntry(
            search_container, height=42,
            placeholder_text="输入关键词搜索标题或内容...",
            font=self.app.font_normal,
            corner_radius=10
        )
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 15))
        self.search_entry.bind("<Return>", lambda e: self.perform_search())

        search_btn = ctk.CTkButton(
            search_container, text="🔍 搜索", width=100, height=42,
            corner_radius=21, font=self.app.font_medium,
            fg_color="#1a73e8", command=self.perform_search
        )
        search_btn.pack(side="right")

        # 筛选器
        filter_container = ctk.CTkFrame(search_card, fg_color="transparent")
        filter_container.pack(fill="x", padx=20, pady=(0, 15))

        ctk.CTkLabel(
            filter_container, text="工作类型:",
            font=self.app.font_normal
        ).pack(side="left", padx=(0, 10))

        self.type_filter = ctk.CTkOptionMenu(
            filter_container, values=["全部", "开发任务", "会议记录", "文档撰写", "客户沟通", "其他"],
            width=150, height=38,
            font=self.app.font_normal,
            corner_radius=10,
            command=self.perform_search
        )
        self.type_filter.pack(side="left", padx=(0, 15))
        self.type_filter.set("全部")

        ctk.CTkLabel(
            filter_container, text="完成状态:",
            font=self.app.font_normal
        ).pack(side="left", padx=(0, 10))

        self.status_filter = ctk.CTkOptionMenu(
            filter_container, values=["全部", "未开始", "进行中", "已完成"],
            width=120, height=38,
            font=self.app.font_normal,
            corner_radius=10,
            command=self.perform_search
        )
        self.status_filter.pack(side="left")
        self.status_filter.set("全部")

        # 结果容器
        result_card = ctk.CTkFrame(
            self, corner_radius=15,
            fg_color=("white", "gray15"),
            border_width=1,
            border_color=("gray90", "gray25")
        )
        result_card.pack(fill="both", expand=True)

        self.result_frame = ctk.CTkScrollableFrame(
            result_card,
            fg_color="transparent"
        )
        self.result_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.display_results()

    def perform_search(self, *args):
        keyword = self.search_entry.get().strip().lower()
        type_filter = self.type_filter.get()
        status_filter = self.status_filter.get()

        self.current_results = []

        for record in self.app.records:
            if type_filter != "全部" and record.get("type", "其他") != type_filter:
                continue
            if status_filter != "全部":
                status_map = {"未开始": "pending", "进行中": "in_progress", "已完成": "completed"}
                if record.get("completion_status", "pending") != status_map.get(status_filter):
                    continue
            if keyword:
                if keyword not in record.get("title", "").lower() and keyword not in record.get("content", "").lower():
                    continue
            self.current_results.append(record)

        self.display_results()

    def display_results(self):
        for widget in self.result_frame.winfo_children():
            widget.destroy()

        if not self.current_results:
            empty_label = ctk.CTkLabel(
                self.result_frame, text="暂无搜索结果",
                font=self.app.font_normal,
                text_color=("gray50", "gray60")
            )
            empty_label.pack(pady=50)
            return

        stats_label = ctk.CTkLabel(
            self.result_frame, text=f"找到 {len(self.current_results)} 条记录",
            font=self.app.font_small,
            text_color=("gray50", "gray60")
        )
        stats_label.pack(anchor="w", pady=(0, 10))

        for record in self.current_results:
            self.create_record_card(record)

    def get_status_text(self, status):
        status_map = {
            "pending": "🟡 未开始",
            "in_progress": "🔵 进行中",
            "completed": "✅ 已完成"
        }
        return status_map.get(status, "🟡 未开始")

    def create_record_card(self, record):
        card = ctk.CTkFrame(
            self.result_frame,
            corner_radius=10,
            border_width=1,
            border_color=("gray85", "gray30"),
            fg_color=("gray98", "gray12")
        )
        card.pack(fill="x", pady=5)

        title_frame = ctk.CTkFrame(card, fg_color="transparent")
        title_frame.pack(fill="x", padx=15, pady=(12, 5))

        if record.get("important"):
            important_label = ctk.CTkLabel(
                title_frame, text="⭐",
                font=self.app.font_normal,
                text_color="#e63946"
            )
            important_label.pack(side="left", padx=(0, 8))

        title_label = ctk.CTkLabel(
            title_frame, text=record.get("title", "无标题"),
            font=self.app.font_medium
        )
        title_label.pack(side="left")

        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.pack(fill="x", padx=15, pady=(0, 8))

        status_text = self.get_status_text(record.get("completion_status", "pending"))
        percentage = record.get("completion_percentage", 0)

        info_text = f"📅 {record.get('date', '未知日期')}  |  📂 {record.get('type', '其他')}  |  {status_text}  |  📊 {percentage}%  |  🆔 #{record.get('id', 0)}"
        info_label = ctk.CTkLabel(
            info_frame, text=info_text,
            font=self.app.font_small,
            text_color=("gray50", "gray60")
        )
        info_label.pack(side="left")

        content = record.get("content", "无内容")
        preview = content[:100] + "..." if len(content) > 100 else content
        content_label = ctk.CTkLabel(
            card, text=preview,
            font=self.app.font_small,
            justify="left",
            wraplength=600
        )
        content_label.pack(anchor="w", padx=15, pady=(0, 8))

        if record.get("completion_percentage", 0) > 0:
            progress_frame = ctk.CTkFrame(card, fg_color="transparent")
            progress_frame.pack(fill="x", padx=15, pady=(0, 8))

            progress_bar = ctk.CTkProgressBar(
                progress_frame, width=200, height=8,
                corner_radius=4
            )
            progress_bar.pack(side="left")
            progress_bar.set(record.get("completion_percentage", 0) / 100)

            percent_label = ctk.CTkLabel(
                progress_frame, text=f"{record.get('completion_percentage', 0)}%",
                font=self.app.font_small,
                text_color=("gray50", "gray60")
            )
            percent_label.pack(side="left", padx=(10, 0))

        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=(0, 12))

        detail_btn = ctk.CTkButton(
            btn_frame, text="查看详情", width=80, height=30,
            corner_radius=15, font=self.app.font_small,
            fg_color="#1a73e8", command=lambda r=record: DetailDialog(self, self.app, r)
        )
        detail_btn.pack(side="left", padx=(0, 8))


class ListRecordsPanel(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, corner_radius=12, fg_color="transparent")
        self.app = app

        # 标题栏
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", pady=(0, 20))

        title_label = ctk.CTkLabel(
            title_frame, text="📋 所有工作记录",
            font=self.app.font_title
        )
        title_label.pack(side="left")

        total = len(self.app.records)
        count_label = ctk.CTkLabel(
            title_frame, text=f"共 {total} 条记录",
            font=self.app.font_normal,
            text_color=("gray50", "gray60")
        )
        count_label.pack(side="left", padx=(15, 0))

        # 分类标签页
        self.tab_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.tab_frame.pack(fill="x", pady=(0, 15))

        # 创建三个分类按钮
        self.pending_btn = ctk.CTkButton(
            self.tab_frame, text="🟡 未开始", width=120, height=35,
            corner_radius=17, font=self.app.font_medium,
            fg_color="#1a73e8", command=lambda: self.switch_tab("pending")
        )
        self.pending_btn.pack(side="left", padx=(0, 10))

        self.progress_btn = ctk.CTkButton(
            self.tab_frame, text="🔵 进行中", width=120, height=35,
            corner_radius=17, font=self.app.font_medium,
            fg_color="transparent", text_color=("gray50", "gray60"),
            hover_color=("gray90", "gray25"), command=lambda: self.switch_tab("in_progress")
        )
        self.progress_btn.pack(side="left", padx=(0, 10))

        self.completed_btn = ctk.CTkButton(
            self.tab_frame, text="✅ 已完成", width=120, height=35,
            corner_radius=17, font=self.app.font_medium,
            fg_color="transparent", text_color=("gray50", "gray60"),
            hover_color=("gray90", "gray25"), command=lambda: self.switch_tab("completed")
        )
        self.completed_btn.pack(side="left")

        # 操作栏
        action_card = ctk.CTkFrame(
            self, corner_radius=15,
            fg_color=("white", "gray15"),
            border_width=1,
            border_color=("gray90", "gray25")
        )
        action_card.pack(fill="x", pady=(0, 15))

        action_container = ctk.CTkFrame(action_card, fg_color="transparent")
        action_container.pack(fill="x", padx=20, pady=12)

        del_btn = ctk.CTkButton(
            action_container, text="🗑️ 删除选中", width=120, height=38,
            corner_radius=19, font=self.app.font_normal,
            fg_color="#e63946", hover_color="#c1121f",
            command=self.delete_selected
        )
        del_btn.pack(side="right", padx=(5, 0))

        refresh_btn = ctk.CTkButton(
            action_container, text="🔄 刷新", width=100, height=38,
            corner_radius=19, font=self.app.font_normal,
            fg_color="transparent", border_width=1, border_color=("gray70", "gray40"),
            hover_color=("gray90", "gray25"),
            command=self.refresh_list
        )
        refresh_btn.pack(side="right")

        # 列表容器
        self.list_card = ctk.CTkFrame(
            self, corner_radius=15,
            fg_color=("white", "gray15"),
            border_width=1,
            border_color=("gray90", "gray25")
        )
        self.list_card.pack(fill="both", expand=True)

        self.list_frame = ctk.CTkScrollableFrame(
            self.list_card,
            fg_color="transparent"
        )
        self.list_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # 当前选中的标签页
        self.current_tab = "pending"
        self.record_checkboxes = {}

        # 初始化显示
        self.refresh_list()

    def switch_tab(self, tab_name):
        """切换标签页"""
        self.current_tab = tab_name

        # 更新按钮样式
        if tab_name == "pending":
            self.pending_btn.configure(fg_color="#1a73e8", text_color="white")
            self.progress_btn.configure(fg_color="transparent", text_color=("gray50", "gray60"))
            self.completed_btn.configure(fg_color="transparent", text_color=("gray50", "gray60"))
        elif tab_name == "in_progress":
            self.pending_btn.configure(fg_color="transparent", text_color=("gray50", "gray60"))
            self.progress_btn.configure(fg_color="#1a73e8", text_color="white")
            self.completed_btn.configure(fg_color="transparent", text_color=("gray50", "gray60"))
        else:
            self.pending_btn.configure(fg_color="transparent", text_color=("gray50", "gray60"))
            self.progress_btn.configure(fg_color="transparent", text_color=("gray50", "gray60"))
            self.completed_btn.configure(fg_color="#1a73e8", text_color="white")

        self.refresh_list()

    def get_filtered_records(self):
        """根据当前标签页获取筛选后的记录"""
        if self.current_tab == "pending":
            return [r for r in self.app.records if r.get("completion_status") == "pending"]
        elif self.current_tab == "in_progress":
            return [r for r in self.app.records if r.get("completion_status") == "in_progress"]
        else:
            return [r for r in self.app.records if r.get("completion_status") == "completed"]

    def refresh_list(self):
        """刷新列表"""
        for widget in self.list_frame.winfo_children():
            widget.destroy()
        self.record_checkboxes.clear()

        filtered_records = self.get_filtered_records()

        # 显示分类统计信息
        stats_frame = ctk.CTkFrame(self.list_frame, fg_color="transparent")
        stats_frame.pack(fill="x", pady=(0, 10))

        total = len(self.app.records)
        filtered_count = len(filtered_records)

        status_names = {
            "pending": "未开始",
            "in_progress": "进行中",
            "completed": "已完成"
        }

        stats_text = f"📊 {status_names[self.current_tab]} - 共 {filtered_count} 条记录"
        if filtered_count < total:
            stats_text += f" (总计 {total} 条)"

        stats_label = ctk.CTkLabel(
            stats_frame, text=stats_text,
            font=self.app.font_small,
            text_color=("gray50", "gray60")
        )
        stats_label.pack(side="left")

        if not filtered_records:
            empty_label = ctk.CTkLabel(
                self.list_frame, text=f"暂无{status_names[self.current_tab]}的记录",
                font=self.app.font_normal,
                text_color=("gray50", "gray60")
            )
            empty_label.pack(pady=50)
            return

        for record in filtered_records:
            self.create_record_card(record)

    def get_status_text(self, status):
        status_map = {
            "pending": "🟡 未开始",
            "in_progress": "🔵 进行中",
            "completed": "✅ 已完成"
        }
        return status_map.get(status, "🟡 未开始")

    def create_record_card(self, record):
        card = ctk.CTkFrame(
            self.list_frame,
            corner_radius=10,
            border_width=1,
            border_color=("gray85", "gray30"),
            fg_color=("gray98", "gray12")
        )
        card.pack(fill="x", pady=5)

        title_frame = ctk.CTkFrame(card, fg_color="transparent")
        title_frame.pack(fill="x", padx=15, pady=(12, 5))

        check_var = ctk.BooleanVar(value=False)
        checkbox = ctk.CTkCheckBox(
            title_frame, text="", variable=check_var,
            width=20, height=20, corner_radius=4,
            font=self.app.font_small
        )
        checkbox.pack(side="left", padx=(0, 10))
        self.record_checkboxes[record.get("id")] = check_var

        if record.get("important"):
            important_label = ctk.CTkLabel(
                title_frame, text="⭐",
                font=self.app.font_normal,
                text_color="#e63946"
            )
            important_label.pack(side="left", padx=(0, 8))

        title_label = ctk.CTkLabel(
            title_frame, text=record.get("title", "无标题"),
            font=self.app.font_medium
        )
        title_label.pack(side="left")

        status_text = self.get_status_text(record.get("completion_status", "pending"))
        status_colors = {
            "pending": "#f39c12",
            "in_progress": "#3498db",
            "completed": "#27ae60"
        }
        status_color = status_colors.get(record.get("completion_status", "pending"), "#666")

        status_label = ctk.CTkLabel(
            title_frame, text=status_text,
            font=self.app.font_small,
            text_color=status_color
        )
        status_label.pack(side="left", padx=(10, 0))

        edit_btn = ctk.CTkButton(
            title_frame, text="✏️ 编辑", width=70, height=28,
            corner_radius=14, font=self.app.font_small,
            fg_color="transparent", text_color=("#1a73e8", "#5a9eff"),
            border_width=1, border_color=("#1a73e8", "#5a9eff"),
            command=lambda r=record: EditDialog(self, self.app, r, self.refresh_list)
        )
        edit_btn.pack(side="right", padx=(5, 0))

        if record.get("completion_status") != "completed":
            complete_btn = ctk.CTkButton(
                title_frame, text="✓ 完成", width=70, height=28,
                corner_radius=14, font=self.app.font_small,
                fg_color="#27ae60", hover_color="#229954",
                command=lambda r=record: self.mark_as_completed(r)
            )
            complete_btn.pack(side="right", padx=(5, 0))

        percentage = record.get("completion_percentage", 0)
        info_text = f"📅 {record.get('date', '未知日期')}  |  📂 {record.get('type', '其他')}  |  📊 {percentage}%  |  🆔 #{record.get('id', 0)}"
        info_label = ctk.CTkLabel(
            card, text=info_text,
            font=self.app.font_small,
            text_color=("gray50", "gray60")
        )
        info_label.pack(anchor="w", padx=15, pady=(0, 8))

        if percentage > 0:
            progress_bar = ctk.CTkProgressBar(
                card, width=200, height=6,
                corner_radius=3
            )
            progress_bar.pack(anchor="w", padx=15, pady=(0, 8))
            progress_bar.set(percentage / 100)

        content = record.get("content", "无内容")
        preview = content[:100] + "..." if len(content) > 100 else content
        content_label = ctk.CTkLabel(
            card, text=preview,
            font=self.app.font_small,
            justify="left",
            wraplength=600
        )
        content_label.pack(anchor="w", padx=15, pady=(0, 12))

    def mark_as_completed(self, record):
        if messagebox.askyesno("确认", f"确定要将「{record.get('title')}」标记为已完成吗？"):
            record["completion_status"] = "completed"
            record["completion_percentage"] = 100
            record["completion_note"] = f"{datetime.now().strftime('%Y-%m-%d %H:%M')} - 标记为已完成"
            self.app.save_records()
            self.refresh_list()
            messagebox.showinfo("成功", "已标记为完成")

    def delete_selected(self):
        selected_ids = [rid for rid, var in self.record_checkboxes.items() if var.get()]
        if not selected_ids:
            messagebox.showwarning("警告", "请先选择要删除的记录")
            return

        if messagebox.askyesno("确认删除", f"确定要删除选中的 {len(selected_ids)} 条记录吗？\n删除后无法恢复！"):
            self.app.records = [r for r in self.app.records if r.get("id") not in selected_ids]
            for idx, record in enumerate(self.app.records, start=1):
                record["id"] = idx
            self.app.save_records()
            self.refresh_list()
            messagebox.showinfo("成功", f"已删除 {len(selected_ids)} 条记录")


class ProgressPanel(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, corner_radius=12, fg_color="transparent")
        self.app = app

        title_label = ctk.CTkLabel(
            self, text="📊 工作进度看板",
            font=self.app.font_title
        )
        title_label.pack(anchor="w", pady=(0, 20))

        stats_card = ctk.CTkFrame(
            self, corner_radius=15,
            fg_color=("white", "gray15"),
            border_width=1,
            border_color=("gray90", "gray25")
        )
        stats_card.pack(fill="x", pady=(0, 20))

        stats_frame = ctk.CTkFrame(stats_card, fg_color="transparent")
        stats_frame.pack(fill="x", padx=20, pady=20)

        total = len(self.app.records)
        completed = len([r for r in self.app.records if r.get("completion_status") == "completed"])
        in_progress = len([r for r in self.app.records if r.get("completion_status") == "in_progress"])
        pending = len([r for r in self.app.records if r.get("completion_status") == "pending"])

        stat_items = [
            ("📋 总任务数", total, "#1a73e8"),
            ("✅ 已完成", completed, "#34a853"),
            ("🔵 进行中", in_progress, "#fbbc04"),
            ("🟡 未开始", pending, "#ea4335")
        ]

        for i, (label, value, color) in enumerate(stat_items):
            stat_item = ctk.CTkFrame(stats_frame, fg_color="transparent")
            stat_item.pack(side="left", expand=True, fill="both")

            ctk.CTkLabel(
                stat_item, text=label,
                font=self.app.font_medium
            ).pack()

            ctk.CTkLabel(
                stat_item, text=str(value),
                font=self.app.font_large,
                text_color=color
            ).pack()

        overall_percentage = (completed / total * 100) if total > 0 else 0
        overall_frame = ctk.CTkFrame(stats_frame, fg_color="transparent")
        overall_frame.pack(side="left", expand=True, fill="both")

        ctk.CTkLabel(
            overall_frame, text="📊 整体完成率",
            font=self.app.font_medium
        ).pack()

        ctk.CTkLabel(
            overall_frame, text=f"{overall_percentage:.1f}%",
            font=self.app.font_large,
            text_color="#1a73e8"
        ).pack()

        progress_bar = ctk.CTkProgressBar(
            overall_frame, width=150, height=10,
            corner_radius=5
        )
        progress_bar.pack(pady=(5, 0))
        progress_bar.set(overall_percentage / 100)

        category_card = ctk.CTkFrame(
            self, corner_radius=15,
            fg_color=("white", "gray15"),
            border_width=1,
            border_color=("gray90", "gray25")
        )
        category_card.pack(fill="x", pady=(0, 20))

        ctk.CTkLabel(
            category_card, text="📈 分类统计",
            font=self.app.font_medium
        ).pack(anchor="w", padx=20, pady=(15, 10))

        categories = ["开发任务", "会议记录", "文档撰写", "客户沟通", "其他"]

        for cat in categories:
            cat_records = [r for r in self.app.records if r.get("type") == cat]
            cat_total = len(cat_records)
            cat_completed = len([r for r in cat_records if r.get("completion_status") == "completed"])
            cat_percentage = (cat_completed / cat_total * 100) if cat_total > 0 else 0

            cat_frame = ctk.CTkFrame(category_card, fg_color="transparent")
            cat_frame.pack(fill="x", padx=20, pady=(5, 5))

            ctk.CTkLabel(
                cat_frame, text=cat,
                font=self.app.font_normal,
                width=100
            ).pack(side="left")

            ctk.CTkLabel(
                cat_frame, text=f"{cat_completed}/{cat_total}",
                font=self.app.font_small,
                width=60
            ).pack(side="left")

            progress_bar = ctk.CTkProgressBar(
                cat_frame, width=300, height=8,
                corner_radius=4
            )
            progress_bar.pack(side="left", padx=10)
            progress_bar.set(cat_percentage / 100)

            ctk.CTkLabel(
                cat_frame, text=f"{cat_percentage:.1f}%",
                font=self.app.font_small,
                width=50
            ).pack(side="left")

        ongoing_card = ctk.CTkFrame(
            self, corner_radius=15,
            fg_color=("white", "gray15"),
            border_width=1,
            border_color=("gray90", "gray25")
        )
        ongoing_card.pack(fill="both", expand=True)

        ctk.CTkLabel(
            ongoing_card, text="🔄 进行中的任务",
            font=self.app.font_medium
        ).pack(anchor="w", padx=20, pady=(15, 10))

        self.ongoing_list = ctk.CTkScrollableFrame(
            ongoing_card,
            fg_color="transparent",
            height=200
        )
        self.ongoing_list.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.refresh_ongoing_tasks()

    def refresh_ongoing_tasks(self):
        """刷新进行中的任务列表"""
        for widget in self.ongoing_list.winfo_children():
            widget.destroy()

        ongoing_records = [r for r in self.app.records if r.get("completion_status") == "in_progress"]

        if not ongoing_records:
            ctk.CTkLabel(
                self.ongoing_list, text="暂无进行中的任务",
                font=self.app.font_normal,
                text_color=("gray50", "gray60")
            ).pack(pady=20)
        else:
            for record in ongoing_records:
                item_frame = ctk.CTkFrame(self.ongoing_list, fg_color="transparent")
                item_frame.pack(fill="x", pady=5)

                ctk.CTkLabel(
                    item_frame, text=f"📝 {record.get('title', '')}",
                    font=self.app.font_normal
                ).pack(side="left", padx=(0, 10))

                percentage = record.get("completion_percentage", 0)
                progress_bar = ctk.CTkProgressBar(
                    item_frame, width=150, height=6,
                    corner_radius=3
                )
                progress_bar.pack(side="left", padx=10)
                progress_bar.set(percentage / 100)

                ctk.CTkLabel(
                    item_frame, text=f"{percentage}%",
                    font=self.app.font_small
                ).pack(side="left")

                ctk.CTkButton(
                    item_frame, text="更新进度", width=80, height=25,
                    corner_radius=12, font=self.app.font_small,
                    fg_color="#1a73e8",
                    command=lambda r=record: ProgressUpdateDialog(self, self.app, r, self.refresh)
                ).pack(side="right")

    def refresh(self):
        """刷新整个看板"""
        self.app.select_nav_item("progress")


class SettingsPanel(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, corner_radius=12, fg_color="transparent")
        self.app = app

        title_label = ctk.CTkLabel(
            self, text="⚙️ 应用设置",
            font=self.app.font_title
        )
        title_label.pack(anchor="w", pady=(0, 25))

        settings_card = ctk.CTkFrame(
            self, corner_radius=15,
            fg_color=("white", "gray15"),
            border_width=1,
            border_color=("gray90", "gray25")
        )
        settings_card.pack(fill="both", expand=True)

        about_frame = ctk.CTkFrame(settings_card, fg_color="transparent")
        about_frame.pack(fill="x", padx=25, pady=(25, 15))

        ctk.CTkLabel(
            about_frame, text="📌 关于应用",
            font=self.app.font_medium
        ).pack(anchor="w", pady=(0, 10))

        info_text = """工作记录管理系统 v2.0

✨ 主要功能：
• 任务完成情况追踪（未开始/进行中/已完成）
• 进度百分比管理
• 分类查看工作记录
• 进度看板统计
• 分类进度统计
• 支持深色/浅色主题切换
• 数据存储于本地 JSON 文件
• 支持记录的增删改查
• 智能搜索与筛选功能
• 所有窗口自动居中显示"""

        info_label = ctk.CTkLabel(
            about_frame, text=info_text,
            font=self.app.font_normal,
            justify="left"
        )
        info_label.pack(anchor="w")

        separator = ctk.CTkFrame(settings_card, height=1, fg_color=("gray80", "gray30"))
        separator.pack(fill="x", padx=25, pady=15)

        data_frame = ctk.CTkFrame(settings_card, fg_color="transparent")
        data_frame.pack(fill="x", padx=25, pady=(0, 15))

        ctk.CTkLabel(
            data_frame, text="💾 数据管理",
            font=self.app.font_medium
        ).pack(anchor="w", pady=(0, 10))

        btn_container = ctk.CTkFrame(data_frame, fg_color="transparent")
        btn_container.pack(fill="x")

        export_btn = ctk.CTkButton(
            btn_container, text="📁 导出数据 (JSON)", width=160, height=40,
            corner_radius=20, font=self.app.font_normal,
            fg_color="#1a73e8", command=self.export_data
        )
        export_btn.pack(side="left", padx=(0, 15))

        clear_btn = ctk.CTkButton(
            btn_container, text="⚠️ 清空所有数据", width=160, height=40,
            corner_radius=20, font=self.app.font_normal,
            fg_color="#e63946", hover_color="#c1121f", command=self.clear_all
        )
        clear_btn.pack(side="left")

        theme_frame = ctk.CTkFrame(settings_card, fg_color="transparent")
        theme_frame.pack(fill="x", padx=25, pady=(15, 25))

        ctk.CTkLabel(
            theme_frame, text="🎨 外观设置",
            font=self.app.font_medium
        ).pack(anchor="w", pady=(0, 10))

        ctk.CTkLabel(
            theme_frame, text="深色模式切换开关位于左侧导航栏底部",
            font=self.app.font_normal,
            text_color=("gray50", "gray60")
        ).pack(anchor="w")

    def export_data(self):
        if not self.app.records:
            messagebox.showinfo("提示", "暂无数据可导出")
            return
        filename = f"work_records_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.app.records, f, ensure_ascii=False, indent=2)
        messagebox.showinfo("导出成功", f"数据已导出到 {filename}")

    def clear_all(self):
        if messagebox.askyesno("警告", "此操作将删除所有工作记录且不可恢复！\n确定要继续吗？"):
            self.app.records = []
            self.app.save_records()
            messagebox.showinfo("完成", "所有数据已清空")
            self.app.select_nav_item("list")


if __name__ == "__main__":
    app = WorkRecordApp()
    app.mainloop()