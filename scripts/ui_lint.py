#!/usr/bin/env python3
"""EDL 静态源码检查（U01-U17）。只用标准库。

用法: ui_lint.py [--json] [--selftest] <文件或目录>...
输出: 每条一行 `<E|W> <规则号> <文件:行>  <问题>。<改法>`，末行汇总。
退出码: 有 E 为 1；只有 W 为 0；无法检查为 2。
豁免: 同一行或上一行注释 `ui-lint: allow <规则号> <理由>`，理由为空仍然报。
"""
import bisect
import json
import os
import re
import sys
import tempfile

EXTS = {'.css', '.scss', '.html', '.htm', '.jsx', '.tsx', '.vue', '.svelte', '.astro'}
CSS_EXTS = {'.css', '.scss'}
SKIP_DIRS = {'node_modules', 'dist', 'build', '.next', '.git'}
JS_LIKE = {'.scss', '.jsx', '.tsx', '.vue', '.svelte', '.astro'}


class Finding(dict):
    pass


def blank(s):
    return re.sub(r'[^\n]', ' ', s)


def clean_text(text, ext):
    """把注释替换为空白，保持偏移和行号不变。"""
    text = re.sub(r'/\*.*?\*/', lambda m: blank(m.group()), text, flags=re.S)
    if ext not in CSS_EXTS:
        text = re.sub(r'<!--.*?-->', lambda m: blank(m.group()), text, flags=re.S)
    if ext in JS_LIKE:
        text = re.sub(r'(?m)(?<![:"\'`\\\w])//.*$', lambda m: blank(m.group()), text)
    return text


class Block:
    def __init__(self, prelude, anc, pos):
        self.prelude = prelude.strip()
        self.anc = anc
        self.pos = pos
        self.own = []
        self.decls = []  # (prop, value, pos)

    def ctx(self):
        return ' '.join(self.anc + [self.prelude])

    def in_keyframes(self):
        return any(a.lower().startswith(('@keyframes', '@-webkit-keyframes')) for a in self.anc)

    def get(self, prop):
        return [v for p, v, _ in self.decls if p == prop]


def split_top(s, sep):
    out, depth, cur = [], 0, []
    for ch in s:
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth = max(0, depth - 1)
        if ch == sep and depth == 0:
            out.append(''.join(cur))
            cur = []
        else:
            cur.append(ch)
    out.append(''.join(cur))
    return out


def parse_css(t):
    root = Block('', [], 0)
    stack = [root]
    blocks = []
    cur_start = 0
    pending = 0
    depth = 0
    i, n = 0, len(t)
    while i < n:
        ch = t[i]
        if ch in '"\'':
            j = i + 1
            while j < n and t[j] != ch and t[j] != '\n':
                if t[j] == '\\':
                    j += 1
                j += 1
            i = j + 1
            continue
        if ch == '#' and i + 1 < n and t[i + 1] == '{':
            d, j = 0, i + 1
            while j < n:
                if t[j] == '{':
                    d += 1
                elif t[j] == '}':
                    d -= 1
                    if d == 0:
                        break
                j += 1
            i = j + 1
            continue
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth = max(0, depth - 1)
        elif depth == 0:
            if ch == '{':
                top = stack[-1]
                top.own.append((cur_start, pending))
                b = Block(t[pending:i], [x.prelude for x in stack[1:]], pending + (len(t[pending:i]) - len(t[pending:i].lstrip())))
                blocks.append(b)
                stack.append(b)
                cur_start = pending = i + 1
            elif ch == '}':
                top = stack[-1]
                top.own.append((cur_start, i))
                if len(stack) > 1:
                    stack.pop()
                cur_start = pending = i + 1
            elif ch == ';':
                pending = i + 1
        i += 1
    stack[-1].own.append((cur_start, n))
    for b in blocks + [root]:
        for s, e in b.own:
            seg = t[s:e]
            off = s
            for part in split_top(seg, ';'):
                m = re.match(r'\s*([-\w]+)\s*:\s*(.*)$', part, re.S)
                if m:
                    prop = m.group(1)
                    if not prop.startswith('--'):
                        prop = prop.lower()
                    b.decls.append((prop, m.group(2).strip(), off + m.start(1)))
                off += len(part) + 1
    return [b for b in blocks if b.prelude is not None]


class Source:
    def __init__(self, path):
        self.path = path
        self.ext = os.path.splitext(path)[1].lower()
        with open(path, encoding='utf-8', errors='replace') as f:
            self.orig = f.read()
        self.lines = self.orig.split('\n')
        self.clean = clean_text(self.orig, self.ext)
        self.css_ranges = []
        self.starts = [0]
        for m in re.finditer('\n', self.orig):
            self.starts.append(m.end())
        if self.ext in CSS_EXTS:
            self.css_view = self.clean
            self.markup_view = blank(self.clean)
        else:
            css = list(blank(self.clean))
            mk = list(self.clean)
            self.css_ranges = []
            for m in re.finditer(r'(<style\b[^>]*>)(.*?)(</style>)', self.clean, re.S | re.I):
                s, e = m.start(2), m.end(2)
                self.css_ranges.append((s, e))
                for k in range(s, e):
                    css[k] = self.clean[k]
                    if self.clean[k] != '\n':
                        mk[k] = ' '
            self.css_view = ''.join(css)
            self.markup_view = ''.join(mk)
        self.blocks = parse_css(self.css_view) if self.css_view.strip() else []

    def line(self, pos):
        return bisect.bisect_right(self.starts, pos)

    def in_css(self, pos):
        if self.ext in CSS_EXTS:
            return True
        return any(s <= pos < e for s, e in self.css_ranges)


