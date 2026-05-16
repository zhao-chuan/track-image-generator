# -*- coding: utf-8 -*-
"""
纯数据处理/计算工具模块。

包含坐标计算、文件解析、导出、颜色混合、刻度计算等完全不依赖 tkinter 的纯函数。
"""

import os
import math
import numpy as np
import gpxpy
import gpxpy.gpx
from fitparse import FitFile
import xml.etree.ElementTree as ET
from matplotlib import colors as mcolors, cm as mcm


def haversine(lon1, lat1, lon2, lat2):
    R = 6371000
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def parse_fit_to_points(fpath):
    points = []
    for record in FitFile(fpath, check_crc=False).get_messages('record'):
        d = {k.name: k.value for k in record}
        lat, lon, alt, ts = d.get('position_lat'), d.get('position_long'), d.get('altitude'), d.get('timestamp')
        if None not in (lat, lon, alt):
            if isinstance(lat, int):
                lat = lat * 180 / 2 ** 31
            if isinstance(lon, int):
                lon = lon * 180 / 2 ** 31
            points.append((ts, lat, lon, alt))
    return points


def parse_gpx_to_points(fpath):
    with open(fpath, encoding='utf-8') as f:
        gpx = gpxpy.parse(f)
    points = []
    for track in gpx.tracks:
        for seg in track.segments:
            for pt in seg.points:
                if pt.latitude and pt.longitude and pt.elevation is not None:
                    points.append((pt.time, pt.latitude, pt.longitude, pt.elevation))
    return points


def parse_kml_to_points(fpath):
    NS = {
        'kml': 'http://www.opengis.net/kml/2.2',
        'gx': 'http://www.google.com/kml/ext/2.2',
        'kml2': 'http://earth.google.com/kml/2.2',
        'kml1': 'http://earth.google.com/kml/2.1',
    }
    tree = ET.parse(fpath)
    root = tree.getroot()

    def extract_coords(coord_text):
        if not coord_text:
            return []
        res = []
        for line in coord_text.strip().replace('\n', ' ').split():
            parts = line.split(',')
            if len(parts) >= 2:
                try:
                    lon, lat = float(parts[0]), float(parts[1])
                    alt = float(parts[2]) if len(parts) >= 3 and parts[2].strip() else 0.0
                    res.append((None, lat, lon, alt))
                except ValueError:
                    continue
        return res

    points = []
    for uri in NS.values():
        for coord_elem in root.findall(f'.//{{{uri}}}LineString/{{{uri}}}coordinates'):
            pts = extract_coords(coord_elem.text)
            if pts:
                points.extend(pts)
        if points:
            break
    if not points:
        gx_ns = NS['gx']
        kml_ns = NS['kml']
        for track in root.findall(f'.//{{{gx_ns}}}Track'):
            for coord in track.findall(f'{{{gx_ns}}}coord'):
                text = coord.text
                if text:
                    parts = text.strip().split()
                    if len(parts) >= 2:
                        try:
                            lon, lat = float(parts[0]), float(parts[1])
                            alt = float(parts[2]) if len(parts) >= 3 else 0.0
                            points.append((None, lat, lon, alt))
                        except ValueError:
                            continue
            for coord in track.findall(f'{{{kml_ns}}}coord'):
                text = coord.text
                if text:
                    parts = text.strip().split()
                    if len(parts) >= 2:
                        try:
                            lon, lat = float(parts[0]), float(parts[1])
                            alt = float(parts[2]) if len(parts) >= 3 else 0.0
                            points.append((None, lat, lon, alt))
                        except ValueError:
                            continue
        if points:
            return points
    if not points:
        try:
            for coord_elem in root.findall('.//{*}coordinates'):
                parent = coord_elem.getparent() if hasattr(coord_elem, 'getparent') else None
                if parent is not None:
                    parent_tag = parent.tag.split('}')[-1]
                    if parent_tag in ('LineString', 'Track', 'MultiTrack', 'Point'):
                        pts = extract_coords(coord_elem.text)
                        if pts:
                            points.extend(pts)
        except Exception:
            pass
    if not points:
        raise ValueError("KML 解析失败：未找到有效坐标数据")
    return points


def load_points(fpath):
    ext = os.path.splitext(fpath)[1].lower()
    if ext == '.fit':
        return parse_fit_to_points(fpath)
    elif ext == '.gpx':
        return parse_gpx_to_points(fpath)
    elif ext == '.kml':
        return parse_kml_to_points(fpath)
    else:
        raise ValueError("不支持的文件格式")


def compute_distance_elevation(pts):
    dist, elev = [0.0], [pts[0][3]]
    for i in range(1, len(pts)):
        d = haversine(pts[i - 1][2], pts[i - 1][1], pts[i][2], pts[i][1])
        dist.append(dist[-1] + d)
        elev.append(pts[i][3])
    return np.array(dist), np.array(elev)


def export_to_gpx(pts, outpath):
    gpx = gpxpy.gpx.GPX()
    track = gpxpy.gpx.GPXTrack()
    gpx.tracks.append(track)
    seg = gpxpy.gpx.GPXTrackSegment()
    track.segments.append(seg)
    for ts, lat, lon, alt in pts:
        seg.points.append(gpxpy.gpx.GPXTrackPoint(latitude=lat, longitude=lon, elevation=alt, time=ts))
    with open(outpath, 'w', encoding='utf-8') as f:
        f.write(gpx.to_xml())


