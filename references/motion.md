# 动效构建（网页）

来源：`emilkowalski/skills` 的 `emil-design-eng`、`animate`，以及 `apple-design` 的动效部分（MIT，Copyright (c) 2026 Emil Kowalski）。许可全文和逐技能对照见 [第三方来源与许可](third-party-sources.md)。本文用自己的写法重写，按上游 2026-11-13 的更正版取值。

优先级：用户偏好 > 本文 > [反 AI 痕迹与细节规范](anti-slop-and-craft.md) 第 8 节的 Claude 桌面端原值。本文是动效数值的唯一出处；`anti-slop-and-craft.md` 第 3 节是它的摘要，两处数值相同。用户认可的方向是“轻快、像苹果”：短、跟手、可中断（evidence.md E19）。

数值是起点。项目已有缓动或时长 token 时，沿用项目 token，只补缺的。

## 用法

写动效时按第 1 到第 7 步依次判断。第 1、2 步的结论可以是“保持即时切换”，这时交付零行动效代码，并说明原因。每一步直接下结论，写一行理由，然后写代码；给用户的是一个方案，备选方案只在用户要求对比时给。

## 1. 先定是否要动

| 情境 | 做法 | 保留情况 |
|---|---|---|
| 一天用 100 次以上，或由快捷键触发的开关、导航、切换：命令面板开关、`j`／`k` 换篇、快捷键切标签 | 即时切换，零动画 | Raycast 的开关就是即时的。焦点环的颜色过渡、Tab 聚焦时出现的跳过链接属于焦点反馈，在这一条之外，按“一天几十次”一档处理 |
| 一天几十次：hover、列表上下移动、频繁的开关 | 即时切换，或只留几乎察觉不到的变化（≤150ms，位移 ≤2px） | 按下反馈属于这一档，保留 |
| 偶尔：对话框、抽屉、toast、设置 | 标准动效，取第 5 步的数值 | — |
| 少见或首次：新手引导、空状态、成功、庆祝 | 可以加有性格的动效，弹性和较长节拍只放在这里 | 操作模式的工作台仍从简 |

判断频率看用户，不看开发者：开发时看 5 次觉得好看的动画，用户一天看 200 次。频率从产品文档和交互性质推断时，在交付或评审里标“推断”。

## 2. 说出目的

动效的目的从下面六个词里选一个。选不出就保持即时切换。

| 目的 | 含义 | 例子 |
|---|---|---|
| 反馈 | 界面确认收到了操作 | 按钮按下缩小 |
| 空间一致 | 说明东西从哪来、到哪去 | toast 从哪边进就从哪边出 |
| 状态指示 | 让状态变化看得出来 | 按钮在“提交中”和“已完成”之间变形 |
| 避免突变 | 内容出现、消失、换位时有过渡 | 列表项加入 |
| 讲解 | 演示功能怎么用 | 只用于说服模式的页面和新手引导 |
| 愉悦 | 给少见的时刻加分 | 只用于第 1 步的“少见或首次”一档 |

用户正在读或正在操作的数据保持静止：图表、表格、价格。跟随鼠标的装饰效果只放在说服模式的页面上。

## 3. 选工具

从上往下，第一个够用的就停。

| 需要 | 工具 |
|---|---|
| hover、按下、颜色、由 class 或属性控制的状态切换 | CSS `transition` |
| 元素挂载时的进场，状态由 CSS 表达 | CSS `@starting-style`；浏览器支持不足时退回“挂载后设 `data-mounted`”的写法 |
| 路径固定、页面忙时也要顺的动画 | CSS `animation`（`transform` 和 `opacity` 的动画在合成线程上跑） |
| 需要用脚本控制，又想要 CSS 的性能 | WAAPI：`element.animate(keyframes, options)` |
| 弹簧、布局动画、退场动画、手势驱动的值 | Motion（`motion.dev`，原 Framer Motion） |

- 一个淡入不值得装动效库。项目没有 Motion 时，先用前四种。
- 任务要的是组件（toast、抽屉、命令面板、下拉）时，先读 [选库与变体原型](libraries-and-variants.md)，用现成的无样式组件，避免手写焦点管理。
- 营销页的滚动叙事可以另用 GSAP（见 SKILL.md“实施与交付”）；工作台保持前四种工具。

