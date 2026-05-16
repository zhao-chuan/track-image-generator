# -*- coding: utf-8 -*-
"""
图层模块。

定义 Layer 基类及 ElevationLayer、TrackLayer、ImageLayer 子类。
各图层的 draw 方法通过 self.app 访问 App 实例上的数据和设置变量，
不直接导入 app.py 以避免循环导入。
"""

import os
import math
import tkinter as tk
import numpy as np
from PIL import Image, ImageDraw
from .config import _get_tkfont
from .utils import (
    compute_distance_elevation, mercator_projection,
    _alpha_blend_hex, _interp_grad_stops, _invert_hex, _nice_step_rounded
)

_LAYER_TAG_PREFIX = 'lyr_'
_LAYER_COUNTER = [0]


class Layer:
    def __init__(self, name, layer_type):
        _LAYER_COUNTER[0] += 1
        self.uid = _LAYER_COUNTER[0]
        self.name = name
        self.type = layer_type
        self.tag = f'{_LAYER_TAG_PREFIX}{self.uid}'
        self.visible = True
        self.alpha = 1.0
        self.x = 0.08
        self.y = 0.08
        self.w = 0.85
        self.h = 0.85
        self.overlay_mode = False
        self._element_offsets = {
            'title': (0, 0),
            'xlabel': (0, 0),
            'ylabel': (0, 0)
        }

    def draw(self, canvas, cw, ch):
        raise NotImplementedError

    def get_element_offset(self, element_name):
        return self._element_offsets.get(element_name, (0, 0))

    def set_element_offset(self, element_name, dx, dy):
        if element_name in self._element_offsets:
            self._element_offsets[element_name] = (dx, dy)


