# 手机上的网页原生感

来源：`emilkowalski/skills` 的 `mobile-native`（MIT，Copyright (c) 2026 Emil Kowalski），按上游 2026-11-13 版取值。许可和对照见 [第三方来源与许可](third-party-sources.md)。本文用自己的写法重写。

适用：网页应用要在手机上用，或用户反馈“电脑上正常，手机上感觉不对”。范围是平台层：视口、触控、滚动、安全区、浏览器外框。动效本身见 [动效构建](motion.md)，React Native 见 [Expo 动效](motion-expo.md)。布局和任务层面的移动端规则在 SKILL.md 第 6 节。命中区（见 craft-checklist 第 1 节，由 ui_render_check R05 检查）和浏览器自带表面的检查项在 [工艺审计清单](craft-checklist.md) 第 1、4 节，做手机检查时一并读。

## 原则

1. 多数“手机上卡”的反馈来自点按延迟、点按灰闪、粘住的 hover，先查这三样，再查动画。
2. 每条修复只用在它的原因成立的地方。`user-select: none` 加在按钮上是对的，加在正文上是缺陷。
3. 用媒体查询问能力：`(hover: hover)`、`(pointer: fine)`、`env()`、`dvh`。设备判断交给平台，代码里不读 UA，也不按屏幕宽度猜是否触屏。
4. 触屏和鼠标会同时存在（带触控板的 iPad、触屏笔记本），两种输入都要成立。
5. 保留页面缩放。输入框聚焦放大的修法见下文“输入框”。
6. 浏览器的设备模拟复现不了本文的任何一条。交付时写明哪些是从代码确认的、哪些要在真机上确认。

## 症状对照

| 症状 | 原因 | 修法 |
|---|---|---|
| 点按后 hover 样式一直留着（hover 门控的唯一完整说明；由 ui_lint U07 检查） | 触屏用点按模拟 hover，直到点别处才取消 | hover 样式放进 `@media (hover: hover) and (pointer: fine)`；按下反馈写在 `:active` |
| 点按时闪一下灰色或蓝色 | 浏览器给可点元素画的默认高亮 | `html { -webkit-tap-highlight-color: transparent; }`，同时给每个可点元素做 `:active` 状态 |
| 高度不对，底部按钮被地址栏挡住 | `100vh` 是地址栏收起后的最大高度 | 应用外壳和抽屉用 `100dvh`；首屏大图用 `min-height: 100svh` |
| 聚焦输入框时页面被放大 | iOS Safari 对字号小于 16px 的输入框自动放大，失焦后停在放大状态 | `input, textarea, select { font-size: 16px; }` |
| 点按有延迟感 | 浏览器等待可能的第二次点击；反馈写在松开时 | `touch-action: manipulation`；反馈写在 `:active` 或 `pointerdown` |
| 下拉刷新或整页回弹抢走滚动 | 滚动到顶后继续传给页面 | 根元素 `overscroll-behavior: none`；内部滚动区 `overscroll-behavior: contain` |
| 内容停在刘海或底部横条外侧 | 浏览器默认把页面限制在安全区内 | `viewport-fit=cover` 加 `env(safe-area-inset-*)` |
| 长按按钮选中了文字 | 控件上的文字默认可选 | 控件上加 `user-select: none` |
| 横滑轮播时页面跟着上下动 | 浏览器分不清滚页面还是滚轮播 | 手势区域加 `touch-action: pan-y` |
| 状态栏颜色与页面不一致 | `theme-color` 只有一个值 | 按明暗各给一个 `theme-color` |

## 各项的取值和保留情况

### 高度单位

| 单位 | 用在 | 原因 |
|---|---|---|
| `100dvh` | 应用外壳、抽屉、底部固定的操作区 | 跟随地址栏的显示和收起 |
| `100svh` | 营销页首屏 | 取最小视口，滚动时布局保持稳定 |
| `100lvh`（即旧的 `vh`） | 基本用不到 | — |

`100dvh` 用在营销页首屏会在滚动时引起布局跳动。项目支持的浏览器不认识新单位时，在上面保留一行 `100vh` 作后备。