def export_to_kml(pts, outpath):
    header = '''<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
<Document><name>徒步轨迹</name><Placemark><name>路线</name>
<Style><LineStyle><color>ff0000ff</color><width>3</width></LineStyle></Style>
<LineString><coordinates>'''
    footer = '''</coordinates></LineString></Placemark></Document></kml>'''
    coords = "\n".join(f"{lon},{lat},{alt}" for ts, lat, lon, alt in pts)
    with open(outpath, 'w', encoding='utf-8') as f:
        f.write(header + coords + footer)


def mercator_projection(lons, lats):
    lons_rad = np.radians(lons)
    lats_rad = np.radians(lats)
    x = lons_rad
    y = np.log(np.tan(np.pi / 4.0 + lats_rad / 2.0))
    return x, y


pass


def get_track_speed_data(pts, dist_m):
    speeds = np.zeros(len(pts))
    for i in range(1, len(pts)):
        dt = 0
        if pts[i][0] and pts[i - 1][0]:
            dt = abs((pts[i][0] - pts[i - 1][0]).total_seconds())
        speeds[i] = dist_m[i] - dist_m[i - 1]
        if dt > 0:
            speeds[i] = speeds[i] / dt
    return speeds


def _alpha_blend_hex(fg_hex, bg_hex, alpha):
    fg = [int(fg_hex[i:i + 2], 16) for i in (1, 3, 5)]
    bg = [int(bg_hex[i:i + 2], 16) for i in (1, 3, 5)]
    a = max(0, min(1.0, alpha))
    blended = [int(f * a + b * (1 - a)) for f, b in zip(fg, bg)]
    return f'#{blended[0]:02x}{blended[1]:02x}{blended[2]:02x}'


def _interp_grad_stops(t, stops, smoothness=5):
    t = max(0, min(1, t))
    n = len(stops)
    if n == 0:
        return '#000000'
    if n == 1:
        return stops[0]['color']
    sorted_stops = sorted(stops, key=lambda s: s['position'])
    for si in range(n - 1):
        p1 = sorted_stops[si]['position'] / 100.0
        p2 = sorted_stops[si + 1]['position'] / 100.0
        if p1 <= t <= p2:
            if smoothness == 0:
                return sorted_stops[si]['color']
            r1 = int(sorted_stops[si]['color'][1:3], 16)
            g1 = int(sorted_stops[si]['color'][3:5], 16)
            b1 = int(sorted_stops[si]['color'][5:7], 16)
            r2 = int(sorted_stops[si + 1]['color'][1:3], 16)
            g2 = int(sorted_stops[si + 1]['color'][3:5], 16)
            b2 = int(sorted_stops[si + 1]['color'][5:7], 16)
            lt = (t - p1) / (p2 - p1) if p2 > p1 else 0
            r = max(0, min(255, int(r1 * (1 - lt) + r2 * lt)))
            g = max(0, min(255, int(g1 * (1 - lt) + g2 * lt)))
            b = max(0, min(255, int(b1 * (1 - lt) + b2 * lt)))
            return f'#{r:02x}{g:02x}{b:02x}'
    return sorted_stops[-1]['color']


def _invert_hex(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]
    return f'#{255 - rgb[0]:02x}{255 - rgb[1]:02x}{255 - rgb[2]:02x}'


def _colormap_color(value, vmin, vmax, cmap_name='viridis'):
    if vmax <= vmin:
        return '#440154'
    norm = mcolors.Normalize(vmin, vmax)
    try:
        cmap = mcm.colormaps[cmap_name]
    except (AttributeError, TypeError):
        cmap = mcm.get_cmap(cmap_name)
    r, g, b, _ = cmap(norm(value))
    return f'#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}'


def _nice_ticks(min_val, max_val, target=5):
    rng = max_val - min_val
    if rng <= 0:
        return [min_val]
    raw_step = rng / max(target, 1)
    magnitude = 10 ** math.floor(math.log10(raw_step))
    residual = raw_step / magnitude
    if residual < 1.5:
        step = magnitude
    elif residual < 3.5:
        step = 2 * magnitude
    elif residual < 7.5:
        step = 5 * magnitude
    else:
        step = 10 * magnitude
    start = math.ceil(min_val / step) * step
    ticks = []
    v = start
    while v <= max_val + step * 0.001:
        ticks.append(v)
        v += step
    return ticks


def _nice_step(target):
    if target <= 0:
        return 1.0
    magnitude = 10 ** math.floor(math.log10(target))
    residual = target / magnitude
    if residual < 1.5:
        return magnitude
    elif residual < 3.5:
        return 2 * magnitude
    elif residual < 7.5:
        return 5 * magnitude
    else:
        return 10 * magnitude


def _nice_step_rounded(target):
    if target <= 0:
        return 1.0
    magnitude = 10 ** math.floor(math.log10(target))
    residual = target / magnitude
    if residual < 1.5:
        return 1 * magnitude
    elif residual < 7.5:
        return 5 * magnitude
    else:
        return 10 * magnitude