## 4. 选属性

| 情境 | 做法 | 保留情况 |
|---|---|---|
| 任何 UI 动画 | 只动 `transform` 和 `opacity` | `clip-path` 可以动（见第 9 节）；手风琴可以动 `height`，优先用 `grid-template-rows: 0fr → 1fr` |
| 写 `transition` | 逐项列出属性，如 `transition: transform 120ms var(--ease-out)` | `transition: all` 一律改掉 |
| 进场 | 从 `scale(0.95)` 加 `opacity: 0` 开始，可用范围 0.9–0.97 | `scale(0)` 一律改掉：现实里的东西有初始形状 |
| 弹层、下拉、菜单、tooltip | `transform-origin` 设在触发点。Base UI 提供 `var(--transform-origin)`，Radix 提供 `var(--radix-popover-content-transform-origin)` | 对话框保持 `center`，因为它不挂在某个触发点上 |
| 位移量：抽屉、底部面板、toast（整块滑入滑出） | 用百分比：`translateY(100%)` 等于元素自身高度，内容变高也成立 | — |
| 位移量：弹层、对话框、列表项（原地出现） | 小位移 4–8px 加淡入，或缩放加淡入 | — |
| 按下缩放 | 按钮（含整行宽的按钮）用 `scale()`，文字和图标一起缩 | 列表行、表格行、菜单项用底色变化 |
| 拖拽中更新位置 | 直接写该元素的 `style.transform` | 在父元素上改 CSS 变量会让所有子元素重算样式，子元素多时掉帧 |
| Motion 的 `x`／`y`／`scale` 简写 | `motion` 14.2 起在 HTML 元素上已硬件加速，直接用 | 14.2 之前和旧的 `framer-motion` 包：页面忙时改写完整字符串 `animate={{ transform: "translateX(100px)" }}` |
| Motion 的布局动画（`layout`、`layoutId`）、带 `onUpdate` 的动画、拖拽惯性 | 这些在所有版本都跑在主线程。页面加载期间要顺的地方（如标签页指示条）改用 CSS | — |
| `will-change` | 测到掉帧或抖动后再加，只在动画进行时加 | — |
| `filter: blur()` | 过渡中的模糊保持在 20px 以内，Safari 上开销大 | 大面积 `backdrop-filter` 保持静态 |

## 5. 缓动和时长

缓动按下面的顺序判断：

| 情境 | 缓动 |
|---|---|
| 进场或退场 | ease-out：`cubic-bezier(0.23, 1, 0.32, 1)` |
| 已在屏幕上的元素移动或变形 | ease-in-out：`cubic-bezier(0.77, 0, 0.175, 1)` |
| hover、颜色变化 | `ease` |
| 持续匀速推进：跑马灯、转圈、按住确认的填充 | `linear` |
| 数值一次跳到新位置的进度条 | ease-out |
| 抽屉和底部面板（iOS 感） | `cubic-bezier(0.32, 0.72, 0, 1)` |
| 其余 | ease-out |

```css
:root {
  --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
  --ease-in-out: cubic-bezier(0.77, 0, 0.175, 1);
  --ease-drawer: cubic-bezier(0.32, 0.72, 0, 1);
}
```

- UI 上的 `ease-in` 一律换成 ease-out。`ease-in` 起步慢，正好拖住用户盯着看的那一刻；同样 200ms，ease-out 感觉更快。
- 浏览器内置的 `ease-out` 力度偏弱。有意设计的动画用上面的曲线。例外：toast 用内置 `ease`（见下表）。
- 需要别的曲线时到 easing.dev 或 easings.co 取，手调贝塞尔容易出怪曲线。
- 项目已有 `--dl-ease: cubic-bezier(.2,.8,.2,1)`（`assets/tokens.css`）时继续用它当 ease-out，全站一条。

时长：

| 元素 | 时长 |
|---|---|
| 按钮按下 | 默认 120ms，范围 100–160ms |
| tooltip、小弹层 | 125–200ms |
| 下拉、选择器 | 150–250ms |
| 对话框 | 200–300ms，上限 500ms |
| 抽屉、底部面板 | 300–500ms，配 `--ease-drawer` |
| toast | 400ms `ease`（Sonner 的取值，比一般 UI 慢一点，显得从容） |
| 讲解和营销动画 | 可以更长 |