### 输入框

- 字号下限 16px（输入框字号的唯一完整说明；由 ui_render_check R04 和 ui_lint U01 检查）。设计稿要求桌面端用更小的字时，只在 `@media (pointer: coarse)` 里设 16px；按能力判断，不按屏幕宽度。本 Skill 已有的写法 `font-size: max(16px, …)` 等效。
- 查特异性：`.form input { font-size: 13px }` 这类更具体的规则会盖过 `input { font-size: 16px }`。逐个确认每个输入框最终算出的字号。
- 给键盘类型：验证码 `inputmode="numeric"`，金额 `inputmode="decimal"`，邮箱 `type="email"`，电话 `type="tel"`。
- 用户名和验证码加 `autocapitalize="none"` 和 `autocorrect="off"`。
- 回车键的文字用 `enterkeyhint="send"`／`"search"`／`"done"` 指明。
- 中文输入法的回车守卫见 `anti-slop-and-craft.md` 第 8 节。

### 点按

```css
button, a, [role="button"] { touch-action: manipulation; }

.button { transition: transform 120ms var(--ease-out), background-color 120ms; }
.button:active { transform: scale(0.96); background-color: var(--pressed-bg); }
```

按下反馈默认 120ms（范围 100–160ms），ease-out。需要脚本时监听 `pointerdown`。`-webkit-tap-highlight-color` 是可继承属性，写在 `html` 上对全部元素生效；项目写在 `button, a` 上时，只覆盖这两类元素，其余带点击处理的元素仍会闪。按下态用明确的前景和背景组合（SKILL.md 第 2 节），避免用整体透明度表示按下。

### 滚动

- 根元素用 `none`，内部滚动区（面板内容、聊天列表、侧栏）用 `contain`。`contain` 保留容器自己的回弹，同时拦住背后页面的移动。
- 页面本身是可滚动的文档、下拉刷新有用时，根元素保持默认值。
- 用 `overscroll-behavior` 解决滚动穿透。`touchmove` 加 `preventDefault()` 会让滚动整体失效，监听器也变成非被动，掉帧。

### 安全区

```html
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
```

```css
.app-header { padding-top: env(safe-area-inset-top); }
.bottom-bar { padding-bottom: env(safe-area-inset-bottom); }
.sheet { padding-bottom: calc(1rem + env(safe-area-inset-bottom, 0px)); }
```

缺少 `viewport-fit=cover` 时 `env()` 的值全是 0。需要处理的是固定头部、底部标签栏、toast、底部面板；普通正文靠头部的内边距就够。在 `calc()` 里用 `env()` 时写上后备值。

补上 `viewport-fit=cover` 之后页面会铺到刘海和底部横条下面，所以同一次改动里逐个检查：每个贴边的固定元素是否都有对应方向的 `env()` 内边距；横屏时左右两侧（`safe-area-inset-left`／`right`）；全屏遮罩和抽屉的内容区。

### 文字选择

```css
button, [role="button"], .tab, .chip, .drag-handle {
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}
```

只加在控件上。地址、错误信息、订单号是内容，保持可选。

### 触控方向

`touch-action` 的值表示浏览器还能做什么。

| 元素 | 值 | 含义 |
|---|---|---|
| 横向轮播（脚本手势） | `pan-y` | 浏览器保留纵向滚动，横向交给轮播 |
| 纵向拖拽的面板把手 | `pan-x` | 浏览器保留横向，纵向交给面板 |
| 完全自定义的手势区（滑块、画布） | `none` | 所有方向都由元素处理 |
| 调整窗格宽度的分隔条（横向拖动） | `none`，只加在分隔条本身 | 分隔条很窄，接管全部方向不影响页面滚动 |

`none` 只用在确实接管所有方向的元素上，范围尽量小，让用户能滚过它所在的页面。轮播能用原生滚动时，用 `scroll-snap-type: x mandatory` 和 `scroll-snap-align: start`，这时无需 `touch-action`。

