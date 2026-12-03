# 选库、Sonner 与变体原型

来源：`emilkowalski/skills` 的 `pick-ui-library`、`ask-sonner`、`prototype`（MIT，Copyright (c) 2026 Emil Kowalski），按上游 2026-11-13 版取值。许可和对照见 [第三方来源与许可](third-party-sources.md)。本文用自己的写法重写。

| 任务 | 读哪一节 |
|---|---|
| 需要一个组件或能力，要决定用哪个库 | 第 1 节 |
| 项目里用 Sonner 做 toast，要接入、定制或排错 | 第 2 节 |
| 用户要同一块界面的几个不同方案来挑 | 第 3 节 |

## 1. 选库

适用：React 前端。其他框架按同样的步骤，库从该框架的生态里选。

步骤：

1. 认定任务，而非用户点名的库。“要一个下拉”是无样式组件任务。
2. 先看 `package.json`。项目已有清单里的库，就用它。项目用的是同类的另一个库（如用 react-window 做虚拟化）时，继续用现有的库，在回复里提一句清单的建议；换依赖要用户同意。
3. 推荐一个库，一句话说明用途，需要时装好并接上。
4. 清单没覆盖的任务，直接说明已离开清单，再按用户全局规则处理：先搜官方文档和现成实现，对比两三种做法。

库的版本和 API 会变。装之前到官方文档确认当前用法。

| 任务 | 库 | 保留情况 |
|---|---|---|
| 无样式、可访问的组件：对话框、弹层、菜单、选择器 | Base UI（base-ui.com） | 项目已用 Radix 或 shadcn/ui 时继续用 |
| 命令面板（⌘K） | cmdk | — |
| toast、通知 | Sonner | 用法见第 2 节 |
| 抽屉、底部面板 | Vaul | — |
| 一次性验证码输入 | input-otp | — |
| 调参面板 | Leva | 只用于原型和调试 |
| 弹簧、布局动画、退场动画、手势驱动的值 | Motion（motion.dev） | hover 和淡入用 CSS transition（`motion.md` 第 3 步） |
| 数字变化动画：计数、价格、统计 | NumberFlow | 配 `tabular-nums` |
| 文字变化动画 | torph | 只用于说服和体验模式 |
| 3D 地球 | Cobe | 只用于说服和体验模式 |
| 动态 OG 图（HTML/CSS 转 SVG） | Satori | — |
| 代码高亮 | shiki | — |
| 实时流式图表：数据持续到达，图随时间滚动 | Liveline | 画图前读 `dataviz` 技能 |
| 其他图表 | recharts | 画图前读 `dataviz` 技能 |
| 拖放 | dnd kit | — |
| 虚拟化：长列表、大表格 | Virtuoso | — |
| 状态管理 | zustand | — |
| 条件拼接 `className` | clsx | — |
| 带变体的组件样式（尺寸、意图、状态），配 Tailwind | cva | 与 clsx 可以一起用 |
| 主题切换、深色模式，加载时不闪 | next-themes | — |

与用户偏好的关系：清单只决定功能和行为由哪个库承担。视觉仍按本 Skill：灰阶结构加一个强调色、玻璃只用于浮层。库自带的默认样式（Sonner 的 `richColors`、shadcn 的默认主题）属于公版，按项目设计重做（SKILL.md 第 4 节）。

见到下面的写法时提出换库：

| 现状 | 建议 |
|---|---|
| 手写的 toast，或用对话框库凑的 toast | Sonner |
| 用 `div` 拼的下拉或对话框，手工管理焦点 | Base UI |
| 靠重渲染文字来“动”一个数字 | NumberFlow |
| 直接渲染 1000 行以上的列表 | Virtuoso |
| 用层层传递的 `useState` 共享状态 | zustand |
| 三层嵌套三元表达式拼 `className` | clsx；有变体时用 cva |

## 2. Sonner

Sonner 是 React 的 toast 库。下面的 API 取自上游技能 2026-11-13 版；遇到对不上的行为，以 sonner.emilkowal.ski 的文档和已安装版本的类型定义为准。

### 接入

1. 整个应用挂一个 `<Toaster />`，尽量靠近根（Next.js 放在 `layout.tsx`，可以放在服务端组件里）。保持常驻：按页面挂或条件渲染会让 toast 消失；第二个没有 `id` 的 Toaster 会让每条 toast 出现两次。
2. `toast()` 在客户端代码里调用：事件处理、effect、回调。它是普通函数。服务端调用无效；在 server action 里返回结果，由客户端收到后调用 `toast()`。