- UI 动效默认在 300ms 以内。对话框、抽屉、底部面板、toast 是成文的例外。
- 退场比进场轻：时长短约 20%、位移更小（如进 250ms，出 200ms）。
- 遮罩与它的面板用同一时长和缓动。
- 骨架屏和加载转圈的周期，本 Skill 没有定值，沿用项目现值。
- 同一组 tooltip：第一个有延迟和动画，之后相邻的立即出现（时长 0）。
- 加载转圈转得快一点，同样的等待时间感觉更短。

## 6. 中断与退场

| 情境 | 做法 | 数值 |
|---|---|---|
| 用户能在播放途中再次操作的东西：toast、开关、展开收起，以及能在进场途中按 Esc 或点遮罩关闭的对话框和抽屉 | 用 `transition`（或 WAAPI）。它从当前值转向新目标；`@keyframes` 会从头重播或跳变 | — |
| 循环（转圈、骨架屏、跑马灯）和不会被打断的一次性编排（说服模式的页面载入） | 用 `@keyframes` | — |
| 手指或鼠标正在拖的东西 | 用弹簧（第 8 节）。弹簧在中断时保留速度 | — |
| 退场路径 | 与进场同一条路径：从右边进就从右边出 | — |
| 需要用户下决心的操作（按住删除） | 按下慢，松开快 | 按下 2s `linear`，松开 200ms ease-out |
| 动画播放期间 | 输入保持可用。用户能在动画中途再次点击或抓住元素 | — |

## 7. 减少动态效果与悬停门控

这两段随动效一起交付，放在同一次提交里。

```css
@media (prefers-reduced-motion: reduce) {
  .sheet { transition: opacity 200ms var(--ease-out); transform: none; }
  .sheet[data-closed] { opacity: 0; transform: none; }
}

@media (hover: hover) and (pointer: fine) {
  .card:hover { transform: scale(1.02); }
}
```

- 减少动态效果的含义是更少、更轻：去掉位移、缩放、视差和回弹，保留帮助理解的 `opacity` 和颜色变化，降级为 200ms 淡入淡出。
- 触屏会在点按后留下 hover 状态。hover 门控的统一规则：会在手机上用的项目，全部 `:hover` 规则放进 `(hover: hover) and (pointer: fine)`；评审时，未门控的 hover 形变（`transform`）记“中”，未门控的 hover 颜色或底色记“低”。按下反馈写在 `:active` 上，所有输入方式都生效。
- 项目用全局重置块（`* { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }`）时，它会压掉单独写的 200ms 降级。两种做法选一种：全局重置，或逐组件降级；本 Skill 用逐组件降级。
- 表达等待的循环（加载转圈、骨架屏）在减少动态效果下保留。`scroll-behavior: smooth` 在减少动态效果下设回 `auto`。（这两条是本 Skill 的补充，上游技能没有。）
- 明暗主题切换时前景和背景同步生效（SKILL.md 第 2 节）：颜色类属性要么都过渡、要么都即时。
- Motion 里用 `useReducedMotion()` 分支位移值。
- 另外两个系统设置同样要响应：`prefers-reduced-transparency: reduce` 下浮层改实色、去掉模糊；`prefers-contrast: more` 下用接近实色的底加清楚的边框。
- 避免整屏移动的背景、5 秒一个周期左右的慢速循环摆动、明暗主题切换时的亮度突跳。

## 8. 弹簧与手势

适用：拖拽、滑动关闭、底部面板、轮播、任何手指停在元素上的交互。

### 弹簧参数

| 情境 | Motion 写法 | 说明 |
|---|---|---|
| 默认：无回弹 | `{ type: "spring", bounce: 0, duration: 0.4 }` | 相当于 Apple 的阻尼比 1.0、响应 0.3–0.4 |
| 手势带了动量（甩、抛、拖拽松手） | `{ type: "spring", bounce: 0.2, duration: 0.5 }` | bounce 取 0.1–0.3；相当于阻尼比约 0.8 |
| 需要逐项控制 | `{ type: "spring", mass: 1, stiffness: 100, damping: 10 }` | Motion 的 `damping` 是物理系数，与 Apple 的阻尼比是两个量 |