class ElevationLayer(Layer):
    def __init__(self, app):
        super().__init__("海拔剖面图", "elevation")
        self.app = app
        self._last_data = None
        self._last_config = None

    def draw(self, canvas, cw, ch, simplified=False):
        tag = self.tag
        app = self.app
        if app.points is None:
            canvas.create_text(cw / 2, ch / 2, text='请先打开轨迹文件', tags=tag, font=_get_tkfont(12))
            return

        dist_m, elev_m = compute_distance_elevation(app.points)
        x_data = dist_m * 0.001
        y_data = elev_m

        pass

        try:
            lw = float(app.line_width_var.get())
        except Exception:
            lw = 1.5
        try:
            tick_len = float(app.tick_length_var.get())
        except Exception:
            tick_len = 4
        try:
            title_size = float(app.title_size_var.get())
        except Exception:
            title_size = 14
        try:
            xlabel_size = float(app.xlabel_size_var.get())
        except Exception:
            xlabel_size = 12
        try:
            ylabel_size = float(app.ylabel_size_var.get())
        except Exception:
            ylabel_size = 12
        try:
            xtick_size = float(app.xticklabel_size_var.get())
        except Exception:
            xtick_size = 10
        try:
            ytick_size = float(app.yticklabel_size_var.get())
        except Exception:
            ytick_size = 10

        grid_mode = app.grid_mode.get()
        xrng = x_data.max() - x_data.min()
        yrng = y_data.max() - y_data.min()

        line_style_map = {'-': '', '--': (12, 6), '-.': (12, 4, 3, 4), ':': (3, 4), (0, (1, 1)): (0, (1, 1))}
        grid_ls = line_style_map.get(app.grid_style_var.get(), (3, 4))

        xmin, xmax = float(x_data.min()), float(x_data.max())
        y_offset = float(y_data.min())
        y_offset_rounded = math.floor(y_offset / 50) * 50
        y_data = y_data - y_offset
        ymin, ymax = 0.0, float(y_data.max())

        px, py, pw, ph = int(self.x * cw), int(self.y * ch), int(self.w * cw), int(self.h * ch)
        pad_left = 90
        pad_right = 90
        pad_top = 90
        pad_bottom = 70
        ax_l = px + pad_left
        ax_r = px + pw - pad_right
        ax_t = py + pad_top
        ax_b = py + ph - pad_bottom
        ax_w = ax_r - ax_l
        ax_h = ax_b - ax_t

        if grid_mode == 'auto':
            xtarget = max(4, min(10, int(ax_w / 70)))
            ytarget = max(3, min(8, int(ax_h / 55)))
            x_int = max(xrng * 0.01, _nice_step_rounded(xrng / max(xtarget, 1)))
            y_int = max(yrng * 0.01, _nice_step_rounded(yrng / max(ytarget, 1)))
        elif grid_mode == 'manual':
            try:
                x_int = max(float(app.x_interval.get()), xrng * 0.01)
            except Exception:
                x_int = max(1.0, xrng * 0.01)
            try:
                y_int = max(float(app.y_interval.get()), yrng * 0.01)
            except Exception:
                y_int = max(100.0, yrng * 0.01)
        else:
            x_int = xrng * 10
            y_int = yrng * 10

        if ax_w < 20 or ax_h < 20:
            return

        def dx(nx):
            return ax_l + (nx - xmin) / (xmax - xmin) * ax_w

        def dy(ny):
            return ax_b - (ny - ymin) / (ymax - ymin) * ax_h

        pass

        bg_color = app.bg_color if hasattr(app, 'bg_color') and app.bg_color else '#FFFFFF'
        bg_transparent = getattr(app, 'bg_transparent', tk.BooleanVar(value=False)).get()

        if self.overlay_mode or bg_transparent:
            bg_fill = ''
        else:
            bg_fill = _alpha_blend_hex(bg_color, '#FFFFFF', self.alpha)

        canvas.create_rectangle(px, py, px + pw, py + ph, fill=bg_fill, outline='', width=0, tags=tag)

        if not self.overlay_mode:
            extension = 20
            arrow_base = 6
            arrow_height = 15

            if app.show_border.get():
                spine_top_color = _alpha_blend_hex(app.spine_top_color, bg_color, (100 - float(app.spine_top_alpha.get())) / 100.0 * self.alpha)
                spine_bottom_color = _alpha_blend_hex(app.spine_bottom_color, bg_color, (100 - float(app.spine_bottom_alpha.get())) / 100.0 * self.alpha)
                spine_left_color = _alpha_blend_hex(app.spine_left_color, bg_color, (100 - float(app.spine_left_alpha.get())) / 100.0 * self.alpha)
                spine_right_color = _alpha_blend_hex(app.spine_right_color, bg_color, (100 - float(app.spine_right_alpha.get())) / 100.0 * self.alpha)

                canvas.create_line(ax_l, ax_t, ax_r, ax_t, fill=spine_top_color, width=1, tags=tag)
                canvas.create_line(ax_l, ax_b, ax_r, ax_b, fill=spine_bottom_color, width=1, tags=tag)
                canvas.create_line(ax_l, ax_t, ax_l, ax_b, fill=spine_left_color, width=1, tags=tag)
                canvas.create_line(ax_r, ax_t, ax_r, ax_b, fill=spine_right_color, width=1, tags=tag)

            if app.show_axis.get():
                axis_x_color = _alpha_blend_hex(app.axis_x_color, bg_color, (100 - float(app.axis_x_alpha.get())) / 100.0 * self.alpha)
                axis_y_color = _alpha_blend_hex(app.axis_y_color, bg_color, (100 - float(app.axis_y_alpha.get())) / 100.0 * self.alpha)

                canvas.create_line(ax_l, ax_b, ax_r + extension, ax_b, fill=axis_x_color, width=1, tags=tag)
                canvas.create_line(ax_l, ax_t - extension, ax_l, ax_b, fill=axis_y_color, width=1, tags=tag)
                if app.show_axis_arrows.get():
                    canvas.create_polygon(ax_r + extension - arrow_height, ax_b - arrow_base / 2, ax_r + extension, ax_b, ax_r + extension - arrow_height, ax_b + arrow_base / 2,
                                          fill=axis_x_color, outline=axis_x_color, tags=tag)
                    canvas.create_polygon(ax_l - arrow_base / 2, ax_t - extension + arrow_height, ax_l, ax_t - extension, ax_l + arrow_base / 2, ax_t - extension + arrow_height,
                                          fill=axis_y_color, outline=axis_y_color, tags=tag)

            if grid_mode == 'auto':
                effective_bg = '#FFFFFF' if bg_transparent else bg_color
                base_color = _invert_hex(effective_bg)
            else:
                base_color = app.tick_color
            grid_color = _alpha_blend_hex(base_color, bg_color, (100 - float(app.tick_alpha.get())) / 100.0 * self.alpha)

            x_grid_start = math.ceil(xmin / x_int) * x_int
            x_grid_vals = []
            v = x_grid_start
            while v <= xmax + x_int * 0.001:
                if abs(v - xmin) > x_int * 0.01:
                    x_grid_vals.append(v)
                v += x_int

            for xt in x_grid_vals:
                cx = dx(xt)
                canvas.create_line(cx, ax_t, cx, ax_b, fill=grid_color, width=1, dash=grid_ls, tags=tag)

            y_grid_start = math.ceil(ymin / y_int) * y_int
            y_grid_vals = []
            v = y_grid_start
            while v <= ymax + y_int * 0.001:
                if abs(v - ymin) > y_int * 0.01:
                    y_grid_vals.append(v)
                v += y_int

            for yt in y_grid_vals:
                cy = dy(yt)
                canvas.create_line(ax_l, cy, ax_r, cy, fill=grid_color, width=1, dash=grid_ls, tags=tag)

            tick_mark_x_color = _alpha_blend_hex(app.axis_x_color, bg_color, (100 - float(app.axis_x_alpha.get())) / 100.0 * self.alpha)
            tick_mark_y_color = _alpha_blend_hex(app.axis_y_color, bg_color, (100 - float(app.axis_y_alpha.get())) / 100.0 * self.alpha)

            for xt in x_grid_vals:
                cx = dx(xt)
                if cx != ax_l:
                    canvas.create_line(cx, ax_b, cx, ax_b + tick_len, fill=tick_mark_x_color, width=1, tags=tag)
                if xt >= 0 and app.show_xtick_var.get():
                    label = f'{xt:.1f}' if xt != int(xt) else str(int(xt))
                    canvas.create_text(cx, ax_b + tick_len + 3, text=label, anchor='n',
                                       fill=_alpha_blend_hex(app.xtick_color, bg_color, (100 - float(app.xtick_alpha.get())) / 100.0 * self.alpha),
                                       font=_get_tkfont(int(xtick_size)), tags=(tag, f'{tag}_xtick'))

            for yt in y_grid_vals:
                cy = dy(yt)
                if cy != ax_b:
                    canvas.create_line(ax_l - tick_len, cy, ax_l, cy, fill=tick_mark_y_color, width=1, tags=tag)
                if app.show_ytick_var.get():
                    label = f'{yt + y_offset_rounded:.0f}'
                    canvas.create_text(ax_l - tick_len - 3, cy, text=label, anchor='e',
                                       fill=_alpha_blend_hex(app.ytick_color, bg_color, (100 - float(app.ytick_alpha.get())) / 100.0 * self.alpha),
                                       font=_get_tkfont(int(ytick_size)), tags=(tag, f'{tag}_ytick'))

        line_color = app.line_color
        line_alpha = (100 - float(app.line_alpha.get())) / 100.0 * self.alpha
        fill_enabled = app.fill_enabled.get()

        # 计算曲线点和填充多边形点
        curve_points = []
        poly_points = []
        for i in range(len(x_data)):
            cx = dx(x_data[i])
            cy = dy(y_data[i])
            curve_points.extend([cx, cy])
            poly_points.extend([cx, cy])
        
        # 拼接填充多边形底部基线
        base_px = dy(ymin)
        if len(poly_points) >= 2:
            poly_points.extend([dx(xmax), base_px])
            poly_points.extend([dx(xmin), base_px])

        # 尝试使用PIL离屏渲染
        try:
            from PIL import Image, ImageDraw, ImageTk
            import io

            # 1. 准备离屏画布 - scale=2，添加padding避免边缘裁剪
            scale = 2
            padding = lw + 8
            render_w = int((ax_r - ax_l + padding * 2) * scale)
            render_h = int((ax_b - ax_t + padding * 2) * scale)
            
            # 创建透明RGBA画布
            render_img = Image.new('RGBA', (render_w, render_h), (0, 0, 0, 0))
            draw = ImageDraw.Draw(render_img)

            # 坐标转换函数：原图坐标 -> 离屏画布坐标
            def to_render_x(x):
                return int((x - ax_l + padding) * scale)

            def to_render_y(y):
                return int((y - ax_t + padding) * scale)

            # 预先生成颜色查找表（用于渐变填充和柱状图）
            color_lut = None
            n_bands = 1
            fill_type_val = getattr(app, 'fill_type', tk.StringVar(value='solid')).get()
            
            if fill_type_val == 'gradient':
                raw_stops = getattr(app, 'fill_grad_stops', [
                    {'color': '#3366FF', 'position': 0},
                    {'color': '#FF6666', 'position': 100}
                ])
                stops = sorted(raw_stops, key=lambda s: s['position'])
                try:
                    smoothness = int(getattr(app, 'fill_grad_smoothness', tk.StringVar(value='5')).get())
                except Exception:
                    smoothness = 5
                smoothness = max(0, min(10, smoothness))
                n_stops = len(stops)
                n_bands = n_stops * max(smoothness + 1, 1)

                def _interp_stops(t):
                    t = max(0, min(1, t))
                    for si in range(n_stops - 1):
                        p1 = stops[si]['position'] / 100.0
                        p2 = stops[si + 1]['position'] / 100.0
                        if p1 <= t <= p2:
                            r1 = int(stops[si]['color'][1:3], 16)
                            g1 = int(stops[si]['color'][3:5], 16)
                            b1 = int(stops[si]['color'][5:7], 16)
                            r2 = int(stops[si + 1]['color'][1:3], 16)
                            g2 = int(stops[si + 1]['color'][3:5], 16)
                            b2 = int(stops[si + 1]['color'][5:7], 16)
                            lt = (t - p1) / max(p2 - p1, 0.001)
                            r = max(0, min(255, int(r1 * (1 - lt) + r2 * lt)))
                            g = max(0, min(255, int(g1 * (1 - lt) + g2 * lt)))
                            b = max(0, min(255, int(b1 * (1 - lt) + b2 * lt)))
                            return (r, g, b)
                    rgb = stops[-1]['color']
                    return (int(rgb[1:3], 16), int(rgb[3:5], 16), int(rgb[5:7], 16))

                color_lut = []
                for b in range(n_bands):
                    t = (b + 0.5) / n_bands
                    color_lut.append(_interp_stops(t))

            # 2. 处理填充（纯色/渐变）
            if fill_enabled and len(poly_points) >= 6:
                # 转换多边形点到离屏坐标
                render_poly = []
                for i in range(0, len(poly_points), 2):
                    render_poly.append(to_render_x(poly_points[i]))
                    render_poly.append(to_render_y(poly_points[i + 1]))

                if fill_type_val == 'gradient' and color_lut and len(color_lut) > 1:
                    # 渐变填充：行渐变+裁剪方式
                    
                    # 创建渐变层
                    gradient_img = Image.new('RGBA', (render_w, render_h), (0, 0, 0, 0))
                    gradient_draw = ImageDraw.Draw(gradient_img)

                    # 逐行绘制渐变（从底部到顶部，t从0到1）
                    render_base = to_render_y(base_px)
                    render_top = to_render_y(ax_t)
                    render_range = max(render_base - render_top, 1)
                    
                    for ry in range(render_h):
                        # 计算当前行对应的海拔比例
                        if ry <= render_top:
                            t = 1.0  # 高于最高点，使用最高海拔颜色
                        elif ry >= render_base:
                            t = 0.0  # 低于最低点，使用最低海拔颜色
                        else:
                            t = 1.0 - (ry - render_top) / render_range
                        t = max(0, min(1, t))
                        bi = max(0, min(len(color_lut) - 1, int(t * len(color_lut))))
                        r, g, b = color_lut[bi]
                        gradient_draw.line([(0, ry), (render_w, ry)], fill=(r, g, b, 255))

                    # 创建多边形蒙版
                    mask_img = Image.new('L', (render_w, render_h), 0)
                    mask_draw = ImageDraw.Draw(mask_img)
                    mask_draw.polygon(render_poly, fill=255)

                    # 裁剪渐变到多边形内 - 使用PIL原生alpha合成（高性能）
                    gradient_img.putalpha(mask_img)
                    render_img.paste(gradient_img, (0, 0), gradient_img)
                else:
                    # 纯色填充（包括渐变但颜色查找表无效的情况）
                    fill_rgb = app.fill_color
                    r = int(fill_rgb[1:3], 16)
                    g = int(fill_rgb[3:5], 16)
                    b = int(fill_rgb[5:7], 16)
                    draw.polygon(render_poly, fill=(r, g, b, 255))

            # 3. 绘制海拔曲线
            if app.line_show_var.get() and line_alpha > 0 and len(curve_points) >= 4:
                # 转换曲线点到离屏坐标
                render_curve = []
                for i in range(0, len(curve_points), 2):
                    render_curve.append(to_render_x(curve_points[i]))
                    render_curve.append(to_render_y(curve_points[i + 1]))

                # 解析线颜色
                lr = int(line_color[1:3], 16)
                lg = int(line_color[3:5], 16)
                lb = int(line_color[5:7], 16)
                la = int(line_alpha * 255)

                # 使用PIL原生抗锯齿绘制曲线
                # 兼容不同版本的Pillow
                try:
                    draw.line(render_curve, fill=(lr, lg, lb, la), 
                              width=int(lw * scale), capstyle='round', jointstyle='curve')
                except TypeError:
                    # 旧版本Pillow不支持capstyle/jointstyle参数
                    draw.line(render_curve, fill=(lr, lg, lb, la), 
                              width=int(lw * scale))

            # 4. 绘制柱状图（如果启用）
            if getattr(app, 'bar_mode', False) and app.bar_mode.get() and len(curve_points) >= 4:
                try:
                    bar_density = int(app.bar_density.get())
                except Exception:
                    bar_density = 5
                bar_density = max(1, min(10, bar_density))
                
                # 计算柱状图参数
                num_bars = int(len(x_data) / bar_density)
                if num_bars < 1:
                    num_bars = 1
                
                bar_width = (ax_r - ax_l) / num_bars
                
                # 获取间距设置
                if getattr(app, 'bar_gap_auto', False) and app.bar_gap_auto.get():
                    gap_px = max(1, int(bar_width * 0.15))
                else:
                    try:
                        gap_px = int(app.bar_gap_px.get())
                    except Exception:
                        gap_px = 3
                
                effective_bar_width = max(1, int((bar_width - gap_px) * scale))
                
                # 获取填充模式
                bar_fill_mode = getattr(app, 'bar_fill_mode', tk.StringVar(value='gradient')).get()
                
                # 如果没有颜色查找表，创建一个简单的
                if color_lut is None:
                    # 使用填充颜色作为默认
                    fill_rgb = app.fill_color
                    r = int(fill_rgb[1:3], 16)
                    g = int(fill_rgb[3:5], 16)
                    b = int(fill_rgb[5:7], 16)
                    color_lut = [(r, g, b)]
                    n_bands = 1
                
                for bar_idx in range(num_bars):
                    # 计算柱的X范围
                    start_idx = bar_idx * bar_density
                    end_idx = min((bar_idx + 1) * bar_density, len(x_data))
                    
                    # 找到这个范围内的最大和最小海拔
                    max_elev = max(y_data[start_idx:end_idx])
                    min_elev = min(y_data[start_idx:end_idx])
                    avg_elev = (max_elev + min_elev) / 2
                    
                    # 计算柱的位置
                    bar_center_x = ax_l + bar_idx * bar_width + bar_width / 2
                    bar_left = to_render_x(bar_center_x - bar_width / 2 + gap_px / 2)
                    bar_right = bar_left + effective_bar_width
                    
                    # 计算柱的高度
                    bar_top = to_render_y(max_elev)
                    bar_bottom = to_render_y(ymin)
                    
                    if bar_top >= bar_bottom:
                        continue
                    
                    # 根据填充模式绘制柱
                    if bar_fill_mode == 'gradient':
                        # 单柱渐变：从最低到最高
                        bar_height = bar_bottom - bar_top
                        for by in range(bar_bottom - bar_top):
                            t = by / max(bar_height, 1)
                            bi = max(0, min(len(color_lut) - 1, int(t * len(color_lut))))
                            r, g, b = color_lut[bi]
                            draw.line([(bar_left, bar_top + by), (bar_right, bar_top + by)], 
                                      fill=(r, g, b, 255))
                    else:
                        # 单柱单色：使用平均海拔对应的颜色
                        t = avg_elev / max(ymax, 1)
                        bi = max(0, min(len(color_lut) - 1, int(t * len(color_lut))))
                        r, g, b = color_lut[bi]
                        draw.rectangle([bar_left, bar_top, bar_right, bar_bottom], 
                                       fill=(r, g, b, 255))

            # 5. 缩放到原尺寸并贴回Tkinter Canvas
            final_w = int(ax_r - ax_l + padding * 2)
            final_h = int(ax_b - ax_t + padding * 2)
            final_img = render_img.resize((final_w, final_h), Image.LANCZOS)
            
            # 转换为Tkinter PhotoImage
            self._curve_photo = ImageTk.PhotoImage(final_img)
            
            # 贴回原位置（考虑padding偏移）
            canvas.create_image(ax_l - padding, ax_t - padding, 
                               anchor='nw', image=self._curve_photo, tags=tag)

        except ImportError:
            # 降级方案：使用原生Tkinter绘制
            if app.line_show_var.get() and line_alpha > 0:
                if line_alpha >= 1.0:
                    canvas.create_line(curve_points, fill=line_color, width=lw,
                                       capstyle='round', joinstyle='round', tags=tag)
                else:
                    line_color_with_alpha = _alpha_blend_hex(line_color, bg_color, line_alpha)
                    canvas.create_line(curve_points, fill=line_color_with_alpha, width=lw,
                                       capstyle='round', joinstyle='round', tags=tag)

            if fill_enabled and len(poly_points) >= 6:
                if app.fill_type.get() == 'gradient':
                    stops = app.fill_grad_stops
                    try:
                        smoothness = int(app.fill_grad_smoothness.get())
                    except Exception:
                        smoothness = 5
                    smoothness = max(0, min(10, smoothness))
                    n_stops = len(stops)
                    n_bands = n_stops * max(smoothness + 1, 1)

                    def _interp_stops(t):
                        t = max(0, min(1, t))
                        for si in range(n_stops - 1):
                            p1 = stops[si]['position'] / 100.0
                            p2 = stops[si + 1]['position'] / 100.0
                            if p1 <= t <= p2:
                                r1 = int(stops[si]['color'][1:3], 16)
                                g1 = int(stops[si]['color'][3:5], 16)
                                b1 = int(stops[si]['color'][5:7], 16)
                                r2 = int(stops[si + 1]['color'][1:3], 16)
                                g2 = int(stops[si + 1]['color'][3:5], 16)
                                b2 = int(stops[si + 1]['color'][5:7], 16)
                                lt = (t - p1) / (p2 - p1)
                                r = max(0, min(255, int(r1 * (1 - lt) + r2 * lt)))
                                g = max(0, min(255, int(g1 * (1 - lt) + g2 * lt)))
                                b = max(0, min(255, int(b1 * (1 - lt) + b2 * lt)))
                                return f'#{r:02x}{g:02x}{b:02x}'
                        return stops[-1]['color']

                    # 按高度方向切片绘制渐变
                    n_slices = max(int((ax_b - ax_t) / 3), 1)
                    slice_h = (ax_b - ax_t) / n_slices
                    
                    for s in range(n_slices):
                        slice_top = ax_t + s * slice_h
                        slice_bot = slice_top + slice_h
                        t = (slice_bot - ax_t) / max(ax_b - ax_t, 1)
                        color = _interp_stops(t)

                        slice_poly = []
                        for i in range(0, len(poly_points), 2):
                            x = poly_points[i]
                            y = poly_points[i + 1]
                            if y < slice_top:
                                slice_poly.extend([x, slice_top])
                            elif y > slice_bot:
                                slice_poly.extend([x, slice_bot])
                            else:
                                slice_poly.extend([x, y])
                        
                        if len(slice_poly) >= 4:
                            canvas.create_polygon(slice_poly, fill=color, outline='', tags=tag)
                else:
                    canvas.create_polygon(poly_points, fill=app.fill_color, outline='', tags=tag)

        if not self.overlay_mode:
            if app.show_title_var.get():
                title = app.title_text_var.get().strip() or "海拔剖面图"
                title_color = _alpha_blend_hex(app.title_color, bg_color, (100 - float(app.title_alpha.get())) / 100.0 * self.alpha)
                title_dx, title_dy = self.get_element_offset('title')
                base_x, base_y = ax_l + ax_w / 2, py + 5
                offset_x, offset_y = title_dx * pw, title_dy * ph
                canvas.create_text(base_x + offset_x, base_y + offset_y, text=title, anchor='n',
                                   fill=title_color, font=_get_tkfont(int(title_size), bold=True), tags=(tag, f'{tag}_title'))

            if app.show_xlabel_var.get():
                xlabel = app.xlabel_text_var.get().strip() or "距离 (km)"
                label_color = _alpha_blend_hex(app.label_color, bg_color, (100 - float(app.label_alpha.get())) / 100.0 * self.alpha)
                xlabel_dx, xlabel_dy = self.get_element_offset('xlabel')
                base_x, base_y = ax_l + ax_w / 2, py + ph - 3
                offset_x, offset_y = xlabel_dx * pw, xlabel_dy * ph
                canvas.create_text(base_x + offset_x, base_y + offset_y, text=xlabel, anchor='s',
                                   fill=label_color, font=_get_tkfont(int(xlabel_size)), tags=(tag, f'{tag}_xlabel'))

            if app.show_ylabel_var.get():
                ylabel = app.ylabel_text_var.get().strip() or "海拔 (m)"
                label_color = _alpha_blend_hex(app.label_color, bg_color, (100 - float(app.label_alpha.get())) / 100.0 * self.alpha)
                ylabel_dx, ylabel_dy = self.get_element_offset('ylabel')
                base_x, base_y = px + 20, ax_t + ax_h / 2
                offset_x, offset_y = ylabel_dx * pw, ylabel_dy * ph
                canvas.create_text(base_x + offset_x, base_y + offset_y, text=ylabel, anchor='w', angle=90,
                                   fill=label_color, font=_get_tkfont(int(ylabel_size)), tags=(tag, f'{tag}_ylabel'))

        if not self.overlay_mode:
            self._draw_border(canvas, px, py, pw, ph, tag)

    def _draw_border(self, canvas, px, py, pw, ph, tag):
        canvas.create_rectangle(px, py, px + pw, py + ph, outline='#888888',
                                dash=(8, 4), width=3, tags=(tag, f'{tag}_border'))


