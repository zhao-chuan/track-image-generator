# -*- coding: utf-8 -*-
"""
画布引擎模块。

提供 CanvasEngine 类，管理 Tkinter Canvas 上的图层渲染、拖动、缩放、
元素位置调整等交互功能。
"""

import tkinter as tk


class CanvasEngine:
    GHOST_TAG = '_ghost_rect'

    def __init__(self, parent):
        self.widget = tk.Canvas(parent, bg='white', highlightthickness=0)
        self.layers = []
        self._configure_job = None
        self._redraw_job = None
        self._is_drawing = False

        self._drag_active = False
        self._resize_active = False
        self._drag_layer = None
        self._drag_start_x = 0
        self._drag_start_y = 0
        self._drag_start_layer_x = 0
        self._drag_start_layer_y = 0
        self._resize_corner = None
        self._resize_start_w = 0
        self._resize_start_h = 0

        self.widget.bind('<Configure>', self._on_configure)
        self.widget.bind('<ButtonPress-1>', self._on_press)
        self.widget.bind('<B1-Motion>', self._on_drag)
        self.widget.bind('<ButtonRelease-1>', self._on_release)

    def _on_configure(self, event):
        if self._configure_job:
            self.widget.after_cancel(self._configure_job)
        self._configure_job = self.widget.after(200, self._do_configure)

    def _do_configure(self):
        self._configure_job = None
        cw = self.widget.winfo_width()
        ch = self.widget.winfo_height()
        if cw > 0 and ch > 0 and not self._is_drawing:
            self.redraw()

    def _draw_layer(self, layer):
        if not layer.visible:
            self.widget.delete(layer.tag)
            return
        try:
            layer.draw(self.widget, self.widget.winfo_width(), self.widget.winfo_height())
        except Exception as e:
            print(f"绘制 {layer.name} 失败: {e}")

    def add_layer(self, layer):
        self.layers.append(layer)
        self._draw_layer(layer)
        self._fix_z_order()

    def remove_layer(self, index):
        if 0 <= index < len(self.layers):
            layer = self.layers.pop(index)
            self.widget.delete(layer.tag)
        self._fix_z_order()

    def move_up(self, index):
        if index < len(self.layers) - 1:
            self.layers[index], self.layers[index + 1] = self.layers[index + 1], self.layers[index]
            self._schedule_redraw()

    def move_down(self, index):
        if index > 0:
            self.layers[index], self.layers[index - 1] = self.layers[index - 1], self.layers[index]
            self._schedule_redraw()

    def _schedule_redraw(self):
        if self._redraw_job:
            self.widget.after_cancel(self._redraw_job)
        self._redraw_job = self.widget.after(50, self.redraw)

    def redraw(self):
        self._redraw_job = None
        if self._is_drawing:
            return
        self._is_drawing = True
        try:
            cw = self.widget.winfo_width()
            ch = self.widget.winfo_height()
            for layer in self.layers:
                self.widget.delete(layer.tag)
            for layer in self.layers:
                if layer.visible:
                    try:
                        layer.draw(self.widget, cw, ch)
                    except Exception as e:
                        print(f"绘制 {layer.name} 失败: {e}")
            self._fix_z_order()
        finally:
            self._is_drawing = False

    def redraw_one(self, layer, simplified=False):
        if self._is_drawing:
            return
        self._is_drawing = True
        try:
            self.widget.delete(layer.tag)
            if layer.visible:
                cw = self.widget.winfo_width()
                ch = self.widget.winfo_height()
                layer.draw(self.widget, cw, ch, simplified=simplified)
            self._fix_z_order()
        finally:
            self._is_drawing = False

    def _fix_z_order(self):
        for i, layer in enumerate(self.layers):
            self.widget.tag_raise(layer.tag)

    def hide_all_borders(self):
        for layer in self.layers:
            border_tag = f'{layer.tag}_border'
            self.widget.delete(border_tag)

    def show_all_borders(self):
        cw = self.widget.winfo_width()
        ch = self.widget.winfo_height()
        for layer in self.layers:
            if layer.visible:
                px = int(layer.x * cw)
                py = int(layer.y * ch)
                pw = int(layer.w * cw)
                ph = int(layer.h * ch)
                layer._draw_border(self.widget, px, py, pw, ph, layer.tag)
                self._draw_resize_handles(layer, px, py, pw, ph)

    def _draw_resize_handles(self, layer, px, py, pw, ph):
        handle_size = 8
        corners = [
            ('nw', px - handle_size // 2, py - handle_size // 2),
            ('ne', px + pw - handle_size // 2, py - handle_size // 2),
            ('sw', px - handle_size // 2, py + ph - handle_size // 2),
            ('se', px + pw - handle_size // 2, py + ph - handle_size // 2),
        ]
        for corner, hx, hy in corners:
            self.widget.create_rectangle(hx, hy, hx + handle_size, hy + handle_size,
                                         fill='white', outline='#3366CC', width=1,
                                         tags=(layer.tag, f'{layer.tag}_{corner}_handle'))

    def _find_layer_at_point(self, x, y):
        for layer in reversed(self.layers):
            if not layer.visible:
                continue
            cw = self.widget.winfo_width()
            ch = self.widget.winfo_height()
            px = int(layer.x * cw)
            py = int(layer.y * ch)
            pw = int(layer.w * cw)
            ph = int(layer.h * ch)
            if px <= x <= px + pw and py <= y <= py + ph:
                return layer
        return None

    def _find_resize_corner(self, x, y):
        handle_size = 12
        for layer in reversed(self.layers):
            if not layer.visible:
                continue
            cw = self.widget.winfo_width()
            ch = self.widget.winfo_height()
            px = int(layer.x * cw)
            py = int(layer.y * ch)
            pw = int(layer.w * cw)
            ph = int(layer.h * ch)

            corners = [
                ('nw', px - handle_size, py - handle_size, px + handle_size, py + handle_size),
                ('ne', px + pw - handle_size, py - handle_size, px + pw + handle_size, py + handle_size),
                ('sw', px - handle_size, py + ph - handle_size, px + handle_size, py + ph + handle_size),
                ('se', px + pw - handle_size, py + ph - handle_size, px + pw + handle_size, py + ph + handle_size),
            ]
            for corner, x1, y1, x2, y2 in corners:
                if x1 <= x <= x2 and y1 <= y <= y2:
                    return layer, corner
        return None, None

    def _find_element_at_point(self, x, y):
        for layer in reversed(self.layers):
            if not layer.visible:
                continue
            cw = self.widget.winfo_width()
            ch = self.widget.winfo_height()
            px = int(layer.x * cw)
            py = int(layer.y * ch)
            pw = int(layer.w * cw)
            ph = int(layer.h * ch)
            if not (px <= x <= px + pw and py <= y <= py + ph):
                continue

            for element_type in ['title', 'xlabel', 'ylabel']:
                tags = self.widget.find_overlapping(x - 5, y - 5, x + 5, y + 5)
                element_tag = f'{layer.tag}_{element_type}'
                for tag in tags:
                    item_tags = self.widget.gettags(tag)
                    if element_tag in item_tags:
                        return layer, element_type
        return None, None

    def _on_press(self, event):
        x, y = event.x, event.y
        layer, corner = self._find_resize_corner(x, y)
        if layer and corner:
            self._resize_active = True
            self._drag_layer = layer
            self._resize_corner = corner
            self._drag_start_x = x
            self._drag_start_y = y
            self._resize_start_w = layer.w
            self._resize_start_h = layer.h
            self._drag_start_layer_x = layer.x
            self._drag_start_layer_y = layer.y
            self.widget.config(cursor='sizing')
            return

        layer, element_type = self._find_element_at_point(x, y)
        if layer and element_type:
            self._drag_active = True
            self._drag_layer = layer
            self._drag_element = element_type
            self._drag_start_x = x
            self._drag_start_y = y
            self.widget.config(cursor='hand2')
            self._bring_to_front(layer)
            return

        layer = self._find_layer_at_point(x, y)
        if layer:
            self._drag_active = True
            self._drag_layer = layer
            self._drag_start_x = x
            self._drag_start_y = y
            self._drag_start_layer_x = layer.x
            self._drag_start_layer_y = layer.y
            self.widget.config(cursor='fleur')
            self._bring_to_front(layer)

    def _on_drag(self, event):
        if self._resize_active and self._drag_layer:
            cw = self.widget.winfo_width()
            ch = self.widget.winfo_height()
            if cw == 0 or ch == 0:
                return

            dx = (event.x - self._drag_start_x) / cw
            dy = (event.y - self._drag_start_y) / ch

            min_size = 0.05

            corner = self._resize_corner
            layer = self._drag_layer

            if corner in ('sw', 'se'):
                new_h = max(min_size, self._resize_start_h + dy)
                layer.h = new_h
                if corner == 'sw':
                    layer.x = self._drag_start_layer_x
                    layer.y = self._drag_start_layer_y
                else:
                    layer.x = self._drag_start_layer_x
                    layer.y = self._drag_start_layer_y
            elif corner in ('nw', 'ne'):
                new_h = max(min_size, self._resize_start_h - dy)
                layer.h = new_h
                layer.y = self._drag_start_layer_y + (self._resize_start_h - new_h)

            if corner in ('nw', 'sw'):
                new_w = max(min_size, self._resize_start_w - dx)
                layer.w = new_w
                layer.x = self._drag_start_layer_x + (self._resize_start_w - new_w)
            elif corner in ('ne', 'se'):
                new_w = max(min_size, self._resize_start_w + dx)
                layer.w = new_w
                layer.x = self._drag_start_layer_x

            layer.x = max(0, min(1 - layer.w, layer.x))
            layer.y = max(0, min(1 - layer.h, layer.y))

            self.widget.delete(layer.tag)
            self._hide_ghost()
            self._show_ghost(layer)
            self._update_border_handles(layer)

        elif self._drag_active and self._drag_layer and hasattr(self, '_drag_element') and self._drag_element:
            cw = self.widget.winfo_width()
            ch = self.widget.winfo_height()
            if cw == 0 or ch == 0:
                return

            dx = (event.x - self._drag_start_x) / cw
            dy = (event.y - self._drag_start_y) / ch

            layer = self._drag_layer
            element_type = self._drag_element

            current_dx, current_dy = layer.get_element_offset(element_type)
            layer.set_element_offset(element_type, current_dx + dx, current_dy + dy)

            self._hide_ghost()
            self.widget.delete(layer.tag)
            if layer.visible:
                cw2 = self.widget.winfo_width()
                ch2 = self.widget.winfo_height()
                layer.draw(self.widget, cw2, ch2, simplified=True)
            self._fix_z_order()
            self._update_border_handles(layer)

            self._drag_start_x = event.x
            self._drag_start_y = event.y

        elif self._drag_active and self._drag_layer:
            cw = self.widget.winfo_width()
            ch = self.widget.winfo_height()
            if cw == 0 or ch == 0:
                return

            dx = (event.x - self._drag_start_x) / cw
            dy = (event.y - self._drag_start_y) / ch

            new_x = self._drag_start_layer_x + dx
            new_y = self._drag_start_layer_y + dy

            new_x = max(0, min(1 - self._drag_layer.w, new_x))
            new_y = max(0, min(1 - self._drag_layer.h, new_y))

            self._drag_layer.x = new_x
            self._drag_layer.y = new_y

            self.widget.delete(self._drag_layer.tag)
            self._hide_ghost()
            self._show_ghost(self._drag_layer)
            self._update_border_handles(self._drag_layer)

            self._drag_start_layer_x = new_x
            self._drag_start_layer_y = new_y
            self._drag_start_x = event.x
            self._drag_start_y = event.y

    def _show_ghost(self, layer):
        cw = self.widget.winfo_width()
        ch = self.widget.winfo_height()
        px = int(layer.x * cw)
        py = int(layer.y * ch)
        pw = int(layer.w * cw)
        ph = int(layer.h * ch)
        self.widget.create_rectangle(px, py, px + pw, py + ph,
                                     outline='#3366CC', dash=(6, 3), width=2,
                                     tags=self.GHOST_TAG)

    def _hide_ghost(self):
        self.widget.delete(self.GHOST_TAG)

    def _on_release(self, event):
        if self._drag_active or self._resize_active:
            if self._drag_layer:
                self._hide_ghost()
                self.redraw_one(self._drag_layer)
                self.show_all_borders()

        self._drag_active = False
        self._resize_active = False
        self._drag_layer = None
        self._resize_corner = None
        self._drag_element = None
        self.widget.config(cursor='arrow')

    def _update_border_handles(self, layer):
        self.widget.delete(f'{layer.tag}_border')
        self.widget.delete(f'{layer.tag}_nw_handle')
        self.widget.delete(f'{layer.tag}_ne_handle')
        self.widget.delete(f'{layer.tag}_sw_handle')
        self.widget.delete(f'{layer.tag}_se_handle')

        cw = self.widget.winfo_width()
        ch = self.widget.winfo_height()
        px = int(layer.x * cw)
        py = int(layer.y * ch)
        pw = int(layer.w * cw)
        ph = int(layer.h * ch)

        layer._draw_border(self.widget, px, py, pw, ph, layer.tag)
        self._draw_resize_handles(layer, px, py, pw, ph)

    def _bring_to_front(self, layer):
        idx = self.layers.index(layer)
        if idx < len(self.layers) - 1:
            self.layers.pop(idx)
            self.layers.append(layer)
            self.redraw()