ALLOW_RE = re.compile(r'ui-lint:\s*allow\s+(U\d\d)\b(.*)', re.I)


def allowed(src, rule, line):
    for ln in (line, line - 1):
        if 1 <= ln <= len(src.lines):
            for m in ALLOW_RE.finditer(src.lines[ln - 1]):
                if m.group(1).upper() == rule:
                    reason = re.sub(r'(\*/|-->|--\}\}|\*/\}|\}\})\s*$', '', m.group(2).strip()).strip(' -:*/}')
                    if reason:
                        return True
    return False


# ---------------------------------------------------------------- 规则

def add(out, rule, sev, line, msg):
    out.append((rule, sev, line, msg))


def enclosing_string(text, pos):
    """返回 pos 所在的引号串 (start, end)；找不到则返回所在行。"""
    for q in '"\'`':
        a = text.rfind(q, max(0, pos - 600), pos)
        b = text.find(q, pos, pos + 600)
        if a != -1 and b != -1 and '\n\n' not in text[a:b]:
            return a, b
    a = text.rfind('\n', 0, pos) + 1
    b = text.find('\n', pos)
    return a, (len(text) if b == -1 else b)


VIEWPORT_META = re.compile(r'<meta\b[^>]*name\s*=\s*["\']viewport["\'][^>]*>', re.S | re.I)
VP_COVER = re.compile(r'viewport-fit\s*=\s*cover|viewportFit\s*:\s*[\'"]cover[\'"]', re.I)
VP_DECL = re.compile(r'export\s+(?:const|function|async\s+function)\s+(?:viewport|generateViewport)\b')


def scope_viewport(sources):
    declared = covered = False
    for s in sources:
        t = s.clean
        if VP_COVER.search(t):
            covered = declared = True
        if VIEWPORT_META.search(t) or VP_DECL.search(t):
            declared = True
    return declared, covered


COLORS_GRAY = {'slate', 'gray', 'zinc', 'neutral', 'stone', 'white', 'black', 'transparent', 'current', 'inherit'}
NAMED = {'red': (255, 0, 0), 'blue': (0, 0, 255), 'green': (0, 128, 0), 'purple': (128, 0, 128), 'orange': (255, 165, 0),
         'yellow': (255, 255, 0), 'pink': (255, 192, 203), 'cyan': (0, 255, 255), 'magenta': (255, 0, 255),
         'indigo': (75, 0, 130), 'violet': (238, 130, 238), 'teal': (0, 128, 128), 'lime': (0, 255, 0),
         'aqua': (0, 255, 255), 'fuchsia': (255, 0, 255), 'gold': (255, 215, 0), 'coral': (255, 127, 80),
         'crimson': (220, 20, 60), 'navy': (0, 0, 128), 'turquoise': (64, 224, 208), 'tomato': (255, 99, 71)}
GRAD_START = re.compile(r'(?:repeating-)?(?:linear|radial|conic)-gradient\(', re.I)


def parse_color(s):
    """返回 ('t',) 透明 / ('c',) 彩色 / ('g',) 灰阶 / None 未知。"""
    s = s.strip().lower()
    s = re.sub(r'\s+\d+(\.\d+)?%?$', '', s) if re.search(r'\)\s+\d', s) or re.search(r'#[0-9a-f]{3,8}\s+\d', s) else s
    if s in ('transparent',):
        return ('t',)
    if s in ('currentcolor', 'inherit') or s.startswith('var(') or s.startswith('theme('):
        return None
    m = re.match(r'#([0-9a-f]{3,8})\b', s)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = ''.join(c * 2 for c in h)
        if len(h) not in (6, 8):
            return None
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        if len(h) == 8 and int(h[6:8], 16) == 0:
            return ('t',)
        return ('c',) if max(r, g, b) - min(r, g, b) > 24 else ('g',)
    m = re.match(r'rgba?\(([^)]*)\)', s)
    if m:
        nums = re.findall(r'[\d.]+%?', m.group(1).replace('/', ' '))
        if len(nums) >= 3:
            vals = [float(x.rstrip('%')) * (2.55 if x.endswith('%') else 1) for x in nums[:3]]
            if len(nums) >= 4:
                a = float(nums[3].rstrip('%')) / (100 if nums[3].endswith('%') else 1)
                if a == 0:
                    return ('t',)
            return ('c',) if max(vals) - min(vals) > 24 else ('g',)
    m = re.match(r'hsla?\(([^)]*)\)', s)
    if m:
        nums = re.findall(r'[\d.]+', m.group(1))
        if len(nums) >= 3:
            if len(nums) >= 4 and float(nums[3]) == 0:
                return ('t',)
            return ('c',) if float(nums[1]) > 10 else ('g',)
    if s in NAMED:
        return ('c',)
    if s in ('white', 'black', 'gray', 'grey', 'silver'):
        return ('g',)
    return None