class TrackLayer(Layer):
    def __init__(self, app):
        super().__init__("平面轨迹图", "track")
        self.app = app
        self.track_color = '#FF6633'
        self.track_width = 2.0
        self.track_bg_color = '#FFFFFF'
        self.track_bg_transparent = True
        self.track_grad_enabled = False
        self.track_grad_stops = [
            {'color': '#00CC00', 'position': 0},
            {'color': '#FFCC00', 'position': 50},
            {'color': '#FF3300', 'position': 100}
        ]
        self.track_grad_smoothness = 5

    def draw(self, canvas, cw, ch, simplified=False):
        tag = self.tag
        app = self.app
        if app.points is None:
            canvas.create_text(cw / 2, ch / 2, text='请先打开轨迹文件', tags=tag, font=_get_tkfont(12))
            return

        pts = app.points
        lons = np.array([p[2] for p in pts])
        lats = np.array([p[1] for p in pts])

        cx, cy = mercator_projection(lons, lats)

        cx -= cx.min()
        cy -= cy.min()
        x_range = cx.max() or 1
        y_range = cy.max() or 1

        px, py, pw, ph = int(self.x * cw), int(self.y * ch), int(self.w * cw), int(self.h * ch)
        inner_margin = 10
        ax_l = px + inner_margin
        ax_r = px + pw - inner_margin
        ax_t = py + inner_margin + 15
        ax_b = py + ph - inner_margin - 15
        ax_w = ax_r - ax_l
        ax_h = ax_b - ax_t
        if ax_w < 10 or ax_h < 10:
            return

        track_ratio = x_range / y_range if y_range > 0 else 1
        canvas_ratio = ax_w / ax_h if ax_h > 0 else 1

        if track_ratio > canvas_ratio:
            scale_x = ax_w / x_range if x_range > 0 else 1
            scale_y = scale_x
            offset_x = 0
            offset_y = (ax_h - y_range * scale_y) / 2
        else:
            scale_y = ax_h / y_range if y_range > 0 else 1
            scale_x = scale_y
            offset_x = (ax_w - x_range * scale_x) / 2
            offset_y = 0

        def dx(nx):
            return ax_l + offset_x + nx * scale_x

        def dy(ny):
            return ax_b - offset_y - ny * scale_y

        if self.track_bg_transparent or self.overlay_mode:
            canvas.create_rectangle(px, py, px + pw, py + ph, fill='', width=0, tags=tag)
        else:
            bg_color_with_alpha = _alpha_blend_hex(self.track_bg_color, '#FFFFFF', self.alpha)
            canvas.create_rectangle(px, py, px + pw, py + ph, fill=bg_color_with_alpha, width=0, tags=tag)

        track_color_with_alpha = _alpha_blend_hex(self.track_color, '#FFFFFF', self.alpha)

        if self.track_grad_enabled and len(pts) > 1:
            elevs = np.array([p[3] for p in pts])
            e_min, e_max = float(elevs.min()), float(elevs.max())
            e_range = e_max - e_min
            
            # 预先生成颜色查找表（性能优化）
            lut_size = 256
            color_lut = []
            for i in range(lut_size):
                t = i / (lut_size - 1)
                color_lut.append(_interp_grad_stops(t, self.track_grad_stops, self.track_grad_smoothness))
            
            if e_range > 0:
                e_norm = (elevs - e_min) / e_range
            else:
                e_norm = np.zeros_like(elevs)
            
            # 根据点数选择不同的渲染策略
            num_pts = len(pts)
            
            if num_pts <= 5000:
                # 策略1：直接逐段绘制（点少，效果最好）
                for i in range(num_pts - 1):
                    t = (e_norm[i] + e_norm[i + 1]) * 0.5
                    lut_idx = max(0, min(lut_size - 1, int(t * (lut_size - 1))))
                    seg_color = color_lut[lut_idx]
                    seg_color_with_alpha = _alpha_blend_hex(seg_color, '#FFFFFF', self.alpha)
                    canvas.create_line(dx(cx[i]), dy(cy[i]), dx(cx[i + 1]), dy(cy[i + 1]),
                                       fill=seg_color_with_alpha, width=self.track_width,
                                       capstyle='round', joinstyle='round', tags=tag)
            elif num_pts <= 15000:
                # 策略2：合并相同颜色的连续线段（中等数据量）
                current_color = None
                segment_points = []
                for i in range(num_pts):
                    t = e_norm[i]
                    lut_idx = max(0, min(lut_size - 1, int(t * (lut_size - 1))))
                    pt_color = color_lut[lut_idx]
                    
                    if pt_color != current_color:
                        if len(segment_points) >= 2:
                            seg_color_with_alpha = _alpha_blend_hex(current_color, '#FFFFFF', self.alpha)
                            canvas.create_line(segment_points, fill=seg_color_with_alpha, 
                                               width=self.track_width, capstyle='round', 
                                               joinstyle='round', tags=tag)
                        current_color = pt_color
                        segment_points = [dx(cx[i]), dy(cy[i])]
                    else:
                        segment_points.extend([dx(cx[i]), dy(cy[i])])
                
                if len(segment_points) >= 2:
                    seg_color_with_alpha = _alpha_blend_hex(current_color, '#FFFFFF', self.alpha)
                    canvas.create_line(segment_points, fill=seg_color_with_alpha, 
                                       width=self.track_width, capstyle='round', 
                                       joinstyle='round', tags=tag)
            else:
                # 策略3：使用PIL离屏渲染（大数据量，最快）
                render_img = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
                draw = ImageDraw.Draw(render_img)
                
                # 先绘制所有线段
                for i in range(num_pts - 1):
                    t = (e_norm[i] + e_norm[i + 1]) * 0.5
                    lut_idx = max(0, min(lut_size - 1, int(t * (lut_size - 1))))
                    r, g, b = int(color_lut[lut_idx][1:3], 16), int(color_lut[lut_idx][3:5], 16), int(color_lut[lut_idx][5:7], 16)
                    x1, y1 = int(dx(cx[i]) - px), int(dy(cy[i]) - py)
                    x2, y2 = int(dx(cx[i + 1]) - px), int(dy(cy[i + 1]) - py)
                    draw.line([(x1, y1), (x2, y2)], fill=(r, g, b, int(self.alpha * 255)), width=int(self.track_width))
                
                # 转换为Tkinter PhotoImage
                import io
                buf = io.BytesIO()
                render_img.save(buf, format='PNG')
                buf.seek(0)
                photo = tk.PhotoImage(data=buf.read())
                
                # 在canvas上显示
                canvas.create_image(px, py, anchor='nw', image=photo, tags=tag)
                # 保持引用防止被GC回收
                self._track_photo = photo
        else:
            # 无渐变模式：直接绘制
            num_pts = len(pts)
            
            if num_pts <= 10000:
                # 直接绘制
                flat = []
                for i in range(num_pts):
                    flat.extend([dx(cx[i]), dy(cy[i])])
                canvas.create_line(flat, fill=track_color_with_alpha, width=self.track_width,
                                   capstyle='round', joinstyle='round', tags=tag)
            else:
                # 大数据量使用PIL渲染
                render_img = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
                draw = ImageDraw.Draw(render_img)
                
                r, g, b = int(track_color_with_alpha[1:3], 16), int(track_color_with_alpha[3:5], 16), int(track_color_with_alpha[5:7], 16)
                pts_flat = []
                for i in range(num_pts):
                    pts_flat.extend([int(dx(cx[i]) - px), int(dy(cy[i]) - py)])
                draw.line(pts_flat, fill=(r, g, b, int(self.alpha * 255)), width=int(self.track_width))
                
                import io
                buf = io.BytesIO()
                render_img.save(buf, format='PNG')
                buf.seek(0)
                photo = tk.PhotoImage(data=buf.read())
                
                canvas.create_image(px, py, anchor='nw', image=photo, tags=tag)
                self._track_photo = photo

        if not self.overlay_mode:
            title_color = _alpha_blend_hex('#333333', '#FFFFFF', self.alpha)
            canvas.create_text(ax_l + ax_w / 2, py + 3, text="平面轨迹图", anchor='n',
                               fill=title_color, font=_get_tkfont(11, bold=True), tags=tag)
            self._draw_border(canvas, px, py, pw, ph, tag)

    def _draw_border(self, canvas, px, py, pw, ph, tag):
        canvas.create_rectangle(px, py, px + pw, py + ph, outline='#888888',
                                dash=(6, 3), width=1.5, tags=(tag, f'{tag}_border'))