```jsx
import { Toaster } from 'sonner'; // 一次，在 layout
import { toast } from 'sonner';   // 客户端任意位置
```

### 调用

| 需要 | 调用 |
|---|---|
| 普通消息 | `toast('标题')`；第二行用 `{ description }` |
| 带成功、错误、信息、警告图标 | `toast.success()`、`toast.error()`、`toast.info()`、`toast.warning()` |
| 自己管理状态的加载中 | `toast.loading('…')`，之后用同一个 `id` 更新 |
| 跟随一个 promise 的 加载 → 成功／失败 | `toast.promise(promise, { loading, success, error })`；`success` 和 `error` 可以是函数 |
| 带操作按钮 | `{ action: { label, onClick } }`；点击后关闭，`onClick` 里调用 `event.preventDefault()` 可保持打开。`cancel` 是次要按钮 |
| 自定义 JSX，保留默认外壳 | `toast(<jsx />)` |
| 自定义 JSX，完全无样式 | `toast.custom((t) => <jsx />)` |

- 更新：用同一个 `id` 再调用一次，只改传入的属性。`const id = toast.loading('上传中'); toast.success('已上传', { id });`
- 常驻：`{ duration: Infinity }`。默认 4000ms。
- 关闭：`toast.dismiss(id)`；`toast.dismiss()` 关闭全部。
- 读取当前 toast：React 里 `useSonner()`，React 外 `toast.getToasts()`；`toast.getHistory()` 包含已关闭的。
- 文本里放链接或组件：标题或描述传函数，`toast(() => <a href="…">查看</a>)`。
- 多个 Toaster：各给一个 `id`，调用时 `toast('…', { toasterId: 'canvas' })`。带 `id` 的 Toaster 只显示指向它的 toast；不带 `id` 的只显示未指定目标的。
- 关闭回调：`onDismiss` 在点关闭按钮、滑走、`toast.dismiss()` 时触发；`onAutoClose` 在超时时触发。两者分开。

### Toaster 的常用属性

| 属性 | 默认值 | 说明 |
|---|---|---|
| `theme` | `'light'` | `'light'`、`'dark'`、`'system'`。默认不跟随系统 |
| `position` | `'bottom-right'` | 六个位置：`top-`／`bottom-` 加 `left`／`center`／`right` |
| `richColors` | `false` | 成功和错误用彩色 |
| `expand` | `false` | 默认展开；否则 hover 时展开 |
| `visibleToasts` | `3` | 同时可见的条数 |
| `closeButton` | `false` | 每条加关闭按钮 |
| `offset` | `'24px'` | 距屏幕边缘；可按边给对象 |
| `mobileOffset` | `'16px'` | 屏宽小于 600px 时的边距 |
| `swipeDirections` | 由 `position` 推导 | 允许滑走的方向 |
| `hotkey` | `['altKey', 'KeyT']` | 聚焦 toast 区域的快捷键 |
| `gap` | `14` | 展开时条目间距 |
| `toastOptions` | — | 应用到每条 toast 的默认选项；单条的选项覆盖它 |
| `icons` | — | 替换默认图标；`null` 去掉 |
| `containerAriaLabel` | `'Notifications'` | 容器的 ARIA 标签 |

单条 toast 的其他选项：`icon`、`dismissible`、`invert`、`style`、`classNames`（`toast`、`title`、`description`、`actionButton`、`cancelButton`、`closeButton`）、`unstyled`、`testId`。

### 定制样式

按改动幅度选一级：

1. 默认样式。
2. 行内微调：Toaster 的 `toastOptions={{ style }}`，或单条的 `style`。
3. 给各部件加 class：`toastOptions={{ classNames: { … } }}`。Sonner 注入的样式优先级更高，每个 class 都要 `!important`（Tailwind 写 `!text-…`）。
4. 无头：`toast.custom()` 加自己的 JSX，保留 Sonner 的定位、堆叠和滑动。再包一层项目自己的 `toast()` 函数。

要标 `!important` 的 class 超过三四个时，直接用第 4 级。