def gradient_stops(text, start):
    """从 `...gradient(` 的 `(` 之后读取括号内容，返回顶层逗号分隔项。"""
    depth, i = 1, start
    while i < len(text) and depth:
        if text[i] == '(':
            depth += 1
        elif text[i] == ')':
            depth -= 1
        i += 1
    return split_top(text[start:i - 1], ',')


def lint_source(src, flags):
    out = []
    t = src.clean
    mv = src.markup_view
    is_markup = src.ext not in CSS_EXTS
    L = src.line

    # U01
    for m in re.finditer(r'user-scalable\s*=\s*(?:no|0)\b|maximum-scale\s*=\s*1(?:\.0+)?(?![\d.])|userScalable\s*:\s*false|maximumScale\s*:\s*1(?![\d.])', t, re.I):
        add(out, 'U01', 'E', L(m.start()), '禁止用户缩放（%s）。删掉该参数；输入框字号用 16px 防止 iOS 自动放大' % m.group().strip())

    # U02
    declared, covered = flags['viewport']
    if not covered:
        for m in re.finditer(r'env\(\s*safe-area-inset', t):
            sev = 'E' if declared else 'W'
            tail = '' if declared else '（检查范围内找不到 viewport 声明）'
            add(out, 'U02', sev, L(m.start()), '用了 env(safe-area-inset-*) 但 viewport 没有 viewport-fit=cover，值恒为 0%s。viewport meta 加 viewport-fit=cover（Next 用 viewportFit: \'cover\'）' % tail)
            break

    # U03 / U04 / U05 / U09 / U12 / U15 在全文上做行内匹配
    for m in re.finditer(r'(?<![\w-])transition(?:-?property)?\s*:\s*[\'"`]?([^;}\n\'"`]*)', t, re.I):
        if re.search(r'(?<![\w-])all(?![\w-])', m.group(1)):
            add(out, 'U03', 'E', L(m.start()), 'transition 写了 all，会连带动到不该动的属性。逐项列出属性，如 transition: transform 150ms ease-out')
    for m in re.finditer(r'(?<![\w-])transition-all(?![\w-])', t):
        add(out, 'U03', 'E', L(m.start()), 'Tailwind transition-all 会连带动到不该动的属性。改成 transition-transform、transition-opacity 或 transition-[transform,opacity]')

    for m in re.finditer(r'(?<![\w-])ease-in(?![\w-])|(?<![\w-])easeIn(?![A-Za-z])', t):
        add(out, 'U04', 'W', L(m.start()), '用了 ease-in，起步慢，拖住用户盯着看的那一刻。换 ease-out，如 cubic-bezier(0.23, 1, 0.32, 1)')
    for m in re.finditer(r'(?i)ease[\w-]*(?:bounce|elastic)\w*|(?:bounce|elastic)[\w.-]*ease\w*|--[\w-]*(?:bounce|elastic)[\w-]*\s*:\s*cubic-bezier', t):
        add(out, 'U04', 'W', L(m.start()), '缓动 %s 带回弹或弹性。默认用 ease-out；有手势动量时用 bounce 0.1–0.3 的弹簧' % m.group().split(':')[0].strip())

    has_motion = re.search(r'transition|animation|animate|@keyframes|duration-|motion|framer', t, re.I)
    if has_motion:
        for m in re.finditer(r'scale3?d?\(\s*0\s*[,)]|(?<![\w-])scale-0(?![\w.-])|(?<![\w-])scale\s*:\s*0(?![\d.%a-z])', t):
            add(out, 'U05', 'W', L(m.start()), '进场或过渡从 scale(0) 开始，现实里的东西有初始形状。改从 scale(0.95) 加 opacity: 0 开始')

    for m in re.finditer(r'(?<![\w-])z-?index\s*:\s*[\'"]?-?\d{4,}|(?<![\w-])z-\[-?\d{3,}\]', t, re.I):
        add(out, 'U09', 'W', L(m.start()), 'z-index 用了随手的大数。用固定刻度，如 10 吸顶、20 浮层、30 对话框、40 提示')

    for m in re.finditer(r'(?<![\w-])disabled:opacity-', t):
        add(out, 'U12', 'W', L(m.start()), '用 disabled:opacity-* 整体变淡表示禁用，文字对比度会不足。改用独立的禁用底色和禁用文字色')
    for m in re.finditer(r'(?<![\w-])box-?shadow\s*:\s*[\'"`]?([^;}\n]*)|(?<![\w-])shadow-\[([^\]]+)\]', t, re.I):
        val = m.group(1) if m.group(1) is not None else m.group(2).replace('_', ' ')
        if hard_shadow(val):
            add(out, 'U12', 'W', L(m.start()), '硬偏移阴影（零模糊）。换成柔和的多层阴影，或去掉')

    # U17 光晕：彩色大模糊阴影、大半径模糊的色块
    for m in re.finditer(r'(?<![\w-])box-?shadow\s*:\s*[\'"`]?([^;}\n]*)|(?<![\w-])shadow-\[([^\]]+)\]', t, re.I):
        val = m.group(1) if m.group(1) is not None else m.group(2).replace('_', ' ')
        if glow_shadow(val):
            add(out, 'U17', 'W', L(m.start()), '彩色大模糊阴影是光晕，用户两次否决（11-17、11-23）。改成灰阶柔和阴影，或每站一种实线纹样')
    for m in re.finditer(r'(?<![\w-])(?:filter|backdrop-filter)\s*:\s*[^;}\n]*?blur\(\s*(\d+(?:\.\d+)?)px\s*\)|(?<![\w-])blur-\[(\d+)px\]|(?<![\w-])blur-(?:3xl|2xl)(?![\w-])', t, re.I):
        px = float(m.group(1) or m.group(2) or 40)
        if px >= 40 and 'backdrop' not in m.group().lower():
            add(out, 'U17', 'W', L(m.start()), '大半径 blur 的色块是光晕背景，用户两次否决（11-17、11-23）。删掉；背景用平色或低对比点阵纹样')

    # U16 副标题、口号类名
    if is_markup:
        for m in re.finditer(r'<([A-Za-z][\w.]*)\b[^>]*?class(?:Name)?\s*=\s*["\'{`]+([^"\'`}]*)', mv):
            hit = SUBTITLE_CLS.search(m.group(2))
            if hit and not re.fullmatch(r'h[1-6]', m.group(1), re.I):
                add(out, 'U16', 'W', L(m.start()), '类名“%s”是副标题或口号小字，用户三次否决（11-17、11-23、11-27）。删掉这段文字；内容摘要、数据说明属正文，用正文色和正文字号，并加 ui-lint: allow U16 理由' % hit.group(1))

    # U15 渐变文字、多彩渐变
    seen15 = set()
    for m in re.finditer(r'(?<![\w-])bg-clip-text(?![\w-])', t):
        a, b = enclosing_string(t, m.start())
        seg = t[a:b]
        if re.search(r'bg-gradient|bg-linear|bg-radial|bg-conic|(?<![\w-])(?:from|via|to)-|gradient\(', seg):
            add(out, 'U15', 'W', L(m.start()), '渐变文字。改成单色文字')
            seen15.add(a)
    for m in re.finditer(r'(?:-webkit-)?background-?clip\s*:\s*[\'"]?text', t, re.I):
        near = t[max(0, m.start() - 400):m.end() + 400]
        if 'gradient' in near:
            add(out, 'U15', 'W', L(m.start()), '渐变文字。改成单色文字')
    for m in GRAD_START.finditer(t):
        stops = gradient_stops(t, m.end())
        kinds = [parse_color(re.split(r'\s+(?=[-\d.]+(?:%|px|deg))', s.strip())[0]) if not re.match(r'(?:to |\d+(?:\.\d+)?deg|from |at |circle|ellipse|closest|farthest|in )', s.strip(), re.I) else None for s in stops]
        if any(k == ('t',) for k in kinds):
            continue
        if sum(1 for k in kinds if k == ('c',)) >= 2:
            add(out, 'U15', 'W', L(m.start()), '渐变里有两个以上彩色 stop。改成单色或灰阶渐变；渐隐遮罩用 transparent 收尾')
    done_str = set()
    for m in re.finditer(r'(?<![\w-])(?:from|via|to)-(?:\[([^\]]+)\]|([a-z]+)(?:-\d{2,3})?(?:/\d+)?)(?![\w-])', t):
        a, b = enclosing_string(t, m.start())
        if a in done_str:
            continue
        seg = t[a:b]
        if not re.search(r'bg-gradient|bg-linear|bg-radial|bg-conic', seg):
            continue
        done_str.add(a)
        kinds = []
        for mm in re.finditer(r'(?<![\w-])(?:from|via|to)-(?:\[([^\]]+)\]|([a-z]+)(?:-\d{2,3})?(?:/\d+)?)(?![\w-])', seg):
            if mm.group(1):
                kinds.append(parse_color(mm.group(1)))
            else:
                name = mm.group(2)
                kinds.append(('t',) if name == 'transparent' else (('g',) if name in COLORS_GRAY else ('c',)))
        if any(k == ('t',) for k in kinds):
            continue
        if sum(1 for k in kinds if k == ('c',)) >= 2:
            add(out, 'U15', 'W', L(a), '渐变里有两个以上彩色 stop。改成单色或灰阶渐变；渐隐遮罩用 transparent 收尾')

    # U06
    for m in re.finditer(r'(?<![\w.-])100vh(?![\w])|(?<![\w-])(?:min-)?h-screen(?![\w-])', t):
        pos = m.start()
        line_txt = src.lines[L(pos) - 1]
        ok = False
        if src.in_css(pos):
            for b in src.blocks:
                if any(s <= pos < e for s, e in b.own):
                    prop = next((p for p, v, ps in b.decls if ps <= pos), None)
                    props = [(p, v) for p, v, _ in b.decls]
                    if any(re.search(r'\d[ds]vh|\d lvh', v) for p, v in props if p == prop or prop is None):
                        ok = True
                    break
        else:
            ok = bool(re.search(r'[ds]vh|(?<![\w-])(?:min-)?h-[ds]vh', line_txt))
        if not ok:
            add(out, 'U06', 'W', L(pos), '%s 在手机上取地址栏收起后的高度，底部会被挡。应用外壳用 100dvh，首屏用 100svh；保留 100vh 作后备时下一行补 dvh' % m.group())

    # U07
    if not flags['tw4']:
        for b in src.blocks:
            if ':hover' in b.prelude and not b.prelude.startswith('@') and not b.in_keyframes():
                if not any(re.search(r'hover\s*:\s*hover', a) for a in b.anc):
                    add(out, 'U07', 'W', L(b.pos), ':hover 规则没有放进 @media (hover: hover)，触屏点按后会粘住。包进 @media (hover: hover) and (pointer: fine)')

    # U08
    def norm_sel(sel):
        return re.sub(r'\s+', '', re.sub(r':focus(?:-visible|-within)?', '', sel))

    def focus_replacement(b):
        """:focus 系选择器的块，自己带了可见的焦点样式。"""
        for p, v, _ in b.decls:
            if p == 'box-shadow' and not re.match(r'none\b', v, re.I):
                return True
            if p in ('border-color', 'border', 'background', 'background-color') or 'ring' in p:
                return True
            if p == 'outline' and not re.match(r'(?:none|0|0px)\b', v, re.I):
                return True
        return False

    focus_bases = set()
    for b in src.blocks:
        if ':focus' in b.prelude and not b.prelude.startswith('@') and (':focus-visible' in b.prelude or focus_replacement(b)):
            for sel in b.prelude.split(','):
                focus_bases.add(norm_sel(sel))
    for b in src.blocks:
        vals = [v for p, v, _ in b.decls if p in ('outline', 'outline-style')]
        if any(re.match(r'(?:none|0|0px)\b', re.sub(r'!important', '', v).strip(), re.I) for v in vals):
            if ':focus-visible' in b.prelude:
                continue
            if any(p == 'box-shadow' and not re.match(r'none\b', v, re.I) for p, v, _ in b.decls):
                continue
            if any('ring' in p for p, v, _ in b.decls):
                continue
            bases = {norm_sel(s) for s in b.prelude.split(',')}
            if bases & focus_bases:
                continue
            ln = next(L(ps) for p, v, ps in b.decls if p in ('outline', 'outline-style'))
            add(out, 'U08', 'E', ln, 'outline 被清掉且同一选择器组没有 :focus-visible、box-shadow 或 ring 替代，键盘用户看不到焦点。补 :focus-visible 的 outline 或 box-shadow')
    for m in re.finditer(r'(?<![\w-])outline\s*:\s*[\'"]?(?:none|0)\b[^;}\n]*', mv):
        ln = L(m.start())
        if not re.search(r'focus-visible|box-?shadow|ring', src.lines[ln - 1]):
            add(out, 'U08', 'E', ln, '内联样式清掉了 outline，没有替代焦点样式。改用 :focus-visible 的 outline 或 box-shadow')

    # U10 / U11
    def dur_check(prop, value, ctx, ln, infinite=False):
        if infinite or re.search(r'\binfinite\b', value):
            return
        times = []
        if prop in ('transition', 'animation'):
            for item in split_top(value, ','):
                if re.search(r'\binfinite\b', item):
                    continue
                mm = re.search(r'(?<![\w.-])(\d*\.?\d+)(ms|s)\b', re.sub(r'\([^)]*\)', '', item))
                if mm:
                    times.append(float(mm.group(1)) * (1 if mm.group(2) == 'ms' else 1000))
        else:
            for mm in re.finditer(r'(?<![\w.-])(\d*\.?\d+)(ms|s)\b', value):
                times.append(float(mm.group(1)) * (1 if mm.group(2) == 'ms' else 1000))
        lim = 500 if re.search(r'dialog|modal|drawer|sheet|toast', ctx, re.I) else 300
        bad = [x for x in times if x > lim]
        if bad:
            add(out, 'U10', 'W', ln, '动效时长 %dms 超过 %dms。UI 动效用 150–250ms；对话框、抽屉、底部面板、toast 上限 500ms' % (max(bad), lim))

    LAYOUT = re.compile(r'^(?:width|height|min-width|max-width|min-height|max-height|margin(?:-\w+)?|padding(?:-\w+)?|top|left|right|bottom)$')
    kf_done = set()
    for b in src.blocks:
        inf = any(re.search(r'\binfinite\b', v) for v in b.get('animation-iteration-count'))
        for p, v, ps in b.decls:
            if p == 'animation-duration' and not (b.get('animation') or b.get('animation-name')):
                continue  # 只覆盖时长的块（如 reduced-motion 里调慢），原值在别处检查
            if p in ('transition', 'animation', 'transition-duration', 'animation-duration'):
                dur_check(p, v, b.ctx(), L(ps), inf if p == 'animation-duration' else False)
            if p in ('transition', 'transition-property'):
                toks = [x.strip().lower() for item in split_top(v, ',') for x in item.split()[:1]]
                hit = [x for x in toks if LAYOUT.match(x)]
                if hit:
                    add(out, 'U11', 'W', L(ps), 'transition 动了布局属性 %s，每帧触发重排。只动 transform 和 opacity；展开收起用 grid-template-rows: 0fr → 1fr' % hit[0])
            if b.in_keyframes() and LAYOUT.match(p):
                key = [a for a in b.anc if a.lower().startswith(('@keyframes', '@-webkit-keyframes'))][-1]
                if key not in kf_done:
                    kf_done.add(key)
                    add(out, 'U11', 'W', L(ps), '%s 动了布局属性 %s，每帧触发重排。只动 transform 和 opacity' % (key, p))
        for p, v, ps in b.decls:
            if p == 'box-shadow' and hard_shadow(v) and not any(L(ps) == x[2] and x[0] == 'U12' for x in out):
                add(out, 'U12', 'W', L(ps), '硬偏移阴影（零模糊）。换成柔和的多层阴影，或去掉')
    for m in re.finditer(r'(?<![\w-])(transition|animation)(-duration)?\s*:\s*[\'"`]?([^;\'"`}\n]+)', mv, re.I):
        prop = (m.group(1) + (m.group(2) or '')).lower()
        dur_check(prop, m.group(3), src.lines[L(m.start()) - 1], L(m.start()))
        if prop in ('transition',):
            hit = [x.lower() for item in split_top(m.group(3), ',') for x in item.split()[:1] if LAYOUT.match(x.lower())]
            if hit:
                add(out, 'U11', 'W', L(m.start()), 'transition 动了布局属性 %s，每帧触发重排。只动 transform 和 opacity' % hit[0])
    for m in re.finditer(r'(?<![\w-])duration-(\d+)(?![\w-])|(?<![\w-])duration-\[(\d*\.?\d+)(ms|s)\]', t):
        if m.group(1):
            ms = float(m.group(1))
        else:
            ms = float(m.group(2)) * (1 if m.group(3) == 'ms' else 1000)
        lim = 500 if re.search(r'dialog|modal|drawer|sheet|toast', src.lines[L(m.start()) - 1], re.I) else 300
        if ms > lim:
            add(out, 'U10', 'W', L(m.start()), '动效时长 %dms 超过 %dms。UI 动效用 150–250ms；对话框、抽屉、底部面板、toast 上限 500ms' % (ms, lim))
    for m in re.finditer(r'(?<![\w-])transition-\[([^\]]+)\]', t):
        hit = [x for x in re.split(r'[,_]', m.group(1)) if LAYOUT.match(x.lower())]
        if hit:
            add(out, 'U11', 'W', L(m.start()), 'transition 动了布局属性 %s，每帧触发重排。只动 transform 和 opacity' % hit[0])

    if is_markup:
        # U13
        for m in re.finditer(r'>([^<>{}]+)<', mv):
            em = EMOJI.search(m.group(1))
            if em:
                add(out, 'U13', 'W', L(m.start(1) + em.start()), '文本里有 emoji（%s）。用图标系统或删掉' % em.group())
        for m in re.finditer(r'aria-label\s*=\s*["\']([^"\']*)["\']', mv):
            em = EMOJI.search(m.group(1))
            if em:
                add(out, 'U13', 'W', L(m.start()), 'aria-label 里有 emoji（%s）。写纯文字标签' % em.group())
        for m in re.finditer(r'<(button|a|Button|Link|NavLink)\b[^>]*>([^<]*)</\1>', mv, re.S):
            txt = m.group(2).strip()
            if re.search(r'(?:→|›|»|&rarr;|&rsaquo;|&raquo;)$', txt):
                add(out, 'U13', 'W', L(m.start(2)), '按钮或链接文字以箭头结尾（%s）。删掉箭头，动作词本身已经说清楚' % txt[-8:])
        # U14
        cands = []
        for m in re.finditer(r'>([^<>{}]+)<', mv):
            cands.append((m.start(1), m.group(1)))
        for m in re.finditer(r'"([^"\n]*)"|\'([^\'\n]*)\'|`([^`\n]*)`', mv):
            g = m.group(1) if m.group(1) is not None else (m.group(2) if m.group(2) is not None else m.group(3))
            cands.append((m.start(), g))
        seen = set()
        for pos, s in cands:
            for m in BAN_E.finditer(s):
                key = (L(pos), m.group().lower())
                if key not in seen:
                    seen.add(key)
                    add(out, 'U14', 'E', L(pos), '界面文案里有禁用词“%s”。换成具体的事实、数字或下一步操作' % m.group())
            for m in BAN_W.finditer(s):
                key = (L(pos), m.group())
                if key not in seen:
                    seen.add(key)
                    add(out, 'U14', 'W', L(pos), '界面文案里有空泛词“%s”。写具体做了什么' % m.group())
    return out


