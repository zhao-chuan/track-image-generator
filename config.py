# -*- coding: utf-8 -*-
"""
全局常量和中文字体设置模块。

提供中文字体初始化、tkinter 字体获取以及线条样式映射等全局配置。
"""

import os
import tkinter.font as tkfont
import matplotlib.font_manager as fm

_CHINESE_FONT_FAMILY = 'TkDefaultFont'

LINE_STYLE_MAP = {
    '实线': '-',
    '虚线': '--',
    '点划线': '-.',
    '点线': ':',
    '密集点': (0, (1, 1))
}

ENABLE_SUPERSAMPLING = False


def setup_chinese_font():
    global _CHINESE_FONT_FAMILY
    try:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        local_font = os.path.join(base, 'fonts', 'msyh.ttc')
        if os.path.exists(local_font):
            fm.fontManager.addfont(local_font)
            prop = fm.FontProperties(fname=local_font)
            name = prop.get_name()
            import matplotlib
            matplotlib.rcParams['font.family'] = name
            _CHINESE_FONT_FAMILY = name
            return name
    except Exception:
        pass
    for fname in ['Microsoft YaHei', 'SimHei', 'SimSun', 'KaiTi', 'Noto Sans CJK SC']:
        if fname in [f.name for f in fm.fontManager.ttflist]:
            import matplotlib
            matplotlib.rcParams['font.family'] = fname
            _CHINESE_FONT_FAMILY = fname
            return fname
    try:
        sys_font = os.path.join(os.environ['WINDIR'], 'Fonts', 'msyh.ttc')
        if os.path.exists(sys_font):
            fm.fontManager.addfont(sys_font)
            prop = fm.FontProperties(fname=sys_font)
            name = prop.get_name()
            import matplotlib
            matplotlib.rcParams['font.family'] = name
            _CHINESE_FONT_FAMILY = name
            return name
    except Exception:
        pass
    return None


def _get_tkfont(size=10, bold=False):
    return tkfont.Font(family=_CHINESE_FONT_FAMILY, size=size, weight='bold' if bold else 'normal')