### 状态栏颜色

```html
<meta name="theme-color" media="(prefers-color-scheme: light)" content="#ffffff" />
<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#2b2b2b" />
<meta name="color-scheme" content="light dark" />
```

取值等于页面最顶部的颜色（头部背景），品牌色用在别处。头部是半透明或玻璃材质时，取它叠在画布上合成后的实色。上面的色值是示例：深色按本 Skill 的规则用石墨灰，以项目头部的实际色值为准。应用用 class 切换主题时，切换时用脚本更新这个标签。Next.js 通过 `viewport` 导出设置 `themeColor`。安装成 PWA 时，manifest 的 `theme_color` 和 `background_color` 用同一组颜色。

## 新项目的基线

面向手机的应用在写第一个组件之前先放好：

```html
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, interactive-widget=resizes-content" />
```

```css
html {
  -webkit-tap-highlight-color: transparent;
  -webkit-text-size-adjust: 100%;
  overscroll-behavior: none; /* 只用于应用外壳；可滚动的文档页删掉这一行 */
}
input, textarea, select { font-size: 16px; }
button, a, [role="button"] { touch-action: manipulation; }
button, [role="button"] { user-select: none; -webkit-user-select: none; }
@media (hover: hover) and (pointer: fine) {
  /* 所有 :hover 规则放在这里 */
}
```

- `interactive-widget=resizes-content` 让 Android Chrome 的软键盘缩小布局视口，`100dvh` 和底部固定的输入框会跟着变。
- `-webkit-text-size-adjust: 100%` 阻止横屏时字号自动放大。
- 链接保持可选和可长按（复制链接是用户需要的功能），所以 `user-select: none` 只给按钮。
- Tailwind v4 的 `hover:` 变体已经编译成 `@media (hover: hover)`；v3 需要打开 `future.hoverOnlyWhenSupported`。

## 真机检查

1. 手机连 USB，开发服务器监听 `0.0.0.0`，用电脑的局域网 IP 打开。
2. iOS：Safari → 开发 → 设备。Android：`chrome://inspect`。
3. 用一台用了几年的手机测。打开键盘测一次，横屏测一次。
4. 目标包含 PWA 时，安装后再测：独立模式下视口、安全区、状态栏的行为都不同。

Xcode 模拟器比浏览器模拟准，触感仍然测不出。

## 交付说明

修复任务：

- 对上了哪个症状，一句原因。
- 改了什么：文件和声明，一行一条。
- 哪些从代码确认了，哪些需要用户在真机上确认。没有真机时写“未在真机验证”。

只读检查：用 [工艺审计清单](craft-checklist.md) 第 8 节的结构。问题表每行写严重度、位置、对上的症状、修法。严重度：挡住操作或内容的记“高”（输入框放大、按钮被地址栏或横条挡住、滚动被抢走）；手感类记“中”（hover 粘住、点按灰闪、点按延迟）；外观类记“低”（状态栏颜色）。表后单列“需要真机确认”的项目。

## 自查表

| 发现 | 改成 |
|---|---|
| `user-scalable=no` 或 `maximum-scale=1` | 删掉；输入框字号 16px |
| hover 样式没有门控 | `@media (hover: hover) and (pointer: fine)` |
| 应用外壳或底部固定区用 `100vh` | `100dvh` |
| 营销页首屏用 `100dvh` | `100svh` |
| 只在 `click` 时给按下反馈 | `:active` 或 `pointerdown` |
| 用 `touchmove` 加 `preventDefault()` 拦滚动 | `overscroll-behavior` |
| `body` 上加 `user-select: none` | 只加在控件上 |
| 用户要滚过的元素上加 `touch-action: none` | `pan-x` 或 `pan-y` |
| 用了 `env(safe-area-inset-*)`，缺 `viewport-fit=cover` | 补上 meta |
| 明暗共用一个 `theme-color` | 各给一个 |
| 读 UA 判断触屏 | `(hover)`／`(pointer)` 媒体查询 |
| 只在设备模拟里确认过 | 真机确认，或写明未验证 |