BAN_E = re.compile(r'仅供参考|以书面报价为准|暂不提供|后续接入|后端错误|幂等键|(?i:lorem ipsum)|John Doe|\bAcme\b')
BAN_W = re.compile(r'赋能|无缝|颠覆')

# Extended_Pictographic 的等价码点范围（去掉 © ® ™，它们在页脚里是正常符号）
EMOJI = re.compile('[' + ''.join([
    '‼⁉↔-↙↩↪⌚⌛⌨⎈⏏⏩-⏳⏸-⏺Ⓜ',
    '▪▫▶◀◻-◾☀-★☇-☒☔-⚅⚐-✅✈-✒',
    '✔✖✝✡✨✳✴❄❇❌❎❓-❕❗❣-❧',
    '➕-➗➡➰➿⤴⤵⬅-⬇⬛⬜⭐⭕〰〽㊗㊙',
    '\U0001f000-\U0001f0ff\U0001f10d-\U0001f10f\U0001f12f\U0001f16c-\U0001f171\U0001f17e\U0001f17f\U0001f18e',
    '\U0001f191-\U0001f19a\U0001f1ad-\U0001f1e5\U0001f201-\U0001f20f\U0001f21a\U0001f22f\U0001f232-\U0001f23a',
    '\U0001f23c-\U0001f23f\U0001f249-\U0001f3fa\U0001f400-\U0001f53d\U0001f546-\U0001f64f\U0001f680-\U0001f6ff',
    '\U0001f774-\U0001f77f\U0001f7d5-\U0001f7ff\U0001f80c-\U0001f80f\U0001f848-\U0001f84f\U0001f85a-\U0001f85f',
    '\U0001f888-\U0001f88f\U0001f8ae-\U0001f8ff\U0001f90c-\U0001f93a\U0001f93c-\U0001f945\U0001f947-\U0001faff',
    '\U0001fc00-\U0001fffd']) + ']')