本 Skill 的取法：项目有自己的设计时用第 4 级，toast 用实色底、灰阶边界，状态靠图标和文字区分；`richColors` 保持关闭（SKILL.md 第 2 节：红绿状态色不作默认依赖）。确有业务安全需求时可以给错误 toast 小面积语义色。

主题：`theme` 默认 `'light'`。跟随系统传 `theme="system"`；用 next-themes 时传 `<Toaster theme={resolvedTheme} />`。

### 排错

| 症状 | 原因和修法 |
|---|---|
| toast 不出现 | 没挂 `<Toaster />`，或它被卸载了。在根上挂一个。从 server action 调用时改到客户端调用 |
| 同一条出现两次 | 挂了两个 Toaster（layout 和页面各一个），留一个。或在 effect 里调用，开发模式 StrictMode 执行了两次：改到事件处理里调用，或传固定的 `id` |
| Tailwind 或 CSS class 不生效 | 被默认样式盖住。加 `!important`，或用无头方式 |
| 完全没有样式（Astro、视图过渡里常见） | 注入的样式表丢了。在 layout 里显式引入：`import 'sonner/dist/styles.css'` |
| 在 Shadow DOM 里没有样式 | 样式注入到了 `document.head`。把内容含 `[data-sonner-toaster]` 的 style 标签复制进 shadow root |
| 被对话框或遮罩挡住，或被裁切 | 祖先元素建立了层叠上下文（`transform`、`filter`）或裁切了它（`overflow`），或遮罩的 z-index 更高。把 `<Toaster />` 移到文档根，放在对话框容器外面 |
| 深色模式不生效 | `theme` 默认 `'light'`。设 `theme="system"` 或传解析后的主题 |
| 成功和错误都是灰的 | 这是默认外观。按上面“本 Skill 的取法”处理 |
| toast 一直不关 | `duration: Infinity`，或 `toast.promise` 的 promise 一直没有结果 |
| `toast.promise` 卡在加载中 | 第一个参数要是 promise 或返回 promise 的函数，并且它确实 resolve 或 reject |
| 滑动关闭方向不对 | 方向由 `position` 推导。用 `swipeDirections` 覆盖 |
| 每个 Toaster 都显示了同一条 | 给每个 Toaster 设 `id`，调用时传 `toasterId` |
| 手机上太贴边 | 调 `mobileOffset`（屏宽小于 600px，默认 16px）和 `offset` |

Sonner 的 toast 动效是 400ms `ease`，用 `transition` 实现，可中断；进出同一条边（`motion.md` 第 5、6 步）。

## 3. 变体原型

适用：用户要“做几个版本看看”“给我几个方向挑”，对象是一块界面（一个 toast、一张定价卡、一个按住删除的按钮）。与 `anti-slop-and-craft.md` 第 7 节的“做 3 个以上变体”是同一做法，这里给出具体流程。

规则：

1. 探索阶段只在原型区里写代码，生产代码保持原样。用户选定之后才合入选中的那个。
2. 每个变体在一个说得出名字的维度上不同：布局、密度、性格、动效、交互方式。只差强调色或文案的两个方案算一个，换掉其中一个。
3. 每个变体都按本 Skill 的规则做足：灰阶结构加项目强调色、动效数值取自 `motion.md`、减少动态效果已处理。变体共用项目的 token，看起来都像这个产品明天能上线的样子。
4. 每个变体可以实际操作：真实交互、真实动效、接近产品的内容。缺的数据写明缺失（SKILL.md 第 5 节）。
5. 选定后删除原型区，用户要求保留时保留。

流程：

1. **定范围**：一次一块。描述跨多个组件时（“整个看板”），选杠杆最高的一块，说明选了哪块和原因，其余列为后续。
2. **摸底**：技术栈、样式方案、动效库；token（颜色、圆角、间距、字体、缓动）；产品性格；这块界面所处的位置（背景、相邻元素、尺寸）。没有项目时用克制的默认外观：中性灰、一个强调色、系统字体。
3. **定方向**：默认 3 个，最多 5 个。写代码前列出每个变体的名字和维度。名字描述方向（“安静”“编辑感”“紧凑”），不用“方案 A／B／C”。
4. **搭原型区**：有开发服务器的项目里，用一条独立路由（如 `/prototypes/<名称>`），每个变体一个文件；生产代码不从原型区引入任何东西。没有项目时，用一个自包含的 HTML 文件，放在任务目录或临时目录。
5. **一次显示一个变体**：全尺寸，放在真实的周边环境里（toast 后面有页面，卡片旁边有同级卡片）。并排缩略图会让间距和比例失真。
6. **验证后交给用户**：自己把每个变体翻一遍，确认都能渲染、交互有响应、控制台没有报错；有浏览器工具时每个截一张图。然后给出下表，并停下等用户选。