- 回弹只用在前一刻有动量的地方。淡入的菜单带回弹显得错；被甩出去的卡片带回弹显得对。
- 弹簧的 `duration` 是感知时长，弹簧本身没有固定终点。
- 跟随鼠标的装饰效果用 `useSpring` 包一层，让数值有惯性；这类效果只用于说服模式。
- `bounce`／`elastic` 缓动曲线保持不用（`anti-slop-and-craft.md` 第 3 节）。

### 手势规则

| 情境 | 做法 | 数值 |
|---|---|---|
| 按下 | 在 `pointerdown` 时给反馈，在松开时提交 | 按下反馈默认 120ms |
| 开始拖 | `setPointerCapture`；记录抓取点与元素的偏移，元素保持贴在手指下的那一点 | — |
| 判定方向 | 移动超过阈值后再锁定方向，之后 1:1 跟手 | 阈值约 10px |
| 拖动过程 | 每一帧都更新界面，1:1 跟随指针 | — |
| 多指 | 拖动开始后忽略新的触点 | `if (isDragging) return` |
| 拖过边界 | 用橡皮筋阻尼，拖得越远跟得越少 | 见下方 `rubberband` |
| 松手后去哪 | 用速度推算落点，再吸附到离落点最近的停靠位 | 见下方 `project` |
| 滑动关闭 | 距离够，或速度够，任一满足就关闭 | 速度阈值约 0.11 px/ms |
| 松手到动画的衔接 | 把松手速度传给弹簧的初速度 | Motion 的 `velocity` 直接收 px/s |
| 动画中途被再次抓住 | 从元素当前屏幕位置继续，接着跟手 | 读实时 transform，或用自带此行为的弹簧库 |
| 手势反向 | 用能保留速度的弹簧换目标 | 直接替换动画会出现速度断点 |
| 二维移动 | X、Y 各用一根弹簧 | — |
| 手势识别 | 从第一次移动起并行判断所有可能的手势，意图明确后取消其余 | 只报告最终结果的事件（`swipeleft` 一类）拿不到过程，避免使用 |
| 双击 | 只在确实有双击功能的元素上识别 | 双击识别会给单击加延迟 |

```js
// 速度推算落点（指数衰减形式，Apple《Designing Fluid Interfaces》示例代码的公式）
// velocity 单位 px/s；decelerationRate 0.998 接近系统滚动，0.99 更干脆
function project(velocity, decelerationRate = 0.998) {
  return (velocity / 1000) * decelerationRate / (1 - decelerationRate);
}

// 橡皮筋：overshoot 为越界距离，dimension 为容器尺寸
function rubberband(overshoot, dimension, constant = 0.55) {
  return (overshoot * dimension * constant) / (dimension + constant * Math.abs(overshoot));
}

// 松手
const target = nearestSnapPoint(position + project(releaseVelocity));
animate(el, { y: target }, { type: "spring", bounce: 0.2, duration: 0.5, velocity: releaseVelocity });
```

原生滚动能做的优先用原生：轮播用 `scroll-snap-type: x mandatory`，浏览器自带的物理比手写弹簧好。

快速运动的元素可以加轻微的运动模糊或拉伸，表达速度；这一条只用于说服和体验模式。

## 9. clip-path 技法

`clip-path: inset(上 右 下 左)` 从四边向内裁切，可以做过渡，开销低。

| 情境 | 做法 | 数值 |
|---|---|---|
| 按住确认（破坏性操作） | 覆盖层从 `inset(0 100% 0 0)` 过渡到 `inset(0 0 0 0)`；按钮同时用全站的按下缩放值 | 按下 2s `linear`，松开 200ms ease-out |
| 标签页切换时文字和底色要同步换色 | 复制一份标签列表并做成选中样式，用 `clip-path` 只露出当前标签，切换时动裁切区 | 250ms ease-in-out |
| 滚动进入时揭示图片 | 从 `inset(0 0 100% 0)` 到 `inset(0 0 0 0)`；`IntersectionObserver` 触发一次 | 600ms ease-in-out；只用于说服和体验模式 |
| 前后对比滑块 | 两张图叠放，按拖拽位置改上层的右侧裁切值 | — |