SUBTITLE_CLS = re.compile(r'(?<![\w-])((?:[\w]+[-_])?(?:subtitle|sub-title|subhead(?:ing)?|tagline|slogan|hero-(?:sub|desc|lead))(?:[-_]\w+)?)(?![\w])', re.I)
CHROMA = re.compile(r'rgba?\([^)]*\)|hsla?\([^)]*\)|#[0-9a-f]{3,8}\b', re.I)


def glow_shadow(val):
    """彩色（非灰阶）且模糊半径 >= 16px 的外阴影。"""
    for item in split_top(val, ','):
        if re.search(r'\binset\b', item, re.I):
            continue
        cm = CHROMA.search(item)
        if not cm or parse_color(cm.group()) != ('c',):
            continue
        rest = item[:cm.start()] + ' ' + item[cm.end():]
        nums = [float(mm.group(1)) * (16 if mm.group(2) in ('rem', 'em') else 1)
                for mm in (re.fullmatch(r'(-?\d*\.?\d+)(px|rem|em)?', tok) for tok in rest.split()) if mm]
        spread = nums[3] if len(nums) >= 4 else 0
        if len(nums) >= 3 and nums[2] >= 16 and spread >= 0 and abs(nums[0]) <= 8 and abs(nums[1]) <= 8:
            return True  # 负扩散或大偏移是抬升阴影（catrouter 按钮 hover），不算光晕
    return False