class ImageLayer(Layer):
    def __init__(self, image_path):
        super().__init__(os.path.basename(image_path), "image")
        self.image_path = image_path
        self._photo = None

    def draw(self, canvas, cw, ch, simplified=False):
        tag = self.tag
        px, py, pw, ph = int(self.x * cw), int(self.y * ch), int(self.w * cw), int(self.h * ch)
        if pw < 10 or ph < 10:
            return

        if not self.overlay_mode:
            bg_color_with_alpha = _alpha_blend_hex('#EEEEEE', '#FFFFFF', self.alpha)
            canvas.create_rectangle(px, py, px + pw, py + ph, fill=bg_color_with_alpha, width=0, tags=tag)

        try:
            from PIL import Image as PILImage
            import io

            pil_img = PILImage.open(self.image_path)
            img_w, img_h = pil_img.size

            scale = min(pw / img_w, ph / img_h)
            disp_w = int(img_w * scale)
            disp_h = int(img_h * scale)

            pil_img = pil_img.resize((disp_w, disp_h), PILImage.LANCZOS)

            if self.alpha < 1.0:
                if pil_img.mode != 'RGBA':
                    pil_img = pil_img.convert('RGBA')
                alpha = int(self.alpha * 255)
                pil_img.putalpha(alpha)

            buf = io.BytesIO()
            pil_img.save(buf, format='PNG')
            buf.seek(0)
            self._photo = tk.PhotoImage(data=buf.read())

            img_x = px + (pw - disp_w) // 2
            img_y = py + (ph - disp_h) // 2
            canvas.create_image(img_x, img_y, anchor='nw', image=self._photo, tags=tag)

        except Exception as e:
            error_text = f"加载失败: {os.path.basename(self.image_path)}"
            text_color = _alpha_blend_hex('#FF0000', '#FFFFFF', self.alpha)
            canvas.create_text(px + pw / 2, py + ph / 2, text=error_text,
                               font=_get_tkfont(10), fill=text_color, tags=tag)

        if not self.overlay_mode:
            self._draw_border(canvas, px, py, pw, ph, tag)

    def _draw_border(self, canvas, px, py, pw, ph, tag):
        canvas.create_rectangle(px, py, px + pw, py + ph, outline='#888888',
                                dash=(6, 3), width=1.5, tags=(tag, f'{tag}_border'))