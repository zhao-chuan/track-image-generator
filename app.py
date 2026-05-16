# -*- coding: utf-8 -*-
"""
主应用模块。

包含 App 类，负责 UI 构建、菜单管理、文件操作、导出功能和所有用户交互逻辑。
"""

import sys, os
import tkinter as tk
from tkinter import ttk, filedialog, colorchooser, messagebox
from tkinter.scrolledtext import ScrolledText
import matplotlib
matplotlib.use('TkAgg')
from matplotlib import image as mpimg

for key in list(os.environ.keys()):
    if key.upper() == 'MPLBACKEND':
        del os.environ[key]

from .config import setup_chinese_font, _get_tkfont
from .utils import load_points, compute_distance_elevation, export_to_gpx, export_to_kml
from .layers import ElevationLayer, TrackLayer, ImageLayer
from .canvas_engine import CanvasEngine
from .layer_control import LayerControlPanel, CollapsibleSection

setup_chinese_font()


class App:
    def __init__(self, root):
        self.root = root
        root.title("徒步轨迹分析工具 V2.0 beta - Tkinter Canvas 引擎")
        root.geometry("1450x750")

        self.points = None
        self.current_file = None
        self.bg_color = '#FFFFFF'
        self.bg_color_hex = tk.StringVar(value='#FFFFFF')
        self.bg_color_hex.trace('w', lambda *a: self._on_color_hex_changed(self.bg_color_hex, 'bg_color', 'bg_color_btn'))
        self.bg_transparent = tk.BooleanVar(value=True)
        self.line_color = '#3366CC'
        self.line_color_hex = tk.StringVar(value='#3366CC')
        self.line_color_hex.trace('w', lambda *a: self._on_color_hex_changed(self.line_color_hex, 'line_color', 'line_color_btn'))
        self.tick_color = '#000000'
        self.tick_color_hex = tk.StringVar(value='#000000')
        self.tick_color_hex.trace('w', lambda *a: self._on_color_hex_changed(self.tick_color_hex, 'tick_color', 'tick_color_btn'))
        self.title_color = '#000000'
        self.title_color_hex = tk.StringVar(value='#000000')
        self.title_color_hex.trace('w', lambda *a: self._on_color_hex_changed(self.title_color_hex, 'title_color', 'title_color_btn'))
        self.label_color = '#000000'
        self.label_color_hex = tk.StringVar(value='#000000')
        self.label_color_hex.trace('w', lambda *a: self._on_color_hex_changed(self.label_color_hex, 'label_color', 'label_color_btn'))
        self.fill_enabled = tk.BooleanVar(value=False)
        self.fill_type = tk.StringVar(value='solid')
        self.fill_color = '#3366FF'
        self.fill_color_hex = tk.StringVar(value='#3366FF')
        self.fill_color_hex.trace('w', lambda *a: self._on_color_hex_changed(self.fill_color_hex, 'fill_color', 'fill_color_btn'))
        self.fill_alpha = tk.StringVar(value='50')
        self.fill_alpha.trace('w', lambda *a: self._validate_range_var(self.fill_alpha, 0, 100, '透明度'))
        self.fill_grad_angle = tk.StringVar(value='0')
        self.fill_grad_angle.trace('w', lambda *a: self.schedule_redraw())
        self.fill_grad_stops = [
            {'color': '#3366FF', 'position': 0},
            {'color': '#FF6666', 'position': 100}
        ]
        self.fill_grad_smoothness = tk.StringVar(value='5')
        self.fill_grad_smoothness.trace('w', lambda *a: self._validate_range_var(self.fill_grad_smoothness, 0, 10, '渐变平滑度'))
        self.bar_mode = tk.BooleanVar(value=False)
        self.bar_density = tk.StringVar(value='5')
        self.bar_density.trace('w', lambda *a: self.schedule_redraw())
        self.bar_gap_auto = tk.BooleanVar(value=True)
        self.bar_gap_auto.trace('w', lambda *a: self._toggle_gap_ui())
        self.bar_gap_px = tk.StringVar(value='3')
        self.bar_gap_px.trace('w', lambda *a: self.schedule_redraw())
        self.bar_fill_mode = tk.StringVar(value='gradient')
        self.bar_fill_mode.trace('w', lambda *a: self.schedule_redraw())
        self.xtick_color = '#000000'
        self.xtick_color_hex = tk.StringVar(value='#000000')
        self.xtick_color_hex.trace('w', lambda *a: self._on_color_hex_changed(self.xtick_color_hex, 'xtick_color', 'xtick_color_btn'))
        self.xtick_alpha = tk.StringVar(value='0')
        self.xtick_alpha.trace('w', lambda *a: self._validate_range_var(self.xtick_alpha, 0, 100, '透明度'))
        self.ytick_color = '#000000'
        self.ytick_color_hex = tk.StringVar(value='#000000')
        self.ytick_color_hex.trace('w', lambda *a: self._on_color_hex_changed(self.ytick_color_hex, 'ytick_color', 'ytick_color_btn'))
        self.ytick_alpha = tk.StringVar(value='0')
        self.ytick_alpha.trace('w', lambda *a: self._validate_range_var(self.ytick_alpha, 0, 100, '透明度'))
        self.spine_top_color = '#000000'
        self.spine_top_color_hex = tk.StringVar(value='#000000')
        self.spine_top_color_hex.trace('w', lambda *a: self._on_color_hex_changed(self.spine_top_color_hex, 'spine_top_color', 'spine_top_color_btn'))
        self.spine_top_alpha = tk.StringVar(value='0')
        self.spine_top_alpha.trace('w', lambda *a: self._validate_range_var(self.spine_top_alpha, 0, 100, '透明度'))
        self.spine_bottom_color = '#000000'
        self.spine_bottom_color_hex = tk.StringVar(value='#000000')
        self.spine_bottom_color_hex.trace('w', lambda *a: self._on_color_hex_changed(self.spine_bottom_color_hex, 'spine_bottom_color', 'spine_bottom_color_btn'))
        self.spine_bottom_alpha = tk.StringVar(value='0')
        self.spine_bottom_alpha.trace('w', lambda *a: self._validate_range_var(self.spine_bottom_alpha, 0, 100, '透明度'))
        self.spine_left_color = '#000000'
        self.spine_left_color_hex = tk.StringVar(value='#000000')
        self.spine_left_color_hex.trace('w', lambda *a: self._on_color_hex_changed(self.spine_left_color_hex, 'spine_left_color', 'spine_left_color_btn'))
        self.spine_left_alpha = tk.StringVar(value='0')
        self.spine_left_alpha.trace('w', lambda *a: self._validate_range_var(self.spine_left_alpha, 0, 100, '透明度'))
        self.spine_right_color = '#000000'
        self.spine_right_color_hex = tk.StringVar(value='#000000')
        self.spine_right_color_hex.trace('w', lambda *a: self._on_color_hex_changed(self.spine_right_color_hex, 'spine_right_color', 'spine_right_color_btn'))
        self.spine_right_alpha = tk.StringVar(value='0')
        self.spine_right_alpha.trace('w', lambda *a: self._validate_range_var(self.spine_right_alpha, 0, 100, '透明度'))
        self.grid_mode = tk.StringVar(value='auto')
        self.grid_mode.trace('w', lambda *a: self.schedule_redraw())
        self.show_border = tk.BooleanVar(value=False)
        self.show_border.trace('w', lambda *a: self.schedule_redraw())
        self.show_axis = tk.BooleanVar(value=True)
        self.show_axis.trace('w', lambda *a: self.schedule_redraw())
        self.show_axis_arrows = tk.BooleanVar(value=True)
        self.show_axis_arrows.trace('w', lambda *a: self.schedule_redraw())
        self.axis_x_color = '#000000'
        self.axis_x_color_hex = tk.StringVar(value='#000000')
        self.axis_x_color_hex.trace('w', lambda *a: self._on_color_hex_changed(self.axis_x_color_hex, 'axis_x_color', 'axis_x_color_btn'))
        self.axis_y_color = '#000000'
        self.axis_y_color_hex = tk.StringVar(value='#000000')
        self.axis_y_color_hex.trace('w', lambda *a: self._on_color_hex_changed(self.axis_y_color_hex, 'axis_y_color', 'axis_y_color_btn'))
        self.axis_x_alpha = tk.StringVar(value='0')
        self.axis_x_alpha.trace('w', lambda *a: self._validate_range_var(self.axis_x_alpha, 0, 100, '透明度'))
        self.axis_y_alpha = tk.StringVar(value='0')
        self.axis_y_alpha.trace('w', lambda *a: self._validate_range_var(self.axis_y_alpha, 0, 100, '透明度'))
        self.line_alpha = tk.StringVar(value='0')
        self.line_alpha.trace('w', lambda *a: self._validate_range_var(self.line_alpha, 0, 100, '透明度'))
        self.tick_alpha = tk.StringVar(value='50')
        self.tick_alpha.trace('w', lambda *a: self._validate_range_var(self.tick_alpha, 0, 100, '透明度'))
        self.title_alpha = tk.StringVar(value='0')
        self.title_alpha.trace('w', lambda *a: self._validate_range_var(self.title_alpha, 0, 100, '透明度'))
        self.label_alpha = tk.StringVar(value='0')
        self.label_alpha.trace('w', lambda *a: self._validate_range_var(self.label_alpha, 0, 100, '透明度'))
        self.title_size_var = tk.StringVar(value='14')
        self.xlabel_size_var = tk.StringVar(value='12')
        self.ylabel_size_var = tk.StringVar(value='12')
        self.xticklabel_size_var = tk.StringVar(value='10')
        self.yticklabel_size_var = tk.StringVar(value='10')
        self.show_xtick_var = tk.BooleanVar(value=True)
        self.show_ytick_var = tk.BooleanVar(value=True)
        self.redraw_job = None

        self.line_show_var = tk.BooleanVar(value=True)

        self.track_color = '#FF6633'
        self.track_color_hex = tk.StringVar(value='#FF6633')
        self.track_width_var = tk.StringVar(value='2.0')
        self.track_bg_color = '#FFFFFF'
        self.track_bg_color_hex = tk.StringVar(value='#FFFFFF')
        self.track_bg_transparent = tk.BooleanVar(value=True)

        self.track_grad_enabled = tk.BooleanVar(value=False)
        self.track_grad_stops = [
            {'color': '#00CC00', 'position': 0},
            {'color': '#FFCC00', 'position': 50},
            {'color': '#FF3300', 'position': 100}
        ]
        self.track_grad_smoothness = tk.StringVar(value='5')
        self.track_grad_smoothness.trace('w', lambda *a: self._sync_track_grad())

        self.show_title_var = tk.BooleanVar(value=True)
        self.title_text_var = tk.StringVar(value='海拔剖面图')
        self.show_xlabel_var = tk.BooleanVar(value=True)
        self.xlabel_text_var = tk.StringVar(value='距离 (km)')
        self.show_ylabel_var = tk.BooleanVar(value=True)
        self.ylabel_text_var = tk.StringVar(value='海拔 (m)')

        toolbar = ttk.Frame(root)
        toolbar.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        ttk.Button(toolbar, text="打开文件", command=self.open_file).pack(side=tk.LEFT, padx=5)
        self.file_label = ttk.Label(toolbar, text="未加载文件", width=50)
        self.file_label.pack(side=tk.LEFT, padx=10)
        ttk.Button(toolbar, text="导出", command=self.export_dialog).pack(side=tk.RIGHT, padx=5)
        ttk.Button(toolbar, text="全部重绘", command=self.redraw_canvas).pack(side=tk.RIGHT, padx=5)

        main = ttk.Frame(root)
        main.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        left = ttk.Frame(main, width=280)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))
        left.pack_propagate(False)

        self.left_content = ttk.Frame(left)
        self.left_content.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.left_canvas = tk.Canvas(self.left_content, borderwidth=0, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.left_content, orient="vertical", command=self.left_canvas.yview)
        self.left_inner = ttk.Frame(self.left_canvas)
        self.left_inner.bind("<Configure>", lambda e: self.left_canvas.configure(scrollregion=self.left_canvas.bbox("all")))
        self.left_canvas.bind("<Configure>", self._on_left_canvas_configure)
        self.left_canvas.create_window((0, 0), window=self.left_inner, anchor="nw", tags="inner_frame")
        self.left_canvas.configure(yscrollcommand=scrollbar.set)
        self.left_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def on_mousewheel(event):
            self.left_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        self.left_canvas.bind("<Enter>", lambda e: self.left_canvas.bind_all("<MouseWheel>", on_mousewheel))
        self.left_canvas.bind("<Leave>", lambda e: self.left_canvas.unbind_all("<MouseWheel>"))

        self.log = ScrolledText(left, height=5, state='disabled')
        self.log.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=(0, 5))

        right_container = ttk.Frame(main)
        right_container.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        canvas_frame = ttk.Frame(right_container)
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas_engine = CanvasEngine(canvas_frame)
        self.canvas_engine.widget.pack(fill=tk.BOTH, expand=True)

        self.layer_panel_frame = ttk.Frame(right_container, width=200)
        self.layer_panel_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        self.layer_panel = LayerControlPanel(self.layer_panel_frame, self.canvas_engine, self)
        self.layer_panel.pack(fill=tk.BOTH, expand=True)

        self.build_left_menu()

    def build_left_menu(self):
        menu_toolbar = ttk.Frame(self.left_inner)
        menu_toolbar.pack(fill=tk.X, padx=2, pady=2)
        self.current_menu = tk.StringVar(value='elevation')
        for val, text in [('elevation', '海拔剖面图'), ('track', '平面轨迹图'), ('image', '自定义图片')]:
            b = ttk.Button(menu_toolbar, text=text,
                           command=lambda v=val: self.switch_menu(v))
            b.pack(side=tk.LEFT, padx=1, fill=tk.X, expand=True)
        self.menu_elevation = ttk.Frame(self.left_inner)
        self.menu_track = ttk.Frame(self.left_inner)
        self.menu_image = ttk.Frame(self.left_inner)
        self.build_elevation_menu()
        self.build_track_menu()
        self.build_image_menu()
        self.switch_menu('elevation')

    def switch_menu(self, target):
        self.current_menu.set(target)
        for f in [self.menu_elevation, self.menu_track, self.menu_image]:
            f.pack_forget()
        {'elevation': self.menu_elevation, 'track': self.menu_track,
         'image': self.menu_image}[target].pack(fill=tk.X, padx=5, pady=2)
        self.left_canvas.configure(scrollregion=self.left_canvas.bbox("all"))

    def build_elevation_menu(self):
        ef = self.menu_elevation
        self.line_sec = CollapsibleSection(ef, "线条调整")
        lf = self.line_sec.body
        ttk.Checkbutton(lf, text="显示线条", variable=self.line_show_var, command=self._toggle_line_ui).pack(anchor=tk.W, padx=5)

        self.line_content_frame = ttk.Frame(lf)
        ttk.Label(self.line_content_frame, text="粗细:").pack(anchor=tk.W, padx=5)
        width_row = ttk.Frame(self.line_content_frame)
        width_row.pack(fill=tk.X, padx=5, pady=2)
        self.line_width_var = tk.StringVar(value='1.5')
        self.line_width_var.trace('w', lambda *a: self.schedule_redraw())
        ttk.Entry(width_row, textvariable=self.line_width_var, width=6).pack(side=tk.LEFT)
        ttk.Button(width_row, text="+", width=3, command=lambda: self._adjust_line_width(0.5)).pack(side=tk.LEFT, padx=1)
        ttk.Button(width_row, text="-", width=3, command=lambda: self._adjust_line_width(-0.5)).pack(side=tk.LEFT, padx=1)
        ttk.Label(self.line_content_frame, text="颜色:").pack(anchor=tk.W, padx=5)
        line_color_row = ttk.Frame(self.line_content_frame)
        line_color_row.pack(fill=tk.X, padx=5, pady=2)
        self.line_color_btn = self._create_color_preview(line_color_row, self.line_color_hex,
                                                         command=lambda: self._pick_color_and_update('line_color', 'line_color_hex', 'line_color_btn', '线条颜色'))
        ttk.Entry(line_color_row, textvariable=self.line_color_hex, width=9).pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(self.line_content_frame, text="透明度(%):").pack(anchor=tk.W, padx=5)
        alpha_row = ttk.Frame(self.line_content_frame)
        alpha_row.pack(fill=tk.X, padx=5, pady=2)
        self.line_alpha_entry = ttk.Entry(alpha_row, textvariable=self.line_alpha, width=6)
        self.line_alpha_entry.pack(side=tk.LEFT)
        ttk.Button(alpha_row, text="+", width=3, command=lambda: self.adjust_alpha(self.line_alpha, 5)).pack(side=tk.LEFT, padx=1)
        ttk.Button(alpha_row, text="-", width=3, command=lambda: self.adjust_alpha(self.line_alpha, -5)).pack(side=tk.LEFT, padx=1)

        self.fill_sec = CollapsibleSection(ef, "填充调整")
        ff = self.fill_sec.body
        ttk.Checkbutton(ff, text="启用填充", variable=self.fill_enabled, command=self._toggle_fill_ui).pack(anchor=tk.W, padx=5)

        self.fill_content_frame = ttk.Frame(ff)

        ttk.Label(self.fill_content_frame, text="透明度(%):").pack(anchor=tk.W, padx=5)
        fill_alpha_row = ttk.Frame(self.fill_content_frame)
        fill_alpha_row.pack(fill=tk.X, padx=5, pady=2)
        ttk.Entry(fill_alpha_row, textvariable=self.fill_alpha, width=6).pack(side=tk.LEFT)
        ttk.Button(fill_alpha_row, text="+", width=3, command=lambda: self.adjust_alpha(self.fill_alpha, 5)).pack(side=tk.LEFT, padx=1)
        ttk.Button(fill_alpha_row, text="-", width=3, command=lambda: self.adjust_alpha(self.fill_alpha, -5)).pack(side=tk.LEFT, padx=1)

        fill_type_group = ttk.LabelFrame(self.fill_content_frame, text="填充类型", padding=5)
        fill_type_group.pack(fill=tk.X, padx=5, pady=2)
        fill_type_row = ttk.Frame(fill_type_group)
        fill_type_row.pack(fill=tk.X)
        ttk.Radiobutton(fill_type_row, text='纯色填充', variable=self.fill_type, value='solid', command=self._update_fill_ui).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(fill_type_row, text='渐变填充', variable=self.fill_type, value='gradient', command=self._update_fill_ui).pack(side=tk.LEFT)

        bar_group = ttk.LabelFrame(self.fill_content_frame, text="柱状图", padding=5)
        bar_group.pack(fill=tk.X, padx=5, pady=2)
        ttk.Checkbutton(bar_group, text="启用柱状图", variable=self.bar_mode,
                        command=self._toggle_bar_ui).pack(anchor=tk.W)

        self.bar_frame = ttk.Frame(bar_group)
        bar_density_row = ttk.Frame(self.bar_frame)
        bar_density_row.pack(fill=tk.X, pady=1)
        ttk.Label(bar_density_row, text="柱密度(1-10):").pack(side=tk.LEFT)
        self.bar_density_entry = ttk.Entry(bar_density_row, textvariable=self.bar_density, width=6)
        self.bar_density_entry.pack(side=tk.LEFT, padx=(5, 0))
        ttk.Button(bar_density_row, text="+", width=3, command=lambda: self._adjust_bar_density(1)).pack(side=tk.LEFT, padx=1)
        ttk.Button(bar_density_row, text="-", width=3, command=lambda: self._adjust_bar_density(-1)).pack(side=tk.LEFT, padx=1)

        gap_row = ttk.Frame(self.bar_frame)
        gap_row.pack(fill=tk.X, pady=1)
        self.bar_gap_auto_cb = ttk.Checkbutton(gap_row, text="自动间距", variable=self.bar_gap_auto,
                                               command=self._toggle_gap_ui)
        self.bar_gap_auto_cb.pack(side=tk.LEFT)
        self.bar_gap_px_entry = ttk.Entry(gap_row, textvariable=self.bar_gap_px, width=4)
        self.bar_gap_px_entry.pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(gap_row, text="像素").pack(side=tk.LEFT)

        fill_row = ttk.Frame(self.bar_frame)
        fill_row.pack(fill=tk.X, pady=1)
        ttk.Label(fill_row, text="柱填色:").pack(side=tk.LEFT)
        ttk.Radiobutton(fill_row, text="单柱渐变", variable=self.bar_fill_mode,
                        value='gradient').pack(side=tk.LEFT, padx=(5, 0))
        ttk.Radiobutton(fill_row, text="单柱单色", variable=self.bar_fill_mode,
                        value='avg').pack(side=tk.LEFT, padx=5)

        self.solid_fill_frame = ttk.Frame(self.fill_content_frame)
        fill_color_row = ttk.Frame(self.solid_fill_frame)
        fill_color_row.pack(fill=tk.X, padx=5, pady=2)
        self.fill_color_btn = self._create_color_preview(fill_color_row, self.fill_color_hex,
                                                         command=lambda: self._pick_color_and_update('fill_color', 'fill_color_hex', 'fill_color_btn', '填充颜色'))
        ttk.Entry(fill_color_row, textvariable=self.fill_color_hex, width=12).pack(side=tk.LEFT, padx=(5, 0))

        self.grad_fill_frame = ttk.Frame(self.fill_content_frame)
        ttk.Label(self.grad_fill_frame, text="渐变颜色:").pack(anchor=tk.W, padx=5)

        self.grad_color_frame = ttk.Frame(self.grad_fill_frame)
        self.grad_color_frame.pack(fill=tk.X, padx=5, pady=2)

        self.grad_color_buttons = []
        self._update_grad_color_buttons()

        ttk.Label(self.grad_fill_frame, text="渐变平滑度(0-10):").pack(anchor=tk.W, padx=5)
        smooth_row = ttk.Frame(self.grad_fill_frame)
        smooth_row.pack(fill=tk.X, padx=5, pady=2)
        self.grad_smooth_entry = ttk.Entry(smooth_row, textvariable=self.fill_grad_smoothness, width=6)
        self.grad_smooth_entry.pack(side=tk.LEFT)
        ttk.Button(smooth_row, text="+", width=3, command=lambda: self.adjust_smoothness(1)).pack(side=tk.LEFT, padx=1)
        ttk.Button(smooth_row, text="-", width=3, command=lambda: self.adjust_smoothness(-1)).pack(side=tk.LEFT, padx=1)

        self._toggle_line_ui()
        self._toggle_fill_ui()
        self._toggle_bar_ui()
        self._toggle_gap_ui()
        self._update_fill_ui()

        self.bg_sec = CollapsibleSection(ef, "背景调整")
        bf = self.bg_sec.body

        bg_mode_row = ttk.Frame(bf)
        bg_mode_row.pack(fill=tk.X, padx=5, pady=2)
        ttk.Radiobutton(bg_mode_row, text='纯色背景', variable=self.bg_transparent, value=False,
                        command=self.schedule_redraw).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(bg_mode_row, text='透明背景', variable=self.bg_transparent, value=True,
                        command=self.schedule_redraw).pack(side=tk.LEFT)

        bg_color_row = ttk.Frame(bf)
        bg_color_row.pack(fill=tk.X, padx=5, pady=2)
        self.bg_color_btn = self._create_color_preview(bg_color_row, self.bg_color_hex,
                                                       command=lambda: self._pick_color_and_update('bg_color', 'bg_color_hex', 'bg_color_btn', '背景颜色'))
        ttk.Entry(bg_color_row, textvariable=self.bg_color_hex, width=12).pack(side=tk.LEFT, padx=(5, 0))

        self.tick_sec = CollapsibleSection(ef, "刻度线调整")
        tf = self.tick_sec.body
        ttk.Label(tf, text="刻度线模式:").pack(anchor=tk.W, padx=5, pady=(5, 0))
        mode_row = ttk.Frame(tf)
        mode_row.pack(fill=tk.X, padx=5, pady=2)
        ttk.Radiobutton(mode_row, text='自动刻度线', variable=self.grid_mode, value='auto',
                        command=self._update_grid_ui).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Radiobutton(mode_row, text='手动刻度线', variable=self.grid_mode, value='manual',
                        command=self._update_grid_ui).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Radiobutton(mode_row, text='关闭刻度线', variable=self.grid_mode, value='off',
                        command=self._update_grid_ui).pack(side=tk.LEFT, padx=(0, 5))

        self.grid_manual_frame = ttk.Frame(tf)
        ttk.Label(self.grid_manual_frame, text="线型:").pack(anchor=tk.W, padx=5)
        self.grid_style_var = tk.StringVar(value=':')
        self.grid_style_var.trace('w', lambda *a: self.schedule_redraw())
        ttk.Combobox(self.grid_manual_frame, textvariable=self.grid_style_var, values=['-', '--', '-.', ':'],
                     state='readonly', width=10).pack(anchor=tk.W, padx=5, pady=2)
        ttk.Label(self.grid_manual_frame, text="颜色:").pack(anchor=tk.W, padx=5)
        tick_color_row_inner = ttk.Frame(self.grid_manual_frame)
        tick_color_row_inner.pack(fill=tk.X, padx=5, pady=2)
        self.tick_color_btn = self._create_color_preview(tick_color_row_inner, self.tick_color_hex,
                                                         command=lambda: self._pick_color_and_update('tick_color', 'tick_color_hex', 'tick_color_btn', '刻度颜色'))
        ttk.Entry(tick_color_row_inner, textvariable=self.tick_color_hex, width=9).pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(self.grid_manual_frame, text="透明度(%):").pack(anchor=tk.W, padx=5)
        tick_alpha_row = ttk.Frame(self.grid_manual_frame)
        tick_alpha_row.pack(fill=tk.X, padx=5, pady=2)
        self.tick_alpha_entry = ttk.Entry(tick_alpha_row, textvariable=self.tick_alpha, width=6)
        self.tick_alpha_entry.pack(side=tk.LEFT)
        ttk.Button(tick_alpha_row, text="+", width=3, command=lambda: self.adjust_alpha(self.tick_alpha, 5)).pack(side=tk.LEFT, padx=1)
        ttk.Button(tick_alpha_row, text="-", width=3, command=lambda: self.adjust_alpha(self.tick_alpha, -5)).pack(side=tk.LEFT, padx=1)
        ttk.Label(self.grid_manual_frame, text="出头长度:").pack(anchor=tk.W, padx=5)
        self.tick_length_var = tk.StringVar(value='4')
        self.tick_length_var.trace('w', lambda *a: self.schedule_redraw())
        ttk.Entry(self.grid_manual_frame, textvariable=self.tick_length_var, width=10).pack(anchor=tk.W, padx=5, pady=2)
        ttk.Label(self.grid_manual_frame, text="X轴间隔(km):").pack(anchor=tk.W, padx=5)
        self.x_interval = tk.StringVar(value='1')
        self.x_interval.trace('w', lambda *a: self.schedule_redraw())
        ttk.Entry(self.grid_manual_frame, textvariable=self.x_interval, width=10).pack(anchor=tk.W, padx=5, pady=2)
        ttk.Label(self.grid_manual_frame, text="Y轴间隔(m):").pack(anchor=tk.W, padx=5)
        self.y_interval = tk.StringVar(value='100')
        self.y_interval.trace('w', lambda *a: self.schedule_redraw())
        ttk.Entry(self.grid_manual_frame, textvariable=self.y_interval, width=10).pack(anchor=tk.W, padx=5, pady=2)

        ttk.Separator(tf, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=5, pady=5)
        xtick_group = ttk.LabelFrame(tf, text="X轴刻度数字", padding=5)
        xtick_group.pack(fill=tk.X, padx=5, pady=2)
        ttk.Checkbutton(xtick_group, text="显示X轴刻度数字", variable=self.show_xtick_var, command=self._toggle_xtick_ui).pack(anchor=tk.W)
        self.xtick_content_frame = ttk.Frame(xtick_group)
        xtick_size_row = ttk.Frame(self.xtick_content_frame)
        xtick_size_row.pack(fill=tk.X, pady=2)
        ttk.Label(xtick_size_row, text="字号:").pack(side=tk.LEFT, padx=5)
        sv_xtick = self.xticklabel_size_var
        sv_xtick.trace('w', lambda *a: self.schedule_redraw())
        ttk.Entry(xtick_size_row, textvariable=sv_xtick, width=8).pack(side=tk.LEFT)
        def make_sc_xtick(delta):
            return lambda: self.adjust_size(sv_xtick, delta)
        ttk.Button(xtick_size_row, text="+", width=3, command=make_sc_xtick(+2)).pack(side=tk.LEFT, padx=1)
        ttk.Button(xtick_size_row, text="-", width=3, command=make_sc_xtick(-2)).pack(side=tk.LEFT, padx=1)
        xtick_color_row = ttk.Frame(self.xtick_content_frame)
        xtick_color_row.pack(fill=tk.X, pady=2)
        ttk.Label(xtick_color_row, text="颜色:").pack(side=tk.LEFT, padx=5)
        self.xtick_color_btn = self._create_color_preview(xtick_color_row, self.xtick_color_hex,
                                                          command=lambda: self._pick_color_and_update('xtick_color', 'xtick_color_hex', 'xtick_color_btn', 'X轴刻度数字颜色'))
        ttk.Entry(xtick_color_row, textvariable=self.xtick_color_hex, width=9).pack(side=tk.LEFT, padx=(5, 0))
        xtick_alpha_row = ttk.Frame(self.xtick_content_frame)
        xtick_alpha_row.pack(fill=tk.X, padx=(25, 0), pady=(0, 2))
        ttk.Label(xtick_alpha_row, text="透明度(%):").pack(side=tk.LEFT)
        ttk.Entry(xtick_alpha_row, textvariable=self.xtick_alpha, width=6).pack(side=tk.LEFT, padx=(5, 2))
        ttk.Button(xtick_alpha_row, text="+", width=3, command=lambda: self.adjust_alpha(self.xtick_alpha, 5)).pack(side=tk.LEFT, padx=1)
        ttk.Button(xtick_alpha_row, text="-", width=3, command=lambda: self.adjust_alpha(self.xtick_alpha, -5)).pack(side=tk.LEFT, padx=1)

        ytick_group = ttk.LabelFrame(tf, text="Y轴刻度数字", padding=5)
        ytick_group.pack(fill=tk.X, padx=5, pady=2)
        ttk.Checkbutton(ytick_group, text="显示Y轴刻度数字", variable=self.show_ytick_var, command=self._toggle_ytick_ui).pack(anchor=tk.W)
        self.ytick_content_frame = ttk.Frame(ytick_group)
        ytick_size_row = ttk.Frame(self.ytick_content_frame)
        ytick_size_row.pack(fill=tk.X, pady=2)
        ttk.Label(ytick_size_row, text="字号:").pack(side=tk.LEFT, padx=5)
        sv_ytick = self.yticklabel_size_var
        sv_ytick.trace('w', lambda *a: self.schedule_redraw())
        ttk.Entry(ytick_size_row, textvariable=sv_ytick, width=8).pack(side=tk.LEFT)
        def make_sc_ytick(delta):
            return lambda: self.adjust_size(sv_ytick, delta)
        ttk.Button(ytick_size_row, text="+", width=3, command=make_sc_ytick(+2)).pack(side=tk.LEFT, padx=1)
        ttk.Button(ytick_size_row, text="-", width=3, command=make_sc_ytick(-2)).pack(side=tk.LEFT, padx=1)
        ytick_color_row = ttk.Frame(self.ytick_content_frame)
        ytick_color_row.pack(fill=tk.X, pady=2)
        ttk.Label(ytick_color_row, text="颜色:").pack(side=tk.LEFT, padx=5)
        self.ytick_color_btn = self._create_color_preview(ytick_color_row, self.ytick_color_hex,
                                                          command=lambda: self._pick_color_and_update('ytick_color', 'ytick_color_hex', 'ytick_color_btn', 'Y轴刻度数字颜色'))
        ttk.Entry(ytick_color_row, textvariable=self.ytick_color_hex, width=9).pack(side=tk.LEFT, padx=(5, 0))
        ytick_alpha_row = ttk.Frame(self.ytick_content_frame)
        ytick_alpha_row.pack(fill=tk.X, padx=(25, 0), pady=(0, 2))
        ttk.Label(ytick_alpha_row, text="透明度(%):").pack(side=tk.LEFT)
        ttk.Entry(ytick_alpha_row, textvariable=self.ytick_alpha, width=6).pack(side=tk.LEFT, padx=(5, 2))
        ttk.Button(ytick_alpha_row, text="+", width=3, command=lambda: self.adjust_alpha(self.ytick_alpha, 5)).pack(side=tk.LEFT, padx=1)
        ttk.Button(ytick_alpha_row, text="-", width=3, command=lambda: self.adjust_alpha(self.ytick_alpha, -5)).pack(side=tk.LEFT, padx=1)

        self._toggle_xtick_ui()
        self._toggle_ytick_ui()

        self.title_sec = CollapsibleSection(ef, "标题与坐标轴")
        tif = self.title_sec.body

        self._create_label_group(tif, "图表标题", self.show_title_var, self.title_text_var,
                                 self.title_size_var, self.title_color_hex, self.title_alpha, 'title')
        self._create_label_group(tif, "X轴标签", self.show_xlabel_var, self.xlabel_text_var,
                                 self.xlabel_size_var, self.label_color_hex, self.label_alpha, 'xlabel')
        self._create_label_group(tif, "Y轴标签", self.show_ylabel_var, self.ylabel_text_var,
                                 self.ylabel_size_var, self.label_color_hex, self.label_alpha, 'ylabel')

        axis_group = ttk.LabelFrame(tif, text="坐标轴调整", padding=5)
        axis_group.pack(fill=tk.X, padx=5, pady=5)
        self.show_axis_chk = ttk.Checkbutton(axis_group, text="启用坐标轴", variable=self.show_axis,
                                             command=self._update_axis_ui)
        self.show_axis_chk.pack(anchor=tk.W, padx=5, pady=2)
        self.axis_opts = ttk.Frame(axis_group)
        self.show_axis_arrows_chk = ttk.Checkbutton(self.axis_opts, text="坐标轴箭头", variable=self.show_axis_arrows)
        self.show_axis_arrows_chk.pack(anchor=tk.W, padx=5, pady=(5, 0))
        ttk.Label(self.axis_opts, text="X轴颜色:").pack(anchor=tk.W, padx=5, pady=(5, 0))
        axis_x_color_row = ttk.Frame(self.axis_opts)
        axis_x_color_row.pack(fill=tk.X, padx=5, pady=2)
        self.axis_x_color_btn = self._create_color_preview(axis_x_color_row, self.axis_x_color_hex,
                                                           command=lambda: self._pick_color_and_update('axis_x_color', 'axis_x_color_hex', 'axis_x_color_btn', 'X轴颜色'))
        ttk.Entry(axis_x_color_row, textvariable=self.axis_x_color_hex, width=9).pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(self.axis_opts, text="X轴透明度(%):").pack(anchor=tk.W, padx=5, pady=(5, 0))
        axis_x_row = ttk.Frame(self.axis_opts)
        axis_x_row.pack(fill=tk.X, padx=5, pady=2)
        self.axis_x_alpha_entry = ttk.Entry(axis_x_row, textvariable=self.axis_x_alpha, width=6)
        self.axis_x_alpha_entry.pack(side=tk.LEFT)
        ttk.Button(axis_x_row, text="+", width=3, command=lambda: self.adjust_alpha(self.axis_x_alpha, 5)).pack(side=tk.LEFT, padx=1)
        ttk.Button(axis_x_row, text="-", width=3, command=lambda: self.adjust_alpha(self.axis_x_alpha, -5)).pack(side=tk.LEFT, padx=1)
        ttk.Label(self.axis_opts, text="Y轴颜色:").pack(anchor=tk.W, padx=5, pady=(5, 0))
        axis_y_color_row = ttk.Frame(self.axis_opts)
        axis_y_color_row.pack(fill=tk.X, padx=5, pady=2)
        self.axis_y_color_btn = self._create_color_preview(axis_y_color_row, self.axis_y_color_hex,
                                                           command=lambda: self._pick_color_and_update('axis_y_color', 'axis_y_color_hex', 'axis_y_color_btn', 'Y轴颜色'))
        ttk.Entry(axis_y_color_row, textvariable=self.axis_y_color_hex, width=9).pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(self.axis_opts, text="Y轴透明度(%):").pack(anchor=tk.W, padx=5, pady=(5, 0))
        axis_y_row = ttk.Frame(self.axis_opts)
        axis_y_row.pack(fill=tk.X, padx=5, pady=2)
        self.axis_y_alpha_entry = ttk.Entry(axis_y_row, textvariable=self.axis_y_alpha, width=6)
        self.axis_y_alpha_entry.pack(side=tk.LEFT)
        ttk.Button(axis_y_row, text="+", width=3, command=lambda: self.adjust_alpha(self.axis_y_alpha, 5)).pack(side=tk.LEFT, padx=1)
        ttk.Button(axis_y_row, text="-", width=3, command=lambda: self.adjust_alpha(self.axis_y_alpha, -5)).pack(side=tk.LEFT, padx=1)

        spine_group = ttk.LabelFrame(tif, text="边框调整", padding=5)
        spine_group.pack(fill=tk.X, padx=5, pady=5)
        self.show_border_chk = ttk.Checkbutton(spine_group, text="启用边框", variable=self.show_border,
                                               command=self._update_border_ui)
        self.show_border_chk.pack(anchor=tk.W, padx=5, pady=2)
        self.border_opts = ttk.Frame(spine_group)
        for spine_key, spine_label in [('left', '左边框'), ('right', '右边框'), ('top', '上边框'), ('bottom', '下边框')]:
            block = ttk.Frame(self.border_opts)
            block.pack(fill=tk.X, pady=1)
            color_row = ttk.Frame(block)
            color_row.pack(fill=tk.X)
            ttk.Label(color_row, text=f"{spine_label}:").pack(side=tk.LEFT, padx=5)
            hex_var = getattr(self, f'spine_{spine_key}_color_hex')
            btn = self._create_color_preview(color_row, hex_var,
                                             command=lambda k=spine_key: self._pick_spine_color(k))
            setattr(self, f'spine_{spine_key}_color_btn', btn)
            ttk.Entry(color_row, textvariable=hex_var, width=9).pack(side=tk.LEFT, padx=(5, 0))
            alpha_row = ttk.Frame(block)
            alpha_row.pack(fill=tk.X, padx=(25, 0), pady=(0, 2))
            ttk.Label(alpha_row, text="透明度(%):").pack(side=tk.LEFT)
            alpha_var = getattr(self, f'spine_{spine_key}_alpha')
            entry = ttk.Entry(alpha_row, textvariable=alpha_var, width=6)
            entry.pack(side=tk.LEFT, padx=(5, 2))
            ttk.Button(alpha_row, text="+", width=3,
                       command=lambda v=alpha_var: self.adjust_alpha(v, 5)).pack(side=tk.LEFT, padx=1)
            ttk.Button(alpha_row, text="-", width=3,
                       command=lambda v=alpha_var: self.adjust_alpha(v, -5)).pack(side=tk.LEFT, padx=1)
        ttk.Label(spine_group, text="边框位于坐标轴之下，需关闭坐标轴才可展现左、下边框调整效果",
                  foreground='#999999', font=("", 9), wraplength=220).pack(anchor=tk.W, padx=5, pady=(0, 2))

        self._update_border_ui()
        self._update_axis_ui()
        self._update_grid_ui()
        self._update_title_font_ui()
        self._update_xlabel_font_ui()
        self._update_ylabel_font_ui()

        ttk.Button(ef, text="添加海拔剖面图到画布", command=self.plot_profile).pack(fill=tk.X, padx=5, pady=5)

    def _create_label_group(self, parent, group_title, show_var, text_var, size_var, color_hex_var, alpha_var, element_name):
        group = ttk.LabelFrame(parent, text=group_title, padding=5)
        group.pack(fill=tk.X, padx=5, pady=5)

        show_attr = f'show_{element_name}_var'
        font_frame_attr = f'{element_name}_font_frame'
        setattr(self, show_attr, show_var)
        show_var.trace('w', lambda *a: self.schedule_redraw())

        show_text_map = {
            'title': '显示标题',
            'xlabel': '显示X标签',
            'ylabel': '显示Y标签'
        }
        ttk.Checkbutton(group, text=show_text_map.get(element_name, f'显示{element_name}'), variable=show_var,
                        command=lambda: self._update_label_font_ui(element_name)).pack(anchor=tk.W)

        font_frame = ttk.Frame(group)
        setattr(self, font_frame_attr, font_frame)

        row1 = ttk.Frame(font_frame)
        row1.pack(fill=tk.X, pady=2)
        ttk.Label(row1, text="内容:").pack(side=tk.LEFT, padx=5)
        text_var.trace('w', lambda *a: self.schedule_redraw())
        ttk.Entry(row1, textvariable=text_var, width=15).pack(side=tk.LEFT, fill=tk.X, expand=True)

        size_row = ttk.Frame(font_frame)
        size_row.pack(fill=tk.X, pady=2)
        ttk.Label(size_row, text="字号:").pack(side=tk.LEFT, padx=5)
        size_var.trace('w', lambda *a: self.schedule_redraw())
        ttk.Entry(size_row, textvariable=size_var, width=8).pack(side=tk.LEFT)
        def make_sc(delta):
            return lambda: self.adjust_size(size_var, delta)
        ttk.Button(size_row, text="+", width=3, command=make_sc(+2)).pack(side=tk.LEFT, padx=1)
        ttk.Button(size_row, text="-", width=3, command=make_sc(-2)).pack(side=tk.LEFT, padx=1)

        color_row = ttk.Frame(font_frame)
        color_row.pack(fill=tk.X, pady=2)
        ttk.Label(color_row, text="颜色:").pack(side=tk.LEFT, padx=5)

        if element_name == 'title':
            color_btn = self._create_color_preview(color_row, color_hex_var,
                                                   command=lambda: self._pick_color_and_update('title_color', 'title_color_hex', 'title_color_btn', '标题颜色'))
            setattr(self, 'title_color_btn', color_btn)
        elif element_name in ('xlabel', 'ylabel'):
            color_btn = self._create_color_preview(color_row, color_hex_var,
                                                   command=lambda: self._pick_color_and_update('label_color', 'label_color_hex', 'label_color_btn', '轴标签颜色'))
            setattr(self, 'label_color_btn', color_btn)

        ttk.Entry(color_row, textvariable=color_hex_var, width=9).pack(side=tk.LEFT, padx=(5, 0))

        alpha_row = ttk.Frame(font_frame)
        alpha_row.pack(fill=tk.X, padx=(25, 0), pady=(0, 2))
        ttk.Label(alpha_row, text="透明度(%):").pack(side=tk.LEFT)
        ttk.Entry(alpha_row, textvariable=alpha_var, width=6).pack(side=tk.LEFT, padx=(5, 2))
        ttk.Button(alpha_row, text="+", width=3, command=lambda: self.adjust_alpha(alpha_var, 5)).pack(side=tk.LEFT, padx=1)
        ttk.Button(alpha_row, text="-", width=3, command=lambda: self.adjust_alpha(alpha_var, -5)).pack(side=tk.LEFT, padx=1)

        ttk.Label(font_frame, text="可直接鼠标拖动变更位置", foreground='#999999', font=("", 9)).pack(anchor=tk.W, padx=5, pady=(0, 2))

        reset_text_map = {
            'title': '复位标题位置',
            'xlabel': '复位X轴标签位置',
            'ylabel': '复位Y轴标签位置'
        }
        ttk.Button(font_frame, text=reset_text_map.get(element_name, f'复位{element_name}位置'),
                   command=lambda: self._reset_element_offset(element_name)).pack(anchor=tk.W, padx=5, pady=(0, 3))

    def _update_label_font_ui(self, element_name):
        show_var = getattr(self, f'show_{element_name}_var')
        font_frame = getattr(self, f'{element_name}_font_frame')
        if show_var.get():
            font_frame.pack(fill=tk.X, padx=0, pady=0)
        else:
            font_frame.pack_forget()
        self.schedule_redraw()

    def build_track_menu(self):
        tf = self.menu_track
        ttk.Label(tf, text="平面轨迹图 (墨卡托投影)", font=("", 11, "bold")).pack(anchor=tk.W, padx=5, pady=2)
        ttk.Checkbutton(tf, text="海拔渐变颜色", variable=self.track_grad_enabled,
                        command=self._update_track_grad_ui).pack(anchor=tk.W, padx=5)

        self.track_grad_frame = ttk.Frame(tf)
        ttk.Label(self.track_grad_frame, text="渐变颜色:").pack(anchor=tk.W, padx=5)
        self.track_grad_color_frame = ttk.Frame(self.track_grad_frame)
        self.track_grad_color_frame.pack(fill=tk.X, padx=5, pady=2)
        self.track_grad_color_buttons = []
        self._update_track_grad_buttons()

        ttk.Label(self.track_grad_frame, text="渐变平滑度(0-10):").pack(anchor=tk.W, padx=5)
        tgs_row = ttk.Frame(self.track_grad_frame)
        tgs_row.pack(fill=tk.X, padx=5, pady=2)
        ttk.Entry(tgs_row, textvariable=self.track_grad_smoothness, width=6).pack(side=tk.LEFT)
        ttk.Button(tgs_row, text="+", width=3, command=lambda: self._adjust_track_smoothness(1)).pack(side=tk.LEFT, padx=1)
        ttk.Button(tgs_row, text="-", width=3, command=lambda: self._adjust_track_smoothness(-1)).pack(side=tk.LEFT, padx=1)

        self.track_solid_frame = ttk.Frame(tf)
        ttk.Label(self.track_solid_frame, text="线条颜色:").pack(anchor=tk.W, padx=5)
        color_row = ttk.Frame(self.track_solid_frame)
        color_row.pack(fill=tk.X, padx=5, pady=2)
        self._create_color_preview(color_row, self.track_color_hex, command=self.pick_track_color)
        ttk.Entry(color_row, textvariable=self.track_color_hex, width=9).pack(side=tk.LEFT, padx=(5, 0))

        ttk.Label(tf, text="线条粗细:").pack(anchor=tk.W, padx=5)
        width_row = ttk.Frame(tf)
        width_row.pack(fill=tk.X, padx=5, pady=2)
        ttk.Entry(width_row, textvariable=self.track_width_var, width=8).pack(side=tk.LEFT)
        ttk.Button(width_row, text="+", width=3, command=lambda: self._adjust_track_width(+0.5)).pack(side=tk.LEFT, padx=1)
        ttk.Button(width_row, text="-", width=3, command=lambda: self._adjust_track_width(-0.5)).pack(side=tk.LEFT, padx=1)

        bg_mode_row = ttk.Frame(tf)
        bg_mode_row.pack(fill=tk.X, padx=5, pady=2)
        ttk.Radiobutton(bg_mode_row, text='纯色背景', variable=self.track_bg_transparent, value=False,
                        command=self.update_track_element).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(bg_mode_row, text='透明背景', variable=self.track_bg_transparent, value=True,
                        command=self.update_track_element).pack(side=tk.LEFT)

        ttk.Label(tf, text="背景颜色:").pack(anchor=tk.W, padx=5)
        bg_color_row = ttk.Frame(tf)
        bg_color_row.pack(fill=tk.X, padx=5, pady=2)
        self._create_color_preview(bg_color_row, self.track_bg_color_hex, command=self.pick_track_bg_color)
        ttk.Entry(bg_color_row, textvariable=self.track_bg_color_hex, width=9).pack(side=tk.LEFT, padx=(5, 0))

        ttk.Button(tf, text="添加平面轨迹图到画布", command=self.add_track_to_canvas).pack(fill=tk.X, padx=5, pady=2)

        self._update_track_grad_ui()

    def build_image_menu(self):
        imgf = self.menu_image
        ttk.Label(imgf, text="自定义图片", font=("", 11, "bold")).pack(anchor=tk.W, padx=5, pady=2)
        ttk.Button(imgf, text="上传图片并添加到画布", command=self.add_image_to_canvas).pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(imgf, text="支持 PNG / JPG 格式", foreground='gray').pack(anchor=tk.W, padx=5)

    def redraw_canvas(self):
        self.canvas_engine.redraw()
        self.layer_panel.refresh()
        self.log_msg("画布已重绘")

    def _require_file(self):
        if self.points is None:
            messagebox.showwarning("提示", "请先打开轨迹文件")
            return False
        return True

    def plot_profile(self, *args):
        if not self._require_file():
            return
        for layer in self.canvas_engine.layers:
            if isinstance(layer, ElevationLayer):
                self.canvas_engine.redraw_one(layer)
                return
        layer = ElevationLayer(self)
        self.canvas_engine.add_layer(layer)
        self.log_msg("海拔剖面图已添加到画布")
        self.layer_panel.refresh()

    def add_track_to_canvas(self):
        if not self._require_file():
            return
        for layer in self.canvas_engine.layers:
            if isinstance(layer, TrackLayer):
                messagebox.showinfo("提示", '平面轨迹图已存在，请使用"更新"按钮')
                return
        layer = TrackLayer(self)
        layer.track_color = self.track_color
        layer.track_width = float(self.track_width_var.get())
        layer.track_bg_color = self.track_bg_color
        layer.track_bg_transparent = self.track_bg_transparent.get()
        layer.track_grad_enabled = self.track_grad_enabled.get()
        layer.track_grad_stops = [dict(s) for s in self.track_grad_stops]
        try:
            layer.track_grad_smoothness = max(0, min(10, int(self.track_grad_smoothness.get())))
        except Exception:
            layer.track_grad_smoothness = 5
        self.canvas_engine.add_layer(layer)
        self.log_msg("已添加平面轨迹图到画布")
        self.layer_panel.refresh()

    def update_track_element(self):
        for layer in self.canvas_engine.layers:
            if isinstance(layer, TrackLayer):
                layer.track_color = self.track_color
                layer.track_width = float(self.track_width_var.get())
                layer.track_bg_color = self.track_bg_color
                layer.track_bg_transparent = self.track_bg_transparent.get()
                layer.track_grad_enabled = self.track_grad_enabled.get()
                layer.track_grad_stops = [dict(s) for s in self.track_grad_stops]
                try:
                    layer.track_grad_smoothness = max(0, min(10, int(self.track_grad_smoothness.get())))
                except Exception:
                    layer.track_grad_smoothness = 5
                self.canvas_engine.redraw_one(layer)
                self.log_msg("已更新平面轨迹图")
                return
        if self.points is not None:
            self.add_track_to_canvas()

    def add_image_to_canvas(self):
        path = filedialog.askopenfilename(filetypes=[("图片", "*.png *.jpg *.jpeg *.bmp")])
        if not path:
            return
        try:
            layer = ImageLayer(path)
            self.canvas_engine.add_layer(layer)
            self.log_msg(f"已添加图片: {os.path.basename(path)}")
            self.layer_panel.refresh()
        except Exception as e:
            messagebox.showerror("错误", f"图片加载失败: {e}")

    def export_png(self, top, transparent=True):
        if not self._require_file():
            return
        fname = filedialog.asksaveasfilename(defaultextension='.png',
                                             filetypes=[("PNG 图片", "*.png")])
        if not fname:
            return
        try:
            from PIL import Image as PILImage, ImageDraw

            canvas = self.canvas_engine.widget
            self.canvas_engine.hide_all_borders()
            canvas.update_idletasks()

            cw = canvas.winfo_width()
            ch = canvas.winfo_height()

            scale = 2
            cw_scaled = cw * scale
            ch_scaled = ch * scale

            if transparent:
                img = PILImage.new('RGBA', (cw_scaled, ch_scaled), (0, 0, 0, 0))
            else:
                img = PILImage.new('RGBA', (cw_scaled, ch_scaled), (255, 255, 255, 255))
            draw = ImageDraw.Draw(img)

            from PIL import ImageFont

            font_path = self._find_font_path(bold=False)
            bold_font_path = self._find_font_path(bold=True)

            title_size = int(float(self.title_size_var.get())) * scale
            xlabel_size = int(float(self.xlabel_size_var.get())) * scale
            ylabel_size = int(float(self.ylabel_size_var.get())) * scale
            xtick_size = int(float(self.xticklabel_size_var.get())) * scale
            ytick_size = int(float(self.yticklabel_size_var.get())) * scale

            self.log_msg(f"导出准备: 标题字号={title_size}, X标签={xlabel_size}, Y标签={ylabel_size}, "
                         f"X刻度={xtick_size}, Y刻度={ytick_size}")
            if font_path:
                self.log_msg(f"导出字体(常规): {font_path}")
            if bold_font_path:
                self.log_msg(f"导出字体(粗体): {bold_font_path}")
            if not font_path and not bold_font_path:
                self.log_msg("警告: 未找到任何中文字体，将使用PIL内置默认字体")

            try:
                tk_ref = _get_tkfont(14)
                tk_ascent = tk_ref.metrics()['ascent']
                pil_ref = ImageFont.truetype(font_path or bold_font_path, 14)
                pil_ascent = pil_ref.getmetrics()[0]
                reg_scale = tk_ascent / pil_ascent if pil_ascent > 0 else 1.0
                self.log_msg(f"字体校准(regular): tk_ascent={tk_ascent}, pil_ascent={pil_ascent}, 缩放={reg_scale:.3f}")
            except Exception as e:
                self.log_msg(f"字体校准失败(regular): {e}")
                reg_scale = 1.0

            try:
                tk_bold_ref = _get_tkfont(14, bold=True)
                tk_bold_ascent = tk_bold_ref.metrics()['ascent']
                pil_bold_ref = ImageFont.truetype(bold_font_path or font_path, 14)
                pil_bold_ascent = pil_bold_ref.getmetrics()[0]
                bold_scale = tk_bold_ascent / pil_bold_ascent if pil_bold_ascent > 0 else 1.0
                self.log_msg(f"字体校准(bold): tk_ascent={tk_bold_ascent}, pil_ascent={pil_bold_ascent}, 缩放={bold_scale:.3f}")
            except Exception as e:
                self.log_msg(f"字体校准失败(bold): {e}")
                bold_scale = reg_scale

            def _make_font(size, bold=False):
                scale = bold_scale if bold else reg_scale
                calibrated = max(1, int(size * scale + 0.5))
                target = bold_font_path if bold else None
                if target:
                    try:
                        return ImageFont.truetype(target, calibrated)
                    except Exception as e:
                        self.log_msg(f"_make_font: truetype({target}, {size}->{calibrated}) 失败: {e}")
                if font_path:
                    try:
                        return ImageFont.truetype(font_path, calibrated)
                    except Exception as e:
                        self.log_msg(f"_make_font: truetype({font_path}, {size}->{calibrated}) 失败: {e}")
                result = self._find_pil_font(calibrated, bold=bold)
                return result

            pil_fonts = {}
            pil_fonts['title'] = _make_font(title_size, bold=True)
            pil_fonts['xlabel'] = _make_font(xlabel_size)
            pil_fonts['ylabel'] = _make_font(ylabel_size)
            pil_fonts['xtick'] = _make_font(xtick_size)
            pil_fonts['ytick'] = _make_font(ytick_size)
            pil_fonts['default'] = _make_font(10 * scale)

            self.log_msg(f"导出字号: 标题={pil_fonts['title'].size if pil_fonts['title'] else '?'}, "
                         f"X标签={pil_fonts['xlabel'].size if pil_fonts['xlabel'] else '?'}, "
                         f"Y标签={pil_fonts['ylabel'].size if pil_fonts['ylabel'] else '?'}, "
                         f"X刻度={pil_fonts['xtick'].size if pil_fonts['xtick'] else '?'}, "
                         f"Y刻度={pil_fonts['ytick'].size if pil_fonts['ytick'] else '?'}")
            if pil_fonts['title']:
                self.log_msg(f"标题字体对象: size={pil_fonts['title'].size}")
            if pil_fonts['xlabel']:
                self.log_msg(f"X标签字体对象: size={pil_fonts['xlabel'].size}")

            for item_id in canvas.find_all():
                tags = canvas.gettags(item_id)
                tag_str = ' '.join(tags)

                if self.canvas_engine.GHOST_TAG in tags:
                    continue
                if '_border' in tag_str:
                    continue
                if '_handle' in tag_str:
                    continue

                item_type = canvas.type(item_id)
                if item_type == 'image':
                    continue

                try:
                    self._render_canvas_item(draw, img, canvas, item_id, item_type, pil_fonts, scale)
                except Exception:
                    continue

            for layer in self.canvas_engine.layers:
                if not layer.visible:
                    continue
                if hasattr(layer, 'image_path') and os.path.exists(layer.image_path):
                    self._render_image_layer(img, layer, cw, ch, scale)

            img = img.resize((cw, ch), PILImage.LANCZOS)
            img.save(fname, dpi=(300, 300))

            self.canvas_engine.show_all_borders()
            self.log_msg(f"图片已保存: {fname}")
            bg_text = "透明底" if transparent else "白底"
            messagebox.showinfo("成功", f"图片已保存到：{fname}\n背景：{bg_text}")
            top.destroy()
        except Exception as e:
            messagebox.showerror("错误", f"保存失败: {e}")
            self.canvas_engine.show_all_borders()

    def _find_font_path(self, bold=False):
        font_paths = []
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        local_dir = os.path.join(base, 'test resouce', '字体')
        if os.path.isdir(local_dir):
            if bold:
                font_paths.append(os.path.join(local_dir, 'msyhbd.ttc'))
            font_paths.append(os.path.join(local_dir, 'msyh.ttc'))
        if bold:
            font_paths.append(os.path.join(base, 'fonts', 'msyhbd.ttc'))
        font_paths.append(os.path.join(base, 'fonts', 'msyh.ttc'))
        windir = os.environ.get('WINDIR', 'C:\\Windows')
        if bold:
            font_paths.append(os.path.join(windir, 'Fonts', 'msyhbd.ttc'))
        for name in ['msyh.ttc', 'msyh.ttf', 'simhei.ttf', 'simsun.ttc', 'simkai.ttf']:
            font_paths.append(os.path.join(windir, 'Fonts', name))
        for fp in font_paths:
            if os.path.exists(fp):
                return fp
        return None

    def _find_pil_font(self, size, bold=False):
        from PIL import ImageFont
        fp = self._find_font_path(bold=bold)
        if fp:
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
        try:
            return ImageFont.load_default()
        except Exception:
            return None

    def _parse_hex_color(self, color):
        if not color or color == '' or color == 'None':
            return None
        if isinstance(color, tuple):
            if len(color) == 3:
                return color
            if len(color) == 4:
                return color
            return None
        color = str(color)
        if color.startswith('#'):
            try:
                h = color.lstrip('#')
                if len(h) == 6:
                    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
                if len(h) == 3:
                    return (int(h[0] * 2, 16), int(h[1] * 2, 16), int(h[2] * 2, 16))
            except Exception:
                pass
        named = {
            'white': (255, 255, 255), 'black': (0, 0, 0),
            'red': (255, 0, 0), 'green': (0, 255, 0), 'blue': (0, 0, 255),
            'yellow': (255, 255, 0), 'cyan': (0, 255, 255), 'magenta': (255, 0, 255),
            'gray': (128, 128, 128), 'grey': (128, 128, 128),
            'orange': (255, 165, 0), 'purple': (128, 0, 128),
            'brown': (165, 42, 42), 'pink': (255, 192, 203),
            'lightgray': (211, 211, 211), 'lightgrey': (211, 211, 211),
            'darkgray': (169, 169, 169), 'darkgrey': (169, 169, 169),
        }
        return named.get(color.lower())

    def _render_canvas_item(self, draw, img, canvas, item_id, item_type, pil_fonts, scale=1):
        coords = canvas.coords(item_id)
        if not coords:
            return

        coords = [c * scale for c in coords]

        opts = {}
        for key in ['fill', 'outline', 'width', 'dash', 'text', 'font', 'anchor', 'angle', 'stipple']:
            try:
                opts[key] = canvas.itemcget(item_id, key)
            except Exception:
                opts[key] = ''
        opts['tags'] = ' '.join(canvas.gettags(item_id))

        if item_type == 'line':
            self._pil_line(draw, coords, opts)
        elif item_type == 'rectangle':
            self._pil_rect(draw, coords, opts)
        elif item_type == 'polygon':
            self._pil_polygon(draw, coords, opts)
        elif item_type == 'oval':
            self._pil_oval(draw, coords, opts)
        elif item_type == 'text':
            self._pil_text(draw, img, coords, opts, pil_fonts)

    def _pil_line(self, draw, coords, opts):
        if len(coords) < 4:
            return
        color = self._parse_hex_color(opts.get('fill', ''))
        if not color:
            color = self._parse_hex_color(opts.get('outline', ''))
        if not color:
            return
        w = max(1, int(float(opts.get('width', '1'))))
        dash = opts.get('dash', '')
        stipple = opts.get('stipple', '')
        if stipple:
            color = color + (128,)
        if dash:
            for i in range(0, len(coords) - 2, 2):
                self._pil_dashed_line(draw, coords[i:i + 4], color, w, dash)
        else:
            draw.line(coords, fill=color, width=w)

    def _pil_rect(self, draw, coords, opts):
        if len(coords) < 4:
            return
        x0, y0, x1, y1 = coords[0], coords[1], coords[2], coords[3]
        fill_c = self._parse_hex_color(opts.get('fill', ''))
        outline_c = self._parse_hex_color(opts.get('outline', ''))
        w = max(1, int(float(opts.get('width', '1'))))
        dash = opts.get('dash', '')
        if fill_c:
            draw.rectangle([x0, y0, x1, y1], fill=fill_c)
        if outline_c:
            if dash:
                self._pil_dashed_rect(draw, [x0, y0, x1, y1], outline_c, w, dash)
            else:
                draw.rectangle([x0, y0, x1, y1], outline=outline_c, width=w)

    def _pil_polygon(self, draw, coords, opts):
        if len(coords) < 6:
            return
        pts = [(coords[i], coords[i + 1]) for i in range(0, len(coords), 2)]
        fill_c = self._parse_hex_color(opts.get('fill', ''))
        outline_c = self._parse_hex_color(opts.get('outline', ''))
        w = max(1, int(float(opts.get('width', '1'))))
        dash = opts.get('dash', '')
        if fill_c:
            draw.polygon(pts, fill=fill_c)
        if outline_c:
            if dash:
                for i in range(len(pts)):
                    p1, p2 = pts[i], pts[(i + 1) % len(pts)]
                    self._pil_dashed_line(draw, [p1[0], p1[1], p2[0], p2[1]], outline_c, w, dash)
            else:
                for i in range(len(pts)):
                    p1, p2 = pts[i], pts[(i + 1) % len(pts)]
                    draw.line([p1[0], p1[1], p2[0], p2[1]], fill=outline_c, width=w)

    def _pil_oval(self, draw, coords, opts):
        if len(coords) < 4:
            return
        fill_c = self._parse_hex_color(opts.get('fill', ''))
        outline_c = self._parse_hex_color(opts.get('outline', ''))
        w = max(1, int(float(opts.get('width', '1'))))
        if fill_c:
            draw.ellipse(coords, fill=fill_c)
        if outline_c:
            draw.ellipse(coords, outline=outline_c, width=w)

    _TK_TO_PIL_ANCHOR = {
        'nw': 'la', 'n': 'ma', 'ne': 'ra',
        'w': 'lm', 'center': 'mm', 'e': 'rm',
        'sw': 'ld', 's': 'md', 'se': 'rd',
    }

    def _pil_text(self, draw, img, coords, opts, pil_fonts):
        text = opts.get('text', '')
        if not text:
            return
        color = self._parse_hex_color(opts.get('fill', ''))
        if not color:
            return
        x, y = coords[0], coords[1]
        tk_anchor = opts.get('anchor', 'nw')
        angle = float(opts.get('angle', '0'))
        tags = opts.get('tags', '')

        if '_title' in tags:
            current_pil_font = pil_fonts.get('title')
        elif '_xlabel' in tags:
            current_pil_font = pil_fonts.get('xlabel')
        elif '_ylabel' in tags:
            current_pil_font = pil_fonts.get('ylabel')
        elif '_xtick' in tags:
            current_pil_font = pil_fonts.get('xtick')
        elif '_ytick' in tags:
            current_pil_font = pil_fonts.get('ytick')
        else:
            current_pil_font = pil_fonts.get('default')

        if not current_pil_font:
            return

        pil_anchor = self._TK_TO_PIL_ANCHOR.get(tk_anchor, 'la')

        if angle != 0:
            from PIL import Image as PILImage
            from PIL import ImageDraw as PILImageDraw
            bbox = current_pil_font.getbbox(text)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            padding = 20
            size = int(max(tw, th) * 1.5 + padding * 2)
            txt_img = PILImage.new('RGBA', (size, size), (0, 0, 0, 0))
            txt_draw = PILImageDraw.Draw(txt_img)
            txt_draw.text((size // 2, size // 2), text, font=current_pil_font,
                          fill=color, anchor=pil_anchor)
            txt_img = txt_img.rotate(angle, expand=True, resample=PILImage.BICUBIC)
            img.paste(txt_img, (int(x - txt_img.width // 2), int(y - txt_img.height // 2)), txt_img)
        else:
            draw.text((x, y), text, font=current_pil_font, fill=color, anchor=pil_anchor)

    def _pil_dashed_line(self, draw, coords, color, width, dash):
        import math
        x0, y0, x1, y1 = coords
        dx, dy = x1 - x0, y1 - y0
        length = math.sqrt(dx * dx + dy * dy)
        if length < 1:
            return
        ux, uy = dx / length, dy / length
        try:
            dash_len = float(dash)
        except Exception:
            dash_len = 4
        pos = 0
        on = True
        while pos < length:
            seg = min(dash_len, length - pos)
            if on:
                sx, sy = x0 + ux * pos, y0 + uy * pos
                ex, ey = sx + ux * seg, sy + uy * seg
                draw.line([sx, sy, ex, ey], fill=color, width=width)
            pos += seg
            on = not on

    def _pil_dashed_rect(self, draw, coords, color, width, dash):
        x0, y0, x1, y1 = coords
        edges = [
            [x0, y0, x1, y0],
            [x1, y0, x1, y1],
            [x1, y1, x0, y1],
            [x0, y1, x0, y0],
        ]
        for edge in edges:
            self._pil_dashed_line(draw, edge, color, width, dash)

    def _render_image_layer(self, img, layer, cw, ch, scale=1):
        from PIL import Image as PILImage
        try:
            pil_img = PILImage.open(layer.image_path).convert('RGBA')
            lx = int(layer.x * cw * scale)
            ly = int(layer.y * ch * scale)
            lw = int(layer.w * cw * scale)
            lh = int(layer.h * ch * scale)
            pil_img = pil_img.resize((lw, lh), PILImage.LANCZOS)
            if layer.alpha < 1.0:
                alpha = int(layer.alpha * 255)
                r, g, b, a = pil_img.split()
                a = a.point(lambda p: min(p, alpha))
                pil_img = PILImage.merge('RGBA', (r, g, b, a))
            img.paste(pil_img, (lx, ly), pil_img)
        except Exception:
            pass

    def _create_color_preview(self, parent, hex_var, command=None):
        btn = tk.Button(parent, text='  ', bg=hex_var.get(), width=3, relief='ridge',
                        command=command)
        btn.pack(side=tk.LEFT, padx=(0, 5))
        return btn

    def _pick_color_and_update(self, attr_name, hex_var_name, btn_attr_name=None, title="选择颜色"):
        c = colorchooser.askcolor(title=title)
        if c[1]:
            setattr(self, attr_name, c[1])
            getattr(self, hex_var_name).set(c[1])
            if btn_attr_name:
                btn = getattr(self, btn_attr_name, None)
                if btn:
                    btn.config(bg=c[1])
            self.schedule_redraw()

    def _on_color_hex_changed(self, hex_var, attr_name, btn_attr_name):
        val = hex_var.get()
        if val.startswith('#') and len(val) == 7:
            setattr(self, attr_name, val)
            btn = getattr(self, btn_attr_name, None)
            if btn:
                btn.config(bg=val)
            self.schedule_redraw()

    def _pick_spine_color(self, spine_key):
        c = colorchooser.askcolor(title=f'选择{spine_key}边框颜色')
        if c[1]:
            setattr(self, f'spine_{spine_key}_color', c[1])
            getattr(self, f'spine_{spine_key}_color_hex').set(c[1])
            btn = getattr(self, f'spine_{spine_key}_color_btn', None)
            if btn:
                btn.config(bg=c[1])
            self.schedule_redraw()

    def _reset_element_offset(self, element_name):
        for layer in self.canvas_engine.layers:
            if isinstance(layer, ElevationLayer):
                layer.set_element_offset(element_name, 0, 0)
                self.canvas_engine.redraw_one(layer)
                self.log_msg(f"已复位{element_name}位置")
                return

    def _toggle_line_ui(self):
        if self.line_show_var.get():
            self.line_content_frame.pack(fill=tk.X, padx=5, pady=2)
        else:
            self.line_content_frame.pack_forget()
        self.schedule_redraw()

    def _toggle_fill_ui(self):
        if self.fill_enabled.get():
            self.fill_content_frame.pack(fill=tk.X, padx=5, pady=2)
        else:
            self.fill_content_frame.pack_forget()
        self.schedule_redraw()

    def _toggle_bar_ui(self):
        if self.bar_mode.get():
            self.bar_frame.pack(fill=tk.X, padx=5, pady=2)
        else:
            self.bar_frame.pack_forget()
        self.schedule_redraw()

    def _toggle_gap_ui(self):
        if self.bar_gap_auto.get():
            if hasattr(self, 'bar_gap_px_entry'):
                self.bar_gap_px_entry.config(state='disabled')
        else:
            if hasattr(self, 'bar_gap_px_entry'):
                self.bar_gap_px_entry.config(state='normal')
        self.schedule_redraw()

    def _toggle_xtick_ui(self):
        if self.show_xtick_var.get():
            self.xtick_content_frame.pack(fill=tk.X, padx=5, pady=2)
        else:
            self.xtick_content_frame.pack_forget()
        self.schedule_redraw()

    def _toggle_ytick_ui(self):
        if self.show_ytick_var.get():
            self.ytick_content_frame.pack(fill=tk.X, padx=5, pady=2)
        else:
            self.ytick_content_frame.pack_forget()
        self.schedule_redraw()

    def _update_fill_ui(self):
        if self.fill_type.get() == 'solid':
            self.solid_fill_frame.pack(fill=tk.X, padx=5, pady=2)
            self.grad_fill_frame.pack_forget()
        else:
            self.solid_fill_frame.pack_forget()
            self.grad_fill_frame.pack(fill=tk.X, padx=5, pady=2)
        self.schedule_redraw()

    def _update_grid_ui(self):
        if self.grid_mode.get() == 'manual':
            self.grid_manual_frame.pack(fill=tk.X, padx=5, pady=2)
        else:
            self.grid_manual_frame.pack_forget()
        self.schedule_redraw()

    def _update_border_ui(self):
        if self.show_border.get():
            self.border_opts.pack(fill=tk.X, padx=5, pady=2)
        else:
            self.border_opts.pack_forget()
        self.schedule_redraw()

    def _update_axis_ui(self):
        if self.show_axis.get():
            self.axis_opts.pack(fill=tk.X, padx=5, pady=2)
        else:
            self.axis_opts.pack_forget()
        self.schedule_redraw()

    def _update_title_font_ui(self):
        self._update_label_font_ui('title')

    def _update_xlabel_font_ui(self):
        self._update_label_font_ui('xlabel')

    def _update_ylabel_font_ui(self):
        self._update_label_font_ui('ylabel')

    def _update_grad_color_buttons(self):
        for widget in self.grad_color_frame.winfo_children():
            widget.destroy()
        self.grad_color_buttons.clear()
        
        for i, stop in enumerate(self.fill_grad_stops):
            row = ttk.Frame(self.grad_color_frame)
            row.pack(fill=tk.X, pady=1)
            if stop['position'] == 100:
                label_text = "最高海拔"
            elif stop['position'] == 0:
                label_text = "最低海拔"
            else:
                label_text = f"位置{i + 1}"
            ttk.Label(row, text=label_text).pack(side=tk.LEFT, padx=2)
            hex_var = tk.StringVar(value=stop['color'])
            hex_var.trace('w', lambda *a, idx=i, hv=hex_var: self._on_grad_color_changed(idx, hv))
            preview = tk.Button(row, text='  ', bg=stop['color'], width=3, relief='ridge',
                                command=lambda idx=i: self._pick_grad_color(idx))
            preview.pack(side=tk.LEFT, padx=(5, 2))
            ttk.Entry(row, textvariable=hex_var, width=9).pack(side=tk.LEFT, padx=2)
            self.grad_color_buttons.append((row, preview, None, hex_var))

        btn_row = ttk.Frame(self.grad_color_frame)
        btn_row.pack(fill=tk.X, pady=2)
        if len(self.fill_grad_stops) < 5:
            add_btn = ttk.Button(btn_row, text="+", width=3, 
                                command=self._add_grad_color_stop)
            add_btn.pack(side=tk.LEFT, padx=2)
        if len(self.fill_grad_stops) > 2:
            del_btn = ttk.Button(btn_row, text="-", width=3, 
                                command=self._remove_grad_color_stop)
            del_btn.pack(side=tk.LEFT, padx=2)

    def _add_grad_color_stop(self):
        if len(self.fill_grad_stops) < 5:
            positions = [s['position'] for s in self.fill_grad_stops]
            positions.sort()
            
            new_pos = 50
            left_color = '#3366FF'
            right_color = '#FF6666'
            if len(positions) >= 2:
                for i in range(len(positions) - 1):
                    gap = positions[i + 1] - positions[i]
                    if gap > 10:
                        new_pos = positions[i] + gap // 2
                        for s in self.fill_grad_stops:
                            if s['position'] == positions[i]:
                                left_color = s['color']
                            if s['position'] == positions[i + 1]:
                                right_color = s['color']
                        break
            
            t = (new_pos - positions[0]) / max(positions[-1] - positions[0], 1)
            r1, g1, b1 = int(left_color[1:3], 16), int(left_color[3:5], 16), int(left_color[5:7], 16)
            r2, g2, b2 = int(right_color[1:3], 16), int(right_color[3:5], 16), int(right_color[5:7], 16)
            r = max(0, min(255, int(r1 * (1 - t) + r2 * t)))
            g = max(0, min(255, int(g1 * (1 - t) + g2 * t)))
            b = max(0, min(255, int(b1 * (1 - t) + b2 * t)))
            new_color = f'#{r:02X}{g:02X}{b:02X}'
            
            self.fill_grad_stops.append({'position': new_pos, 'color': new_color})
            self.fill_grad_stops.sort(key=lambda x: -x['position'])
            self._update_grad_color_buttons()
            self.schedule_redraw()

    def _remove_grad_color_stop(self):
        if len(self.fill_grad_stops) > 2:
            del self.fill_grad_stops[-2]
            self._update_grad_color_buttons()
            self.schedule_redraw()

    def _on_grad_pos_changed(self, idx, var):
        try:
            v = int(var.get())
            v = max(0, min(100, v))
            self.fill_grad_stops[idx]['position'] = v
            self.schedule_redraw()
        except Exception:
            pass

    def _on_grad_color_changed(self, idx, var):
        val = var.get()
        if val.startswith('#') and len(val) == 7:
            self.fill_grad_stops[idx]['color'] = val
            self.schedule_redraw()

    def _pick_grad_color(self, idx):
        c = colorchooser.askcolor(title=f'选择渐变颜色 {idx + 1}')
        if c[1]:
            self.fill_grad_stops[idx]['color'] = c[1]
            self._update_grad_color_buttons()
            self.schedule_redraw()

    def _update_track_grad_buttons(self):
        for widget in self.track_grad_color_frame.winfo_children():
            widget.destroy()
        self.track_grad_color_buttons.clear()
        
        for i, stop in enumerate(self.track_grad_stops):
            row = ttk.Frame(self.track_grad_color_frame)
            row.pack(fill=tk.X, pady=1)
            if stop['position'] == 100:
                label_text = "最高海拔"
            elif stop['position'] == 0:
                label_text = "最低海拔"
            else:
                label_text = f"位置{i + 1}"
            ttk.Label(row, text=label_text).pack(side=tk.LEFT, padx=2)
            hex_var = tk.StringVar(value=stop['color'])
            hex_var.trace('w', lambda *a, idx=i, hv=hex_var: self._on_track_grad_color_changed(idx, hv))
            preview = tk.Button(row, text='  ', bg=stop['color'], width=3, relief='ridge',
                                command=lambda idx=i: self._pick_track_grad_color(idx))
            preview.pack(side=tk.LEFT, padx=(5, 2))
            ttk.Entry(row, textvariable=hex_var, width=9).pack(side=tk.LEFT, padx=2)
            self.track_grad_color_buttons.append((row, preview, None, hex_var))

        btn_row = ttk.Frame(self.track_grad_color_frame)
        btn_row.pack(fill=tk.X, pady=2)
        if len(self.track_grad_stops) < 5:
            add_btn = ttk.Button(btn_row, text="+", width=3, 
                                command=self._add_track_grad_color_stop)
            add_btn.pack(side=tk.LEFT, padx=2)
        if len(self.track_grad_stops) > 2:
            del_btn = ttk.Button(btn_row, text="-", width=3, 
                                command=self._remove_track_grad_color_stop)
            del_btn.pack(side=tk.LEFT, padx=2)

    def _add_track_grad_color_stop(self):
        if len(self.track_grad_stops) < 5:
            positions = [s['position'] for s in self.track_grad_stops]
            positions.sort()
            
            new_pos = 50
            left_color = '#3366FF'
            right_color = '#FF6666'
            if len(positions) >= 2:
                for i in range(len(positions) - 1):
                    gap = positions[i + 1] - positions[i]
                    if gap > 10:
                        new_pos = positions[i] + gap // 2
                        for s in self.track_grad_stops:
                            if s['position'] == positions[i]:
                                left_color = s['color']
                            if s['position'] == positions[i + 1]:
                                right_color = s['color']
                        break
            
            t = (new_pos - positions[0]) / max(positions[-1] - positions[0], 1)
            r1, g1, b1 = int(left_color[1:3], 16), int(left_color[3:5], 16), int(left_color[5:7], 16)
            r2, g2, b2 = int(right_color[1:3], 16), int(right_color[3:5], 16), int(right_color[5:7], 16)
            r = max(0, min(255, int(r1 * (1 - t) + r2 * t)))
            g = max(0, min(255, int(g1 * (1 - t) + g2 * t)))
            b = max(0, min(255, int(b1 * (1 - t) + b2 * t)))
            new_color = f'#{r:02X}{g:02X}{b:02X}'
            
            self.track_grad_stops.append({'position': new_pos, 'color': new_color})
            self.track_grad_stops.sort(key=lambda x: -x['position'])
            self._update_track_grad_buttons()
            self.schedule_redraw()

    def _remove_track_grad_color_stop(self):
        if len(self.track_grad_stops) > 2:
            self.track_grad_stops.pop()
            self._update_track_grad_buttons()
            self.schedule_redraw()

    def _on_track_grad_pos_changed(self, idx, var):
        try:
            v = int(var.get())
            v = max(0, min(100, v))
            self.track_grad_stops[idx]['position'] = v
            self._sync_track_grad()
        except Exception:
            pass

    def _on_track_grad_color_changed(self, idx, var):
        val = var.get()
        if val.startswith('#') and len(val) == 7:
            self.track_grad_stops[idx]['color'] = val
            self._sync_track_grad()

    def _pick_track_grad_color(self, idx):
        c = colorchooser.askcolor(title=f'选择轨迹渐变颜色 {idx + 1}')
        if c[1]:
            self.track_grad_stops[idx]['color'] = c[1]
            self._update_track_grad_buttons()
            self._sync_track_grad()

    def _update_track_grad_ui(self):
        if self.track_grad_enabled.get():
            self.track_grad_frame.pack(fill=tk.X, padx=5, pady=2)
            self.track_solid_frame.pack_forget()
        else:
            self.track_grad_frame.pack_forget()
            self.track_solid_frame.pack(fill=tk.X, padx=5, pady=2)
        self.update_track_element()

    def _sync_track_grad(self):
        for layer in self.canvas_engine.layers:
            if isinstance(layer, TrackLayer):
                layer.track_grad_enabled = self.track_grad_enabled.get()
                layer.track_grad_stops = [dict(s) for s in self.track_grad_stops]
                try:
                    layer.track_grad_smoothness = max(0, min(10, int(self.track_grad_smoothness.get())))
                except Exception:
                    layer.track_grad_smoothness = 5
                self.canvas_engine.redraw_one(layer)
                return

    def _adjust_bar_density(self, delta):
        try:
            v = int(self.bar_density.get()) + delta
            v = max(1, min(10, v))
            self.bar_density.set(str(v))
            self.schedule_redraw()
        except Exception:
            pass

    def _adjust_track_width(self, delta):
        try:
            v = float(self.track_width_var.get()) + delta
            v = max(0.5, min(10.0, v))
            self.track_width_var.set(f'{v:.1f}')
            self.update_track_element()
        except Exception:
            pass

    def _adjust_line_width(self, delta):
        try:
            v = float(self.line_width_var.get()) + delta
            v = max(0.5, min(10.0, v))
            self.line_width_var.set(f'{v:.1f}')
            self.schedule_redraw()
        except Exception:
            pass

    def _adjust_track_smoothness(self, delta):
        try:
            v = int(self.track_grad_smoothness.get()) + delta
            v = max(0, min(10, v))
            self.track_grad_smoothness.set(str(v))
            self._sync_track_grad()
        except Exception:
            pass

    def adjust_alpha(self, var, delta):
        try:
            v = int(var.get()) + delta
            v = max(0, min(100, v))
            var.set(str(v))
            self.schedule_redraw()
        except Exception:
            pass

    def adjust_smoothness(self, delta):
        try:
            v = int(self.fill_grad_smoothness.get()) + delta
            v = max(0, min(10, v))
            self.fill_grad_smoothness.set(str(v))
            self.schedule_redraw()
        except Exception:
            pass

    def adjust_size(self, var, delta):
        try:
            v = int(var.get()) + delta
            v = max(6, min(48, v))
            var.set(str(v))
            self.schedule_redraw()
        except Exception:
            pass

    def _validate_range_var(self, var, min_val, max_val, name):
        try:
            v = int(round(float(var.get())))
            if v < min_val or v > max_val:
                messagebox.showwarning("提示", f"{name}值应在 {min_val}-{max_val} 之间")
                v = max(min_val, min(max_val, v))
            var.set(str(v))
            self.schedule_redraw()
        except Exception:
            pass

    def schedule_redraw(self):
        if self.redraw_job:
            self.root.after_cancel(self.redraw_job)
        self.redraw_job = self.root.after(100, self._do_redraw)

    def _do_redraw(self):
        self.redraw_job = None
        for layer in self.canvas_engine.layers:
            if isinstance(layer, ElevationLayer):
                self.canvas_engine.redraw_one(layer)
                return

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[
            ("GPS 文件", "*.fit *.gpx *.kml"),
            ("所有文件", "*.*")
        ])
        if not path:
            return
        try:
            self.points = load_points(path)
            if not self.points:
                messagebox.showerror("错误", "文件解析失败或无有效轨迹点")
                return
            dist, elev = compute_distance_elevation(self.points)
            self.current_file = path
            self.file_label.config(text=os.path.basename(path))
            self.log_msg(f"已加载: {os.path.basename(path)} ({len(self.points)} 点, {dist[-1] / 1000:.2f} km)")
            self.plot_profile()
        except Exception as e:
            messagebox.showerror("错误", f"文件加载失败: {e}")

    def export_dialog(self):
        if not self._require_file():
            return
        top = tk.Toplevel(self.root)
        top.title("导出")
        top.geometry("350x250")
        ttk.Label(top, text="选择导出格式:").pack(pady=10)
        ttk.Button(top, text="导出GPX文件", command=lambda: self._do_export('gpx', top)).pack(pady=5, fill=tk.X, padx=50)
        ttk.Button(top, text="导出KML文件", command=lambda: self._do_export('kml', top)).pack(pady=5, fill=tk.X, padx=50)
        ttk.Button(top, text="导出PNG图片文件(透明底)", command=lambda: self.export_png(top, transparent=True)).pack(pady=5, fill=tk.X, padx=50)
        ttk.Button(top, text="导出PNG图片文件(白底)", command=lambda: self.export_png(top, transparent=False)).pack(pady=5, fill=tk.X, padx=50)

    def _do_export(self, fmt, top):
        ext = f'.{fmt}'
        fname = filedialog.asksaveasfilename(defaultextension=ext,
                                             filetypes=[(fmt.upper(), f'*{ext}')])
        if not fname:
            return
        try:
            if fmt == 'gpx':
                export_to_gpx(self.points, fname)
            else:
                export_to_kml(self.points, fname)
            self.log_msg(f"已导出: {fname}")
            messagebox.showinfo("成功", f"文件已导出到：{fname}")
            top.destroy()
        except Exception as e:
            messagebox.showerror("错误", f"导出失败: {e}")

    def log_msg(self, msg):
        self.log.config(state='normal')
        self.log.insert(tk.END, msg + '\n')
        self.log.see(tk.END)
        self.log.config(state='disabled')

    def _on_left_canvas_configure(self, event):
        self.left_canvas.itemconfig("inner_frame", width=event.width)
        self.left_canvas.configure(scrollregion=self.left_canvas.bbox("all"))

    def pick_track_color(self):
        c = colorchooser.askcolor(title='选择轨迹颜色')
        if c[1]:
            self.track_color = c[1]
            self.track_color_hex.set(c[1])
            self.update_track_element()

    def pick_track_bg_color(self):
        c = colorchooser.askcolor(title='选择轨迹背景颜色')
        if c[1]:
            self.track_bg_color = c[1]
            self.track_bg_color_hex.set(c[1])
            self.update_track_element()