def hard_shadow(val):
    for item in split_top(val, ','):
        if re.search(r'\binset\b', item, re.I) or 'var(' in item:
            continue
        item = re.sub(r'\([^)]*\)', 'C', item)
        nums = []
        for tok in item.split():
            mm = re.fullmatch(r'(-?\d*\.?\d+)(px|rem|em)?', tok)
            if mm:
                v = float(mm.group(1)) * (16 if mm.group(2) in ('rem', 'em') else 1)
                nums.append(v)
        if len(nums) >= 2:
            ox, oy = nums[0], nums[1]
            blur = nums[2] if len(nums) >= 3 else 0
            if blur == 0 and max(abs(ox), abs(oy)) > 1:  # 1px 以内是发丝线，放行
                return True
    return False


# ---------------------------------------------------------------- 驱动

def collect(paths):
    files = []
    for p in paths:
        if os.path.isfile(p):
            if os.path.splitext(p)[1].lower() in EXTS:
                files.append(p)
        elif os.path.isdir(p):
            for root, dirs, names in os.walk(p):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for n in sorted(names):
                    if os.path.splitext(n)[1].lower() in EXTS and '.min.' not in n:
                        files.append(os.path.join(root, n))
    return files


def run(paths):
    files = collect(paths)
    if not files:
        return None
    sources = []
    for f in files:
        try:
            sources.append(Source(f))
        except OSError:
            continue
    tw4 = any(re.search(r'@import\s+["\']tailwindcss', s.clean) for s in sources)
    flags = {'viewport': scope_viewport(sources), 'tw4': tw4}
    findings = []
    seen = set()
    for s in sources:
        for rule, sev, line, msg in lint_source(s, flags):
            if allowed(s, rule, line):
                continue
            key = (s.path, rule, line, msg)
            if key in seen:
                continue
            seen.add(key)
            problem, _, fix = msg.partition('。')
            findings.append(Finding(severity=sev, rule=rule, file=s.path, line=line, problem=problem, fix=fix))
    findings.sort(key=lambda f: (f['file'], f['line'], f['rule']))
    return findings, len(sources)