按住确认与 `anti-slop-and-craft.md` 第 4 节“优先撤销”的关系：能撤销的操作直接执行并给撤销入口；按住确认只用于不可逆操作，是确认框的替代形式。

## 10. 配方

以下代码使用第 5 步的三个变量。`[data-starting-style]`／`[data-ending-style]` 是 Base UI 的状态属性；用其他组件库时换成对应属性或 `@starting-style`。

```css
/* 按钮按下。全站只用一个缩放值；本 Skill 的默认是 0.96，Emil 用 0.97 */
.button { transition: transform 120ms var(--ease-out); }
.button:active { transform: scale(0.96); }

/* 下拉、弹层、菜单 */
.popover {
  transform-origin: var(--transform-origin);
  transition: opacity 200ms var(--ease-out), transform 200ms var(--ease-out);
}
.popover[data-starting-style], .popover[data-ending-style] { opacity: 0; transform: scale(0.95); }

/* tooltip：更快；同组第二个起即时 */
.tooltip {
  transform-origin: var(--transform-origin);
  transition: opacity 125ms var(--ease-out), transform 125ms var(--ease-out);
}
.tooltip[data-starting-style], .tooltip[data-ending-style] { opacity: 0; transform: scale(0.97); }
.tooltip[data-instant] { transition-duration: 0ms; }

/* 对话框：保持居中，遮罩同步淡入 */
.modal { transition: opacity 250ms var(--ease-out), transform 250ms var(--ease-out); }
.modal[data-starting-style], .modal[data-ending-style] { opacity: 0; transform: scale(0.96); }
.backdrop { transition: opacity 250ms var(--ease-out); }

/* 抽屉、底部面板 */
.drawer { transition: transform 500ms var(--ease-drawer); }
.drawer[data-closed] { transform: translateY(100%); }

/* toast：transition 可中断；进出同一条边 */
.toast {
  transition: opacity 400ms ease, transform 400ms ease;
  @starting-style { opacity: 0; transform: translateY(100%); }
}

/* 手风琴：不测高度 */
.collapse { display: grid; grid-template-rows: 0fr; transition: grid-template-rows 200ms var(--ease-out); }
.collapse[data-open] { grid-template-rows: 1fr; }
.collapse > div { min-height: 0; overflow: hidden; }

/* 成组进场：只用于用户偶尔看到的列表。静止状态就是可见状态，动画被关掉时内容照常显示 */
.item { animation: item-in 300ms var(--ease-out) backwards; }
.item:nth-child(2) { animation-delay: 50ms; }
.item:nth-child(3) { animation-delay: 90ms; }
.item:nth-child(4) { animation-delay: 120ms; }
@keyframes item-in { from { opacity: 0; transform: translateY(8px); } }

/* 原生 <dialog> 和 popover（本 Skill 的补充）：关闭时元素不渲染，所以进场用 @starting-style，
   退场靠 display 和 overlay 的离散过渡。浏览器不支持时直接显示和隐藏 */
dialog, [popover] {
  opacity: 0; transform: scale(0.96);
  transition: opacity 200ms var(--ease-out), transform 200ms var(--ease-out),
              overlay 200ms allow-discrete, display 200ms allow-discrete;
}
dialog[open], [popover]:popover-open {
  opacity: 1; transform: none;
  @starting-style { opacity: 0; transform: scale(0.96); }
}
dialog::backdrop { opacity: 0; transition: opacity 200ms var(--ease-out), overlay 200ms allow-discrete, display 200ms allow-discrete; }
dialog[open]::backdrop { opacity: 1; @starting-style { opacity: 0; } }

/* 以上配方共用的降级：去掉位移和缩放，保留 200ms 淡入淡出 */
@media (prefers-reduced-motion: reduce) {
  .popover, .tooltip, .modal, .drawer, .toast, .item, dialog, [popover] {
    transform: none !important; animation: none;
    transition: opacity 200ms var(--ease-out);
  }
  .drawer[data-closed] { opacity: 0; }
}
```

抽屉配方针对用属性控制开合的组件（Vaul、Base UI）。项目用原生 `<dialog>` 做抽屉时，用上面的原生配方，把 `scale(0.96)` 换成 `translateY(100%)`、时长换成抽屉的取值。

