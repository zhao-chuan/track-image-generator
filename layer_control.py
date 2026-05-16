# -*- coding: utf-8 -*-
"""
图层控制面板模块。

提供 CollapsibleSection 折叠面板组件和 LayerControlPanel 图层管理面板，
支持图层的排序、删除、透明度调整、位置/大小编辑和叠加模式切换。
"""

import tkinter as tk
from tkinter import ttk


class CollapsibleSection:
    def __init__(self, parent, title):
        self.top_sep = ttk.Separator(parent, orient='horizontal')
        self.top_sep.pack(fill=tk.X, padx=5, pady=(0, 0))
        self.frame = ttk.Frame(parent)
        self.frame.pack(fill=tk.X, padx=5, pady=(2, 2))
        self.visible = tk.BooleanVar(value=False)
        self.btn = tk.Button(self.frame, text=f"\u25b8 {title}", anchor='w', font=("", 11, "bold"),
                             bd=0, padx=10, pady=4, relief='flat', command=self.toggle)
        self.btn.pack(fill=tk.X)
        self.body = ttk.Frame(parent)

    def toggle(self):
        if self.visible.get():
            self.body.pack_forget()
            self.btn.config(text=f"\u25b8 {self.btn['text'][2:]}")
            self.visible.set(False)
        else:
            self.body.pack(fill=tk.X, padx=10, pady=(2, 2), after=self.frame)
            self.btn.config(text=f"\u25bc {self.btn['text'][2:]}")
            self.visible.set(True)