| # | 变体 | 维度 | 适合的情况 | 代价 |
|---|---|---|---|---|
| 1 | 安静 | 动效最少，用边界代替阴影 | 每天都用的工具 | 记忆点最少 |
| 2 | 编辑感 | 大字号，留白多 | 这个时刻值得强调 | 占纵向空间 |

表里对每个变体写一行何时胜出、一行代价，保持中立。用户问推荐哪个时，按产品性格和使用频率给理由。做的过程中两个变体趋同了，就删掉一个并说明。

7. **合入**：按项目约定（文件位置、命名、token）把选中的变体放到它该在的位置，删除原型区。用户要再来一轮时保留原型区，围绕用户倾向的方向重新定一组。

### 切换条

切换条是原型的工具，不参与比较。每次用同一个样子，这样用户不会把它当成设计的一部分。

- 外观：底部居中的小浮条，深色实底，系统字体，每个变体一个按钮，当前项高亮。它不用项目的强调色和字体。
- 变体本身占据底部中间时（toast 堆、底部面板），切换条移到顶部。
- 切换变体即时完成，无过渡（翻看属于高频动作）。
- 至少一个变体有进场或状态动画时，加一个“重播”按钮。
- 键盘：数字键 `1–N` 和左右方向键切换，`R` 重播。焦点在输入框、文本域、选择器或可编辑区域内，或按着修饰键时，忽略按键。
- 当前变体写进 URL 参数（`?v=2`），刷新后保持。
- 切换时重新挂载变体，让进场动画重播。

```html
<nav class="variant-bar" aria-label="原型变体"></nav>
<main id="stage"></main>
```

```css
.variant-bar {
  position: fixed; left: 50%; bottom: 24px; transform: translateX(-50%);
  display: flex; gap: 2px; padding: 4px; border-radius: 10px;
  background: #2b2b2b; color: #f2f2f2; font: 13px/1 system-ui, sans-serif; z-index: 9999;
}
.variant-bar[data-position="top"] { bottom: auto; top: 24px; }
.variant-bar button {
  all: unset; padding: 8px 12px; border-radius: 6px; cursor: pointer;
}
.variant-bar button[aria-current="true"] { background: #f2f2f2; color: #1f1f1f; }
.variant-bar button:focus-visible { outline: 2px solid #f2f2f2; outline-offset: 2px; }
```

```js
// variants: [{ name: '安静', render: () => '<html 字符串>' }, …]
const stage = document.getElementById('stage');
const bar = document.querySelector('.variant-bar');
let current = 0;

function mount() {
  stage.innerHTML = '';
  requestAnimationFrame(() => { stage.innerHTML = variants[current].render(); });
}

function select(i) {
  current = (i + variants.length) % variants.length;
  bar.querySelectorAll('[data-variant]').forEach((b, j) =>
    j === current ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current'));
  const url = new URL(location.href);
  url.searchParams.set('v', current + 1);
  history.replaceState(null, '', url);
  mount();
}

variants.forEach((v, i) => {
  const b = document.createElement('button');
  b.textContent = v.name;
  b.dataset.variant = i;
  b.addEventListener('click', () => select(i));
  bar.append(b);
});
const replay = document.createElement('button');
replay.textContent = '重播';
replay.addEventListener('click', mount);
bar.append(replay);

document.addEventListener('keydown', (e) => {
  const t = e.target;
  if (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable) return;
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  const n = Number(e.key);
  if (n >= 1 && n <= variants.length) select(n - 1);
  else if (e.key === 'ArrowRight') select(current + 1);
  else if (e.key === 'ArrowLeft') select(current - 1);
  else if (e.key.toLowerCase() === 'r') mount();
});

select((Number(new URLSearchParams(location.search).get('v')) || 1) - 1);
```

在框架里保持同样的行为，用框架的方式表达：状态代替 `innerHTML`，用 `key` 触发重新挂载。没有任何变体带动画时，去掉“重播”按钮。