- 成组进场的间隔取 30–80ms，可以逐项递减；播放期间内容照常可点。用户整天滚动经过的列表直接显示。
- 同一元素上只放一层进场动画。父子两层都淡入会叠成一段更慢、更灰的出现。
- 绑定滚动位置的动画（滚动驱动、视差）只用于说服和体验模式。`scroll-behavior: smooth` 只用于页内锚点跳转；由快捷键触发的滚动即时到位。
- 两个状态交叉淡入时出现“两个物体叠在一起”的观感，并且调缓动和时长都解决不了：过渡中加 `filter: blur(2px)` 和 `opacity: 0.7`，让眼睛把它读成一次变形。
- 玻璃浮层进退场时，模糊半径和缩放一起变化，读起来像一层材质到位。这一条只用于 SKILL.md 第 3 节允许用玻璃的浮层。
- 列表项进出同时改变透明度和高度时，两者的配合靠试，没有公式。

载入动画的范围：操作和阅读模式下，页面上本来就有的组件在首次渲染时直接显示；说服和体验模式的页面可以有一次编排好的载入。`craft-checklist.md` 第 6 节和 `anti-slop-and-craft.md` 第 3 节写的是同一条。

## 11. 多感官反馈

适用：有声音或触感反馈的产品（网页的 Vibration API、原生应用）。

- 因果：反馈在真正的因果时刻触发（开关翻转、元素吸附到位），性质与动作的物理感一致。
- 同帧：画面、声音、触感在同一帧发出。
- 有用：只留给有意义的时刻（成功、失败、提交、吸附）。到处都有反馈，用户就全部忽略。

## 12. 手感检查

代码里判断不了的手感，交付时写明并给出检查方法：

1. 把时长调到 2–5 倍，或在 Chrome DevTools 的 Animations 面板放慢到 10%。看颜色过渡是否平滑、缓动是否突然停住、`transform-origin` 是否正确、多个属性是否同步。
2. 在 Animations 面板逐帧看，找出配合属性之间的时间差。
3. 手势在真机上测：手机连 USB，用局域网 IP 打开开发服务器，iOS 用 Safari 的 Web Inspector，Android 用 `chrome://inspect`。
4. 隔天再看一遍。当天看不出的问题第二天能看出来。
5. 在 DevTools 的 Rendering 面板打开 `prefers-reduced-motion`，确认位移消失、状态反馈仍在。

## 交付说明

写完代码后用几行说明：

- 判断结果：频率档和目的；拒绝了哪部分动效、为什么。
- 取值：工具、属性、曲线、时长或弹簧参数。
- 待手感检查的项目和对应的检查方法（第 12 节）。

## 自查表

| 发现 | 改成 |
|---|---|
| `transition: all` | 逐项列出属性 |
| 进场用 `scale(0)` | `scale(0.95)` 加 `opacity: 0` |
| UI 元素用 `ease-in` | ease-out 曲线 |
| 有意设计的动画用内置 `ease-out` | `cubic-bezier(0.23, 1, 0.32, 1)`（toast 例外） |
| 键盘触发或一天 100 次以上的动作有动画 | 即时切换 |
| UI 时长超过 300ms（对话框、抽屉、面板、toast 除外） | 150–250ms |
| 挂在触发点上的弹层用 `transform-origin: center` | 触发点原点（对话框除外） |
| toast、开关、可中途关闭的对话框和抽屉用 `@keyframes` | `transition` |
| 动 `width`／`height`／`margin`／`padding`／`top`／`left` | `transform`／`opacity` |
| 父元素 CSS 变量驱动子元素位移 | 直接写元素的 `transform` |
| `:hover` 规则没有门控（形变记中，颜色记低） | `@media (hover: hover) and (pointer: fine)` |
| 位移动画缺 `prefers-reduced-motion` 处理 | 降级为淡入淡出 |
| 进场和退场时长相同（通用情形记低；按住确认类记中） | 退场短约 20%；按住类按下 2s、松开 200ms |
| 一组元素同时出现（偶尔看到的页面） | 30–80ms 交错 |
| 只按距离判断滑动关闭 | 距离或速度任一满足 |
| 拖到边界硬停 | 橡皮筋阻尼 |