def report(findings, nfiles, as_json):
    e = sum(1 for f in findings if f['severity'] == 'E')
    w = len(findings) - e
    if as_json:
        print(json.dumps({'findings': findings, 'summary': {'E': e, 'W': w, 'files': nfiles}}, ensure_ascii=False, indent=2))
    else:
        for f in findings:
            print('%s %s %s:%d  %s。%s' % (f['severity'], f['rule'], f['file'], f['line'], f['problem'], f['fix']))
        print('汇总: E=%d W=%d 文件=%d' % (e, w, nfiles))
    return 1 if e else 0


# ---------------------------------------------------------------- 自检样例

BAD = {
    'bad.css': '''
.a { transition: all 0.2s ease-in; }
.b { transition-property: all; animation: pop 1s var(--ease-bounce); --ease-bounce: cubic-bezier(.3,1.5,.5,1); }
.c { transform: scale(0); transition: transform 600ms ease-out; }
.d { height: 100vh; }
.e:hover { color: red; }
.f { outline: none; }
.g { z-index: 9999; }
.h { transition: opacity 400ms ease-out; }
.modal { transition: opacity 700ms ease-out; }
.i { transition: height 200ms ease-out; }
@keyframes grow { from { width: 0; } to { width: 100%; } }
.j { box-shadow: 4px 4px 0 #000; }
.k { background: linear-gradient(90deg, #ff0066, #3300ff); }
.l { background: linear-gradient(90deg, #ff0066, #3300ff); -webkit-background-clip: text; color: transparent; }
.m { padding-top: env(safe-area-inset-top); }
.n { box-shadow: 0 0 40px rgba(255, 90, 0, 0.5); }
.o { filter: blur(80px); }
''',
    'bad.html': '''<!doctype html>
<meta name="viewport" content="width=device-width, user-scalable=no, maximum-scale=1">
<style>
.p { padding-bottom: env(safe-area-inset-bottom); }
</style>
<button class="transition-all ease-in scale-0 h-screen z-[100] duration-500 disabled:opacity-50 shadow-[4px_4px_0_#000] bg-gradient-to-r from-pink-500 to-purple-600">保存 → </button>
<p>这是 lorem ipsum 的文案 🚀 仅供参考，赋能你的团队</p>
<a href="/x" aria-label="打开 🔥">了解更多 »</a>
<h1 class="bg-gradient-to-r from-pink-500 to-blue-500 bg-clip-text text-transparent">标题</h1>
<p class="hero-subtitle">一句话说明这个产品</p>
''',
    'bad.tsx': '''export const X = () => (
  <div style={{ transition: 'all 0.3s' }}>
    <span>John Doe 的 Acme 公司，暂不提供，后续接入，后端错误，幂等键，以书面报价为准，颠覆，无缝</span>
  </div>
);
''',
}

