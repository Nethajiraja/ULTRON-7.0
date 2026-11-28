import math
import os
import json
import threading
from datetime import datetime
from pathlib import Path
import tkinter as tk

import customtkinter as ctk

try:
    from PIL import Image, ImageTk
except ImportError:
    Image = None
    ImageTk = None

from core.paths import get_data_dir, get_resource_path
from core.brain import ask_ultron
from core.listen import listen
from core.voice import (
    speak,
    get_voices,
    get_voice_settings,
    set_voice,
    set_rate,
    preview_voice
)
from core.system_control import handle_system_command
from core.web_search import should_search_web, search_and_answer

try:
    import psutil
except ImportError:
    psutil = None


# ==========================================
# ULTRON 7.0 THEME
# ==========================================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

BG = "#07090f"
PANEL = "#10131d"
RED = "#ff3038"
RED_DIM = "#8d2029"
TEXT = "#f4eeee"
MUTED = "#9c9298"
GREEN = "#20e889"
AMBER = "#ffc247"


# ==========================================
# MAIN APPLICATION
# ==========================================

class UltronApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("ULTRON 7.0 | Artificial Intelligence")
        self.geometry("1500x900")
        self.minsize(1120, 720)
        self.configure(fg_color=BG)

        # ======================================
        # ULTRON CUSTOM WINDOWS APPLICATION ICON
        # ======================================
        self._window_icon = None

        try:
            icon_path = get_resource_path("assets/ultron.ico")

            if icon_path.is_file():
                # Windows title-bar icon and default icon for this app.
                self.iconbitmap(str(icon_path))
                self.iconbitmap(default=str(icon_path))
                print("ULTRON custom icon loaded successfully")
            else:
                # Fallback to the existing ULTRON core PNG.
                png_icon_path = get_resource_path("assets/ultron_core.png")

                if Image is not None and ImageTk is not None and png_icon_path.is_file():
                    icon_image = Image.open(png_icon_path).convert("RGBA")
                    icon_image.thumbnail((64, 64))
                    self._window_icon = ImageTk.PhotoImage(icon_image)
                    self.iconphoto(True, self._window_icon)
                    print("ULTRON PNG icon loaded successfully")
                else:
                    print("ULTRON icon file not found")

        except Exception as icon_error:
            print("ULTRON icon loading error:", icon_error)

        self.busy = False
        self.animation_angle = 0
        self.core_pil = None
        self.core_photo = None
        self.core_photo_size = None
        self._closing = False

        # User interface settings
        self.ui_settings_file = get_data_dir() / "ui_settings.json"
        self.font_size = 16
        self.chat_message_labels = []
        self.settings_window = None
        self._load_ui_settings()

        self._build_ui()

        self._log("ULTRON 7.0 initialized")
        self._log("Groq AI module ready")
        self._log("Voice module loaded")

        self._set_status("ULTRON ONLINE", GREEN)

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.after(100, self._animate)
        self.after(250, self._refresh_metrics)

    # ======================================
    # PANEL CREATION
    # ======================================

    def _panel(self, parent, title, height=None):

        # FIX: CustomTkinter requires numeric height.
        panel_height = height if height is not None else 1

        frame = ctk.CTkFrame(
            parent,
            fg_color=PANEL,
            corner_radius=12,
            border_width=1,
            border_color=RED_DIM,
            height=panel_height
        )

        if height is not None:
            frame.pack_propagate(False)
            frame.grid_propagate(False)

        ctk.CTkLabel(
            frame,
            text=title.upper(),
            text_color=RED,
            font=("Segoe UI", 13, "bold")
        ).pack(
            anchor="w",
            padx=13,
            pady=(10, 5)
        )

        ctk.CTkFrame(
            frame,
            height=1,
            fg_color=RED_DIM
        ).pack(
            fill="x",
            padx=12,
            pady=(0, 7)
        )

        return frame

    # ======================================
    # BUILD MAIN UI
    # ======================================

    def _build_ui(self):

        # HEADER

        header = ctk.CTkFrame(
            self,
            fg_color="#0d1019",
            corner_radius=0,
            height=82
        )

        header.pack(fill="x")
        header.pack_propagate(False)

        brand = ctk.CTkFrame(
            header,
            fg_color="transparent"
        )

        brand.pack(
            side="left",
            padx=22,
            pady=10
        )

        ctk.CTkLabel(
            brand,
            text="◈ ULTRON",
            text_color=RED,
            font=("Segoe UI", 29, "bold")
        ).pack(anchor="w")

        ctk.CTkLabel(
            brand,
            text="ARTIFICIAL INTELLIGENCE / VERSION 7.0",
            text_color=MUTED,
            font=("Segoe UI", 10)
        ).pack(anchor="w")

        self.header_status = ctk.CTkLabel(
            header,
            text="● SYSTEMS INITIALIZING",
            text_color=AMBER,
            font=("Segoe UI", 12, "bold")
        )

        self.header_status.pack(
            side="right",
            padx=25
        )

        self.settings_button = ctk.CTkButton(
            header,
            text="⚙ SETTINGS",
            width=115,
            height=36,
            fg_color="#351017",
            hover_color="#6f1722",
            border_width=1,
            border_color=RED,
            command=self._open_settings
        )
        self.settings_button.pack(
            side="right",
            padx=(0, 12)
        )

        ctk.CTkLabel(
            header,
            text="AI ASSISTANT  |  SYSTEM  |  TOOLS  |  MEMORY",
            text_color="#d7cbd0",
            font=("Segoe UI", 11, "bold")
        ).pack(
            side="right",
            padx=25
        )

        # BODY

        body = ctk.CTkFrame(
            self,
            fg_color=BG,
            corner_radius=0
        )

        body.pack(
            fill="both",
            expand=True,
            padx=13,
            pady=(12, 8)
        )

        body.grid_columnconfigure(0, weight=0, minsize=270)
        body.grid_columnconfigure(1, weight=1, minsize=470)
        body.grid_columnconfigure(2, weight=0, minsize=285)
        body.grid_rowconfigure(0, weight=1)

        # ==================================
        # LEFT COLUMN
        # ==================================

        left = ctk.CTkFrame(
            body,
            fg_color="transparent"
        )

        left.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 8)
        )

        # SYSTEM STATUS

        status = self._panel(
            left,
            "◉ System Status",
            190
        )

        status.pack(
            fill="x",
            pady=(0, 10)
        )

        self._metric_line(status, "POWER CORE", "100%", GREEN)
        self._metric_line(status, "AI SYSTEM", "ONLINE", GREEN)
        self._metric_line(status, "NETWORK", "READY", GREEN)
        self._metric_line(status, "THREATS", "NONE", GREEN)

        # AI CAPABILITIES

        caps = self._panel(
            left,
            "▤ AI Capabilities",
            235
        )

        caps.pack(
            fill="x",
            pady=(0, 10)
        )

        for name in (
            "LEARNING",
            "ADAPTATION",
            "STRATEGY",
            "SYSTEM CONTROL",
            "WEB INTELLIGENCE"
        ):
            self._capability(caps, name)

        # SYSTEM LOG

        logs = self._panel(
            left,
            "▣ System Log"
        )

        logs.pack(
            fill="both",
            expand=True
        )

        self.log_box = ctk.CTkTextbox(
            logs,
            fg_color="transparent",
            text_color="#d7d0d3",
            font=("Consolas", 10),
            wrap="word",
            activate_scrollbars=True
        )

        self.log_box.pack(
            fill="both",
            expand=True,
            padx=8,
            pady=4
        )

        self.log_box.configure(state="disabled")

        # ==================================
        # CENTER COLUMN
        # ==================================

        center = ctk.CTkFrame(
            body,
            fg_color="transparent"
        )

        center.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=8
        )

        center.grid_rowconfigure(0, weight=0)
        center.grid_rowconfigure(1, weight=1)
        center.grid_columnconfigure(0, weight=1)

        # ULTRON CORE PANEL

        core_panel = ctk.CTkFrame(
            center,
            fg_color="#090a10",
            corner_radius=14,
            border_width=1,
            border_color=RED_DIM,
            height=360
        )

        core_panel.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 10)
        )

        core_panel.grid_propagate(False)

        self.core_canvas = tk.Canvas(
            core_panel,
            bg="#090a10",
            highlightthickness=0,
            height=360
        )

        self.core_canvas.pack(
            fill="both",
            expand=True
        )

        self._load_core_image()

        self.core_canvas.bind(
            "<Configure>",
            lambda event: self._draw_core()
        )

        # CONVERSATION PANEL

        chat = self._panel(
            center,
            "▣ Conversation"
        )

        chat.grid(
            row=1,
            column=0,
            sticky="nsew"
        )

        self.chat_box = ctk.CTkScrollableFrame(
            chat,
            fg_color="transparent"
        )

        self.chat_box.pack(
            fill="both",
            expand=True,
            padx=8,
            pady=5
        )

        # Startup greeting intentionally disabled. ULTRON waits for the user.

        # ==================================
        # RIGHT COLUMN
        # ==================================

        right = ctk.CTkFrame(
            body,
            fg_color="transparent"
        )

        right.grid(
            row=0,
            column=2,
            sticky="nsew",
            padx=(8, 0)
        )

        # GLOBAL NETWORK

        network = self._panel(
            right,
            "⌁ Global Network",
            170
        )

        network.pack(
            fill="x",
            pady=(0, 10)
        )

        ctk.CTkLabel(
            network,
            text="WORLDWIDE NODE STATUS",
            text_color=MUTED,
            font=("Segoe UI", 10)
        ).pack(
            anchor="w",
            padx=14,
            pady=5
        )

        self._metric_line(network, "GROQ API", "CONFIGURED", GREEN)
        self._metric_line(network, "INTERNET", "CHECK ON REQUEST", AMBER)
        self._metric_line(network, "VOICE ENGINE", "READY", GREEN)

        # OBJECTIVE

        objective = self._panel(
            right,
            "◎ Objective",
            115
        )

        objective.pack(
            fill="x",
            pady=(0, 10)
        )

        ctk.CTkLabel(
            objective,
            text="ASSIST  •  AUTOMATE\nCONTROL  •  OPTIMIZE",
            text_color=TEXT,
            font=("Segoe UI", 12, "bold"),
            justify="center"
        ).pack(expand=True)

        # MISSION PROTOCOL

        mission = self._panel(
            right,
            "⌘ Mission Protocol",
            175
        )

        mission.pack(
            fill="x",
            pady=(0, 10)
        )

        for item in (
            "Analyze user request",
            "Process with Groq AI",
            "Execute supported commands",
            "Respond with text / voice"
        ):

            ctk.CTkLabel(
                mission,
                text="✓  " + item,
                text_color="#d8d0d4",
                font=("Segoe UI", 11)
            ).pack(
                anchor="w",
                padx=14,
                pady=4
            )

        # SYSTEM RESOURCES

        power = self._panel(
            right,
            "ϟ System Resources"
        )

        power.pack(
            fill="both",
            expand=True
        )

        self.cpu_label = self._resource_line(power, "CPU")
        self.ram_label = self._resource_line(power, "RAM")
        self.disk_label = self._resource_line(power, "DISK")

        self.clock_label = ctk.CTkLabel(
            power,
            text="",
            text_color=MUTED,
            font=("Consolas", 10)
        )

        self.clock_label.pack(
            anchor="w",
            padx=14,
            pady=12
        )

        # ==================================
        # BOTTOM CONTROLS
        # ==================================

        bottom = ctk.CTkFrame(
            self,
            fg_color="#0e111a",
            corner_radius=12,
            border_width=1,
            border_color=RED_DIM
        )

        bottom.pack(
            fill="x",
            padx=15,
            pady=(0, 13)
        )

        self._nav_button(
            bottom,
            "⌂ HOME",
            self._new_chat
        )

        self._nav_button(
            bottom,
            "▤ CLEAR",
            self._new_chat
        )

        self.entry = ctk.CTkEntry(
            bottom,
            placeholder_text="Message ULTRON...",
            height=46,
            font=("Segoe UI", self.font_size),
            fg_color="#17131a",
            border_color=RED_DIM
        )

        self.entry.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(10, 6),
            pady=10
        )

        self.entry.bind(
            "<Return>",
            lambda event: self.send_message()
        )

        self.mic_button = ctk.CTkButton(
            bottom,
            text="🎙 VOICE",
            width=105,
            height=46,
            fg_color="#351017",
            hover_color="#6f1722",
            border_width=1,
            border_color=RED,
            command=self.start_voice
        )

        self.mic_button.pack(
            side="left",
            padx=5,
            pady=10
        )

        self.send_button = ctk.CTkButton(
            bottom,
            text="➤ SEND",
            width=105,
            height=46,
            fg_color="#a91f2a",
            hover_color="#e02b36",
            command=self.send_message
        )

        self.send_button.pack(
            side="left",
            padx=(5, 12),
            pady=10
        )
            # ======================================
    # UI HELPER FUNCTIONS
    # ======================================

    def _metric_line(self, parent, name, value, color):

        row = ctk.CTkFrame(
            parent,
            fg_color="transparent"
        )

        row.pack(
            fill="x",
            padx=13,
            pady=3
        )

        ctk.CTkLabel(
            row,
            text=name,
            text_color="#c9c0c5",
            font=("Segoe UI", 10)
        ).pack(side="left")

        ctk.CTkLabel(
            row,
            text=value,
            text_color=color,
            font=("Segoe UI", 10, "bold")
        ).pack(side="right")

    def _capability(self, parent, name):

        row = ctk.CTkFrame(
            parent,
            fg_color="transparent"
        )

        row.pack(
            fill="x",
            padx=12,
            pady=5
        )

        ctk.CTkLabel(
            row,
            text=name,
            width=112,
            anchor="w",
            text_color="#d7cdd1",
            font=("Segoe UI", 9, "bold")
        ).pack(side="left")

        bar = ctk.CTkProgressBar(
            row,
            height=7,
            progress_color=RED,
            fg_color="#3b2027"
        )

        bar.pack(
            side="left",
            fill="x",
            expand=True,
            padx=5
        )

        bar.set(1.0)

    def _resource_line(self, parent, name):

        row = ctk.CTkFrame(
            parent,
            fg_color="transparent"
        )

        row.pack(
            fill="x",
            padx=12,
            pady=8
        )

        ctk.CTkLabel(
            row,
            text=name,
            width=48,
            anchor="w",
            text_color="#d7cdd1",
            font=("Segoe UI", 10, "bold")
        ).pack(side="left")

        value = ctk.CTkLabel(
            row,
            text="--",
            text_color=GREEN,
            font=("Consolas", 11)
        )

        value.pack(side="right")

        return value

    def _nav_button(self, parent, text, command):

        ctk.CTkButton(
            parent,
            text=text,
            width=90,
            height=42,
            fg_color="#21131a",
            hover_color="#51202a",
            border_width=1,
            border_color=RED_DIM,
            command=command
        ).pack(
            side="left",
            padx=6,
            pady=10
        )

    # ======================================
    # SETTINGS
    # ======================================

    def _load_ui_settings(self):

        try:
            if self.ui_settings_file.exists():

                with open(
                    self.ui_settings_file,
                    "r",
                    encoding="utf-8"
                ) as file:
                    settings = json.load(file)

                self.font_size = int(
                    settings.get("font_size", 16)
                )

            self.font_size = min(
                18,
                max(12, self.font_size)
            )

        except Exception as error:
            print("UI Settings Load Error:", error)
            self.font_size = 16

    def _save_ui_settings(self):

        try:
            self.ui_settings_file.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            with open(
                self.ui_settings_file,
                "w",
                encoding="utf-8"
            ) as file:
                json.dump(
                    {"font_size": self.font_size},
                    file,
                    indent=4
                )

        except Exception as error:
            self._log(f"Settings save error: {error}")

    def _apply_font_size(self, value):

        try:
            self.font_size = int(value)

            for label in self.chat_message_labels:
                label.configure(
                    font=("Segoe UI", self.font_size)
                )

            self.entry.configure(
                font=("Segoe UI", self.font_size)
            )

            self._save_ui_settings()

            self._log(
                f"Chat font size changed to {self.font_size}"
            )

        except Exception as error:
            self._log(f"Font setting error: {error}")

    def _open_settings(self):

        if (
            self.settings_window is not None
            and self.settings_window.winfo_exists()
        ):
            self.settings_window.focus()
            return

        window = ctk.CTkToplevel(self)
        self.settings_window = window

        window.title("ULTRON 7.0 | Settings")
        window.geometry("470x590")
        window.resizable(False, False)
        window.configure(fg_color=BG)
        window.transient(self)

        ctk.CTkLabel(
            window,
            text="⚙ ULTRON SETTINGS",
            text_color=RED,
            font=("Segoe UI", 23, "bold")
        ).pack(pady=(22, 5))

        ctk.CTkLabel(
            window,
            text="PERSONALIZE YOUR ULTRON EXPERIENCE",
            text_color=MUTED,
            font=("Segoe UI", 10)
        ).pack(pady=(0, 20))

        # FONT SIZE SECTION

        font_frame = ctk.CTkFrame(
            window,
            fg_color=PANEL,
            corner_radius=10,
            border_width=1,
            border_color=RED_DIM
        )

        font_frame.pack(
            fill="x",
            padx=20,
            pady=10
        )

        ctk.CTkLabel(
            font_frame,
            text="CHAT FONT SIZE",
            text_color=RED,
            font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", padx=15, pady=(12, 5))

        font_options = {
            "Small - 12": 12,
            "Medium - 14": 14,
            "Large - 16": 16,
            "Extra Large - 18": 18
        }

        selected_font = next(
            (
                name for name, size in font_options.items()
                if size == self.font_size
            ),
            "Large - 16"
        )

        self.font_menu = ctk.CTkOptionMenu(
            font_frame,
            values=list(font_options.keys()),
            width=260,
            fg_color="#351017",
            button_color="#a91f2a",
            button_hover_color="#e02b36",
            command=lambda choice: self._apply_font_size(
                font_options[choice]
            )
        )

        self.font_menu.set(selected_font)

        self.font_menu.pack(
            padx=15,
            pady=(5, 15),
            anchor="w"
        )

        # VOICE SECTION

        voice_frame = ctk.CTkFrame(
            window,
            fg_color=PANEL,
            corner_radius=10,
            border_width=1,
            border_color=RED_DIM
        )

        voice_frame.pack(
            fill="x",
            padx=20,
            pady=10
        )

        ctk.CTkLabel(
            voice_frame,
            text="VOICE SELECTION",
            text_color=RED,
            font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", padx=15, pady=(12, 5))

        voices = get_voices()

        self.voice_map = {
            voice["name"]: voice["id"]
            for voice in voices
        }

        voice_names = list(self.voice_map.keys())

        if not voice_names:
            voice_names = ["No Windows voices found"]

        current_voice = get_voice_settings().get("voice_id")

        selected_voice = next(
            (
                name for name, voice_id in self.voice_map.items()
                if voice_id == current_voice
            ),
            voice_names[0]
        )

        self.voice_menu = ctk.CTkOptionMenu(
            voice_frame,
            values=voice_names,
            width=360,
            fg_color="#351017",
            button_color="#a91f2a",
            button_hover_color="#e02b36",
            command=self._on_voice_selected
        )

        self.voice_menu.set(selected_voice)

        self.voice_menu.pack(
            padx=15,
            pady=(5, 12),
            anchor="w"
        )

        if not voices:
            self.voice_menu.configure(state="disabled")

        # SPEAKING SPEED

        ctk.CTkLabel(
            voice_frame,
            text="SPEAKING SPEED",
            text_color="#d7cbd0",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w", padx=15)

        current_rate = get_voice_settings().get("rate", 165)

        self.speed_value_label = ctk.CTkLabel(
            voice_frame,
            text=f"{current_rate} WPM",
            text_color=GREEN,
            font=("Consolas", 11)
        )

        self.speed_value_label.pack(
            anchor="e",
            padx=18
        )

        self.speed_slider = ctk.CTkSlider(
            voice_frame,
            from_=100,
            to=250,
            number_of_steps=30,
            width=350,
            progress_color=RED,
            button_color=RED,
            button_hover_color="#ff6970",
            command=self._on_speed_changed
        )

        self.speed_slider.set(current_rate)

        self.speed_slider.pack(
            padx=15,
            pady=(5, 15)
        )

        # PREVIEW BUTTON

        self.preview_button = ctk.CTkButton(
            voice_frame,
            text="▶ PREVIEW VOICE",
            height=38,
            fg_color="#351017",
            hover_color="#6f1722",
            border_width=1,
            border_color=RED,
            command=self._preview_voice
        )

        self.preview_button.pack(
            padx=15,
            pady=(0, 15),
            fill="x"
        )

        ctk.CTkLabel(
            window,
            text="Settings are saved automatically.",
            text_color=MUTED,
            font=("Segoe UI", 10)
        ).pack(pady=15)

    def _on_voice_selected(self, voice_name):

        voice_id = self.voice_map.get(voice_name)

        if voice_id and set_voice(voice_id):
            self._log(f"Voice changed to {voice_name}")

    def _on_speed_changed(self, value):

        rate = int(value)

        set_rate(rate)

        self.speed_value_label.configure(
            text=f"{rate} WPM"
        )

    def _preview_voice(self):

        if self.busy:
            self._log("Wait until current request finishes")
            return

        self.preview_button.configure(
            state="disabled",
            text="PLAYING..."
        )

        def worker():

            try:
                preview_voice()

            finally:
                try:
                    self.after(
                        0,
                        lambda: self.preview_button.configure(
                            state="normal",
                            text="▶ PREVIEW VOICE"
                        )
                    )
                except (RuntimeError, tk.TclError):
                    pass

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    # ======================================
    # CENTRAL ULTRON IMAGE
    # ======================================

    def _load_core_image(self):

        if Image is None or ImageTk is None:
            self.core_pil = None
            self._log("Pillow not installed; using text core")
            return

        image_path = get_resource_path("assets/ultron_core.png")

        if image_path.is_file():

            try:
                self.core_pil = Image.open(
                    image_path
                ).convert("RGBA")

                self._log("ULTRON core image loaded")

            except Exception as exc:

                self.core_pil = None
                self._log(
                    f"Core image could not be loaded: {exc}"
                )

        else:
            self.core_pil = None
            self._log("Core image not found; using text core")

    def _draw_core(self):

        if not hasattr(self, "core_canvas") or self._closing:
            return

        canvas = self.core_canvas
        canvas.delete("all")

        width = max(canvas.winfo_width(), 400)
        height = max(canvas.winfo_height(), 300)

        center_x = width // 2
        center_y = height // 2 - 5

        # HOLOGRAPHIC RINGS

        for radius, line_width, color in (
            (145, 2, RED),
            (158, 1, "#7f202a"),
            (174, 1, "#4b1b25")
        ):

            canvas.create_oval(
                center_x - radius,
                center_y - radius,
                center_x + radius,
                center_y + radius,
                outline=color,
                width=line_width
            )

        # ROTATING RADAR MARKS

        for index in range(48):

            angle = (
                index * 7.5 + self.animation_angle
            ) * math.pi / 180

            radius_start = 164

            radius_end = (
                174 if index % 4 == 0 else 169
            )

            canvas.create_line(
                center_x + math.cos(angle) * radius_start,
                center_y + math.sin(angle) * radius_start,
                center_x + math.cos(angle) * radius_end,
                center_y + math.sin(angle) * radius_end,
                fill=RED if index % 4 == 0 else "#64202a",
                width=2
            )

        # CENTRAL HELMET IMAGE

        if self.core_pil is not None:

            image_size = max(
                1,
                min(330, width - 30, height - 25)
            )

            if self.core_photo_size != image_size:

                resized = self.core_pil.copy()

                resized.thumbnail(
                    (image_size, image_size)
                )

                self.core_photo = ImageTk.PhotoImage(
                    resized
                )

                self.core_photo_size = image_size

            canvas.create_image(
                center_x,
                center_y,
                image=self.core_photo,
                anchor="center"
            )

        else:

            canvas.create_text(
                center_x,
                center_y,
                text="ULTRON\nCORE",
                fill=RED,
                font=("Segoe UI", 34, "bold"),
                justify="center"
            )

        canvas.create_text(
            center_x,
            height - 18,
            text="ULTRON 7.0 • THERE ARE NO STRINGS ON ME.",
            fill="#ff6970",
            font=("Consolas", 10, "bold")
        )

    # ======================================
    # ANIMATION
    # ======================================

    def _animate(self):

        if self._closing:
            return

        self.animation_angle = (
            self.animation_angle + 2
        ) % 360

        self._draw_core()

        self.after(80, self._animate)    # ======================================
    # STATUS AND SYSTEM LOG
    # ======================================

    def _set_status(self, text, color):

        self.header_status.configure(
            text="● " + text,
            text_color=color
        )

    def _log(self, message):

        timestamp = datetime.now().strftime(
            "%H:%M:%S"
        )

        line = f"{timestamp}  ▸  {message}\n"

        if hasattr(self, "log_box"):

            self.log_box.configure(
                state="normal"
            )

            self.log_box.insert(
                "end",
                line
            )

            self.log_box.see("end")

            self.log_box.configure(
                state="disabled"
            )

    # ======================================
    # CHAT MESSAGE DISPLAY
    # ======================================

    def _add_message(self, sender, message, kind):

        color = (
            RED if kind == "ai"
            else "#ba8cff"
        )

        card_color = (
            "#17121a" if kind == "ai"
            else "#101827"
        )

        border_color = (
            "#54202a" if kind == "ai"
            else "#26344b"
        )

        card = ctk.CTkFrame(
            self.chat_box,
            fg_color=card_color,
            corner_radius=9,
            border_width=1,
            border_color=border_color
        )

        card.pack(
            fill="x",
            padx=5,
            pady=5
        )

        ctk.CTkLabel(
            card,
            text=sender,
            text_color=color,
            font=("Segoe UI", 10, "bold")
        ).pack(
            anchor="w",
            padx=10,
            pady=(7, 0)
        )

        message_label = ctk.CTkLabel(
            card,
            text=str(message),
            text_color=TEXT,
            font=("Segoe UI", self.font_size),
            wraplength=650,
            justify="left"
        )

        message_label.pack(
            anchor="w",
            fill="x",
            padx=10,
            pady=(3, 8)
        )

        self.chat_message_labels.append(message_label)

        self.chat_box.after(
            50,
            lambda: self.chat_box._parent_canvas.yview_moveto(1.0)
        )

    # ======================================
    # SEND MESSAGE
    # ======================================

    def send_message(
        self,
        speak_response=False,
        message=None
    ):

        if self.busy:
            return

        user_text = (
            message if message is not None
            else self.entry.get()
        ).strip()

        if not user_text:
            return

        if message is None:
            self.entry.delete(0, "end")

        self._add_message(
            "YOU",
            user_text,
            "user"
        )

        self._log("User request received")

        self.busy = True

        self._set_status(
            "ULTRON THINKING",
            AMBER
        )

        self._set_controls(False)

        threading.Thread(
            target=self._process_request,
            args=(user_text, speak_response),
            daemon=True
        ).start()

    # ======================================
    # AI PROCESSING
    # ======================================

    def _process_request(self, user_text, speak_response):

        try:
            # 1. Check system commands first
            response = handle_system_command(user_text)

            # 2. If not a system command, decide AI or web search
            if response is None:

                if should_search_web(user_text):

                    # Update UI status safely
                    self.after(
                        0,
                        lambda: self._set_status(
                            "ULTRON SEARCHING WEB",
                            AMBER
                        )
                    )

                    response = search_and_answer(user_text)

                else:
                    # Normal AI conversation
                    response = ask_ultron(user_text)

            response = str(response)

            # Speak EVERY successful ULTRON response, not only short answers.
            # This applies to typed questions and microphone conversations.
            auto_voice = not response.startswith("AI Error:")

        except Exception as exc:
            response = f"AI Error: {exc}"
            auto_voice = False

        # 3. Display response in the UI
        try:
            self.after(
                0,
                lambda result=response, voice=auto_voice:
                    self._show_response(result, voice)
            )

        except RuntimeError:
            pass

    # ======================================
    # DISPLAY AI RESPONSE
    # ======================================

    
    def _show_response(self, response, speak_response=True):
    
        if self._closing:
            return
    
        self._add_message(
            "ULTRON",
            response,
            "ai"
        )
    
        self._log("Response generated")
    
        # Speak every AI response
        if (
            speak_response
            and not str(response).startswith("ULTRON Error:")
            and not str(response).startswith("AI Error:")
        ):
    
            self._set_status(
                "ULTRON SPEAKING",
                RED
            )
    
            threading.Thread(
                target=self._speak_worker,
                args=(response,),
                daemon=True
            ).start()
    
        else:
            self._finish_request()
    
    
        # ======================================
        # TEXT TO SPEECH
        # ======================================
    
    def _speak_worker(self, response):

        try:
            speak(response)

        except Exception as exc:

            error_text = str(exc)

            try:
                self.after(
                    0,
                    lambda message=error_text:
                        self._log(
                            f"Voice output error: {message}"
                        )
                )

            except RuntimeError:
                pass

        finally:

            try:
                self.after(
                    0,
                    self._finish_request
                )

            except RuntimeError:
                pass

    # ======================================
    # FINISH REQUEST
    # ======================================

    def _finish_request(self):

        if self._closing:
            return

        self.busy = False

        self._set_controls(True)

        self._set_status(
            "ULTRON ONLINE",
            GREEN
        )

    def _set_controls(self, enabled):

        state = (
            "normal" if enabled
            else "disabled"
        )

        self.entry.configure(state=state)
        self.send_button.configure(state=state)
        self.mic_button.configure(state=state)

    # ======================================
    # VOICE INPUT
    # ======================================

    def start_voice(self):

        if self.busy:
            return

        self.busy = True

        self._set_controls(False)

        self._set_status(
            "ULTRON LISTENING",
            RED
        )

        self._log("Microphone capture started")

        threading.Thread(
            target=self._listen_worker,
            daemon=True
        ).start()

    def _listen_worker(self):

        try:

            recognized_text = listen()

            self.after(
                0,
                lambda result=recognized_text:
                    self._voice_result(result)
            )

        except Exception as exc:

            error_text = str(exc)

            try:
                self.after(
                    0,
                    lambda message=error_text:
                        self._voice_error(message)
                )

            except RuntimeError:
                pass

    def _voice_result(self, result):

        if self._closing:
            return

        if not result:

            self._log("No speech recognized")

            self._add_message(
                "ULTRON",
                "I couldn't understand. Please try again.",
                "ai"
            )

            self._finish_request()
            return

        self.busy = False
        self._set_controls(True)

        self.send_message(
            speak_response=True,
            message=str(result)
        )

    def _voice_error(self, error):

        if self._closing:
            return

        self._add_message(
            "ULTRON",
            f"Voice error: {error}",
            "ai"
        )

        self._log("Voice capture failed")

        self._finish_request()

    # ======================================
    # NEW CHAT
    # ======================================

    def _new_chat(self):
        """Clear the visible chat and start a fresh UI session."""
        if self.busy:
            self._log("Please wait until the current request finishes")
            return

        for widget in self.chat_box.winfo_children():
            widget.destroy()

        self.chat_message_labels.clear()
        self._add_message(
            "ULTRON",
            "New session started. How can I help?",
            "ai"
        )
        self._log("New chat session started (previous saved history is unchanged)")
        self._set_status("ULTRON ONLINE", GREEN)

    def _refresh_metrics(self):

        if self._closing:
            return

        try:

            if psutil is not None:

                self.cpu_label.configure(
                    text=f"{psutil.cpu_percent()}%"
                )

                self.ram_label.configure(
                    text=f"{psutil.virtual_memory().percent}%"
                )

                # Windows system drive

                system_drive = os.environ.get(
                    "SystemDrive",
                    "C:"
                )

                disk_path = system_drive + "\\"

                self.disk_label.configure(
                    text=f"{psutil.disk_usage(disk_path).percent}%"
                )

            else:

                self.cpu_label.configure(text="N/A")
                self.ram_label.configure(text="N/A")
                self.disk_label.configure(text="N/A")

            self.clock_label.configure(
                text=datetime.now().strftime(
                    "%d %b %Y   %H:%M:%S"
                )
            )

        except Exception as exc:

            self._log(
                f"Metrics update warning: {exc}"
            )

        self.after(
            2000,
            self._refresh_metrics
        )

    # ======================================
    # CLOSE APPLICATION
    # ======================================

    def _on_close(self):

        self._closing = True
        try:
            self.quit()
        except Exception:
            pass
        self.destroy()


def run_desktop_app():
    app = UltronApp()
    app.mainloop()


# ==========================================
# START ULTRON 7.0
# ==========================================

if __name__ == "__main__":
    run_desktop_app()