class LayerControlPanel(ttk.Frame):
    def __init__(self, parent, engine, app):
        super().__init__(parent, width=200)
        self.pack_propagate(False)
        self.engine = engine
        self.app = app
        self._widgets = []

        ttk.Label(self, text="图层管理", font=("", 11, "bold")).pack(pady=(5, 5))
        self.list_frame = ttk.Frame(self)
        self.list_frame.pack(fill=tk.BOTH, expand=True, padx=2)

    def _clamp(self, var, min_v=0.0, max_v=1.0):
        try:
            v = float(var.get())
            var.set(str(max(min_v, min(max_v, v))))
        except Exception:
            var.set(str(min_v))

    def refresh(self):
        for w in self._widgets:
            for c in w.winfo_children():
                c.destroy()
            w.destroy()
        self._widgets.clear()

        for i, layer in enumerate(self.engine.layers):
            f = ttk.LabelFrame(self.list_frame, text=f"#{len(self.engine.layers) - i} {layer.name}")
            f.pack(fill=tk.X, padx=2, pady=2)

            btn_row = ttk.Frame(f)
            btn_row.pack(fill=tk.X, pady=1)
            if i < len(self.engine.layers) - 1:
                ttk.Button(btn_row, text="↑", width=3,
                           command=lambda idx=i: self._up(idx)).pack(side=tk.LEFT, padx=1)
            if i > 0:
                ttk.Button(btn_row, text="↓", width=3,
                           command=lambda idx=i: self._down(idx)).pack(side=tk.LEFT, padx=1)
            ttk.Button(btn_row, text="删除", width=5,
                       command=lambda idx=i: self._del(idx)).pack(side=tk.RIGHT, padx=1)

            alpha_frame = ttk.Frame(f)
            alpha_frame.pack(fill=tk.X, pady=1)
            ttk.Label(alpha_frame, text="透明度:").pack(side=tk.LEFT, padx=2)
            alpha_var = tk.DoubleVar(value=layer.alpha * 100)

            def make_alpha_cb(lyr, av):
                def cb(val):
                    try:
                        lyr.alpha = float(val) / 100.0
                        self.engine.redraw_one(lyr)
                    except Exception:
                        pass
                return cb

            ttk.Scale(alpha_frame, from_=0, to=100, variable=alpha_var,
                      command=make_alpha_cb(layer, alpha_var)).pack(side=tk.LEFT, fill=tk.X, expand=True)

            pos_frame = ttk.LabelFrame(f, text="位置 / 大小")
            pos_frame.pack(fill=tk.X, padx=2, pady=2)

            x_var = tk.StringVar(value=f'{layer.x:.3f}')
            y_var = tk.StringVar(value=f'{layer.y:.3f}')
            w_var = tk.StringVar(value=f'{layer.w:.3f}')
            h_var = tk.StringVar(value=f'{layer.h:.3f}')

            def make_pos_cb(lyr, attr, var):
                def cb():
                    self._clamp(var)
                    try:
                        setattr(lyr, attr, float(var.get()))
                        self.engine.redraw_one(lyr)
                    except Exception:
                        pass
                return cb

            def make_step_cb(lyr, attr, var, delta):
                def cb():
                    try:
                        v = float(var.get()) + delta
                        v = max(0.0, min(1.0, v))
                        var.set(f'{v:.3f}')
                        setattr(lyr, attr, v)
                        self.engine.redraw_one(lyr)
                    except Exception:
                        pass
                return cb

            for label, attr, var in [('左:', 'x', x_var), ('上:', 'y', y_var)]:
                row = ttk.Frame(pos_frame)
                row.pack(fill=tk.X, pady=1)
                ttk.Label(row, text=label, width=3).pack(side=tk.LEFT)
                e = ttk.Entry(row, textvariable=var, width=6)
                e.pack(side=tk.LEFT, padx=(0, 1))
                cb = make_pos_cb(layer, attr, var)
                e.bind('<Return>', lambda e, c=cb: c())
                e.bind('<FocusOut>', lambda e, c=cb: c())
                ttk.Button(row, text="+", width=2,
                           command=make_step_cb(layer, attr, var, 0.02)).pack(side=tk.LEFT, padx=0)
                ttk.Button(row, text="-", width=2,
                           command=make_step_cb(layer, attr, var, -0.02)).pack(side=tk.LEFT, padx=0)

            if layer.type == 'elevation':
                for label, attr, var in [('宽:', 'w', w_var), ('高:', 'h', h_var)]:
                    row = ttk.Frame(pos_frame)
                    row.pack(fill=tk.X, pady=1)
                    ttk.Label(row, text=label, width=3).pack(side=tk.LEFT)
                    e = ttk.Entry(row, textvariable=var, width=6)
                    e.pack(side=tk.LEFT, padx=(0, 1))
                    cb = make_pos_cb(layer, attr, var)
                    e.bind('<Return>', lambda e, c=cb: c())
                    e.bind('<FocusOut>', lambda e, c=cb: c())
                    ttk.Button(row, text="+", width=2,
                               command=make_step_cb(layer, attr, var, 0.02)).pack(side=tk.LEFT, padx=0)
                    ttk.Button(row, text="-", width=2,
                               command=make_step_cb(layer, attr, var, -0.02)).pack(side=tk.LEFT, padx=0)
            else:
                size_var = tk.StringVar(value=f'{layer.w:.3f}')

                def make_size_step_cb(lyr, var, delta):
                    def cb():
                        try:
                            v = float(var.get()) + delta
                            v = max(0.05, min(1.0, v))
                            var.set(f'{v:.3f}')
                            lyr.w = v
                            lyr.h = v
                            self.engine.redraw_one(lyr)
                        except Exception:
                            pass
                    return cb

                def make_size_cb(lyr, var):
                    def cb():
                        try:
                            v = float(var.get())
                            v = max(0.05, min(1.0, v))
                            var.set(f'{v:.3f}')
                            lyr.w = v
                            lyr.h = v
                            self.engine.redraw_one(lyr)
                        except Exception:
                            pass
                    return cb

                size_row = ttk.Frame(pos_frame)
                size_row.pack(fill=tk.X, pady=1)
                ttk.Label(size_row, text="大小:", width=3).pack(side=tk.LEFT)
                size_e = ttk.Entry(size_row, textvariable=size_var, width=6)
                size_e.pack(side=tk.LEFT, padx=(0, 1))
                size_cb = make_size_cb(layer, size_var)
                size_e.bind('<Return>', lambda e, c=size_cb: c())
                size_e.bind('<FocusOut>', lambda e, c=size_cb: c())
                ttk.Button(size_row, text="+", width=2,
                           command=make_size_step_cb(layer, size_var, 0.02)).pack(side=tk.LEFT, padx=0)
                ttk.Button(size_row, text="-", width=2,
                           command=make_size_step_cb(layer, size_var, -0.02)).pack(side=tk.LEFT, padx=0)

            overlay_var = tk.BooleanVar(value=layer.overlay_mode)

            def make_ov_cb(lyr, ov):
                def cb():
                    lyr.overlay_mode = ov.get()
                    self.engine.redraw_one(lyr)
                return cb

            ttk.Checkbutton(f, text="叠加模式（透明背景、隐藏标注）",
                            variable=overlay_var, command=make_ov_cb(layer, overlay_var)).pack(anchor=tk.W, padx=5, pady=1)

            self._widgets.append(f)

    def _reset_element_positions(self, layer, element_name=None):
        if element_name:
            layer.set_element_offset(element_name, 0, 0)
        else:
            layer._element_offsets = {'title': (0, 0), 'xlabel': (0, 0), 'ylabel': (0, 0)}
        self.engine.redraw_one(layer)

    def _up(self, idx):
        self.engine.move_up(idx)
        self.refresh()

    def _down(self, idx):
        self.engine.move_down(idx)
        self.refresh()

    def _del(self, idx):
        self.engine.remove_layer(idx)
        self.refresh()