GOOD = {
    'good.css': '''
.a { transition: transform 150ms cubic-bezier(0.23, 1, 0.32, 1); }
.b { transition: transform 250ms ease-in-out; }
.c { transform: scale(0.95); opacity: 0; transition: opacity 200ms ease-out; }
.d { height: 100vh; height: 100dvh; }
@media (hover: hover) and (pointer: fine) { .e:hover { color: red; } }
.f { outline: none; }
.f:focus-visible { outline: 2px solid #09f; }
.g { outline: none; box-shadow: 0 0 0 2px #09f; }
.h { z-index: 40; }
.modal { transition: transform 500ms ease-out; }
.i { animation: spin 2s linear infinite; }
.j { display: grid; grid-template-rows: 0fr; transition: grid-template-rows 200ms ease-out; }
.k { box-shadow: 0 0 0 1px rgba(0,0,0,.1), 0 4px 12px rgba(0,0,0,.08); }
.l { box-shadow: inset 2px 2px 0 #000; }
.m { background: linear-gradient(to bottom, rgba(0,0,0,.4), transparent); }
.n { background: linear-gradient(90deg, #111, #eee); }
.o { clip-path: inset(0 0 100% 0); transition: clip-path 250ms ease-in-out; }
.p { box-shadow: 0 8px 24px rgba(0,0,0,.12); filter: blur(4px); }
@keyframes fade { from { opacity: 0; } to { opacity: 1; } }
''',
    'good.html': '''<!doctype html>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<style>
.p { padding-bottom: env(safe-area-inset-bottom); }
</style>
<button class="transition-transform ease-out h-dvh min-h-dvh duration-200 bg-gradient-to-b from-black/50 to-transparent">保存</button>
<p>价格以结算页为准，请先核对订单。&copy; 2026</p>
<a href="/x" aria-label="打开设置">查看详情</a>
<div class="h-screen h-dvh"></div>
''',
    'good.tsx': '''export const X = () => (
  <div style={{ transition: 'transform 150ms ease-out' }}>
    <span>已保存 3 项修改</span>
    {/* ui-lint: allow U13 品牌吉祥物需要 emoji */}
    <em>🦀</em>
  </div>
);
''',
}


def selftest():
    expected = {'U%02d' % i for i in range(1, 18)}
    with tempfile.TemporaryDirectory() as d:
        bad_dir, good_dir = os.path.join(d, 'bad'), os.path.join(d, 'good')
        for dd, files in ((bad_dir, BAD), (good_dir, GOOD)):
            os.makedirs(dd)
            for n, c in files.items():
                with open(os.path.join(dd, n), 'w', encoding='utf-8') as f:
                    f.write(c)
        bad, _ = run([bad_dir])
        good, _ = run([good_dir])
    hit = {f['rule'] for f in bad}
    ok = True
    for r in sorted(expected):
        n = sum(1 for f in bad if f['rule'] == r)
        print('%s %s 命中 %d' % ('ok  ' if n else 'FAIL', r, n))
        ok = ok and n > 0
    for f in good:
        print('FAIL 好样例误报: %s %s:%d %s' % (f['rule'], os.path.basename(f['file']), f['line'], f['problem']))
        ok = False
    print('selftest %s: 坏样例 %d 条，规则覆盖 %d/%d，好样例 %d 条' % ('通过' if ok else '失败', len(bad), len(hit & expected), len(expected), len(good)))
    return 0 if ok else 1


def main(argv):
    as_json = '--json' in argv
    if '--selftest' in argv:
        return selftest()
    paths = [a for a in argv if not a.startswith('--')]
    if not paths:
        print('NOT AUDITABLE: 未给出文件或目录。用法: ui_lint.py [--json] [--selftest] <文件或目录>...')
        return 2
    res = run(paths)
    if res is None:
        print('NOT AUDITABLE: 在 %s 下没有找到可检查的文件（%s）' % (' '.join(paths), ' '.join(sorted(EXTS))))
        return 2
    findings, n = res
    return report(findings, n, as_json)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
