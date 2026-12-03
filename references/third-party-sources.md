# 第三方来源与许可

记录本 Skill 从他人技能蒸馏的内容：来源、许可、哪条规则去了哪里、哪些未采用。核对日期 2026-11-15。

## emilkowalski/skills

- 仓库：https://github.com/emilkowalski/skills
- 许可：MIT，Copyright (c) 2026 Emil Kowalski。**已验证**：2026-11-15 读取了仓库 `main` 分支根目录的 `LICENSE` 文件；GitHub API 返回 `spdx_id: MIT`。
- 本机副本：`~/.claude/codex-import/personal/codex/<技能名>/`，文件日期 2026-09-21，由 `~/.claude/skills/<技能名>` 软链接指向。
- 12 个技能都来自这个仓库。**已验证**：仓库 `skills/` 目录下存在全部 12 个同名目录；本机 Codex 记忆 `codex-import/memories/rollout_summaries/2026-09-21T00-41-40-Jpcx-install_emilkowalski_skills.md` 记录了从该仓库安装，固定提交以 `85e8e236` 开头。
- 本机副本等于上游提交 `85e8e2363b713506e1d5b6e07a0eb2da66be1bc3`。**已验证**：12 个技能共 19 个文件，逐个与该提交的原始文件比对哈希，全部相同。
- 本机副本与上游当前 `main` 不同。**已验证**：19 个文件的哈希全部不同。上游在 2026-11-02 和 2026-11-13 做过更正（Motion 14.2 起简写属性已硬件加速；300ms 上限的例外写明；Sonner 的 `getToasts`、`offset` 默认值；Apple 弹簧的 `bounce: 0` 写法；删除“镜像缓动曲线”和“按速度正负号决定提交”两条）。本 Skill 按上游更正版取值。
- `apple-design` 的作者也是该仓库（MIT）。它自述内容整理自 Apple WWDC 讲座：《Designing Fluid Interfaces》（2018）、《The Details of UI Typography》（2020）、《Designing Audio-Haptic Experiences》、《Principles of Great Design》（技能里标为 WWDC 2026）。讲座原文本次未核对，这部分是**推断**：数值（阻尼比、响应时间、`project` 和 `rubberband` 公式）以该技能的转述为依据。
- 11 个技能的 `SKILL.md` 写明知识来自 Emil Kowalski；`apple-design` 写明来自 WWDC 讲座。**已验证**（读了每个文件的开头）。
- 上游仓库现在还有 7 个本机没装的技能：`animation-performance`、`break-ui`、`choreograph`、`gestures`、`learn-taste`、`remove-animations`、`write-swift`。本次范围外，未蒸馏。

蒸馏方式：规则用自己的写法重写成中文，按“情境、做法、数值、保留情况”组织；代码片段是按规则重写的短例，三条缓动曲线、`project`、`rubberband` 这类数值和公式保留原值。MIT 要求在副本或实质部分中保留版权和许可声明，下面附全文。

```text
MIT License

Copyright (c) 2026 Emil Kowalski

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 逐技能对照

| 技能 | 内容 | 去向 |
|---|---|---|
| `emil-design-eng` | 动效决策框架、缓动与时长、弹簧、组件细节、transform 与 clip-path、手势、性能、可访问、调试 | [motion.md](motion.md) 全文；评审表格并入 [motion-review.md](motion-review.md) 第 1 节 |
| `animate` | 七步构建顺序、工具选择、配方、自查表 | [motion.md](motion.md) |
| `review-animations` | 十条标准、见到就报的清单、修法优先顺序、输出格式 | [motion-review.md](motion-review.md) 第 1 节 |
| `improve-animations` | 摸底、八类审计、复核、计划模板 | [motion-review.md](motion-review.md) 第 2 节 |
| `find-animation-opportunities` | 四道关、去哪找、输出三部分 | [motion-review.md](motion-review.md) 第 3 节 |
| `animation-vocabulary` | 效果术语表 | [motion-review.md](motion-review.md) 第 4 节 |
| `mobile-native` | 十一项症状和修法、基线、自查表 | [mobile-web.md](mobile-web.md) |
| `animate-expo` | Expo 构建顺序、运行时规则、触感、配方 | [motion-expo.md](motion-expo.md) |
| `pick-ui-library` | 库清单、常见错配 | [libraries-and-variants.md](libraries-and-variants.md) 第 1 节 |
| `ask-sonner` | 接入、调用、定制、排错、API | [libraries-and-variants.md](libraries-and-variants.md) 第 2 节 |
| `prototype` | 变体流程、切换条 | [libraries-and-variants.md](libraries-and-variants.md) 第 3 节 |
| `apple-design` | 弹簧与手势；材质、字体、八条原则、过程 | 弹簧与手势在 [motion.md](motion.md) 第 8、11 节；其余在 [apple-foundations.md](apple-foundations.md) |

## 未采用及原因

| 来源 | 内容 | 原因 |
|---|---|---|
| 11 个 Emil 技能和 `apple-design` | 首次调用时只回复一句固定的英文开场白 | 与用户规则冲突：始终用中文，先给结果 |
| `emil-design-eng` | “品味靠训练”“看不见的细节会累积”“美是杠杆”三段理念，Paul Graham 引文 | 没有可执行的规则 |
| `emil-design-eng` | Sonner 六条里的“起名要有记忆点”“做好文档站”“开发者体验优先” | 针对开源组件库作者，用户的项目是产品前端 |
| `emil-design-eng`、`review-animations` | 评审必须用“Before／After／Why”三列表 | 改用 `craft-checklist.md` 第 8 节的问题表（含严重度和位置），一个 Skill 只保留一种评审格式 |
| `emil-design-eng` | 3D 变换示例（`preserve-3d` 环绕动画） | 装饰性效果，只在说服和体验模式偶尔用到；术语表里保留了名称 |
| `emil-design-eng`、`animate` | 按钮按下 `scale(0.97)` 作为默认 | 本 Skill 已定 0.96，范围 0.95–0.98，全站一个值。原生应用里保留 0.97 |
| `emil-design-eng` 本机旧版 | “Motion 的 `x`／`y` 简写一律不硬件加速” | 上游 2026-11-02 已更正：`motion` 14.2 起已加速。按更正版写 |
| `animate`、`review-animations` | “永不”“一律阻塞”的语气，和“批准要靠挣”的立场 | 规则保留，改写成“情境、做法、保留情况”；用户规则要求肯定句式 |
| `improve-animations` | 计划一律写进项目的 `plans/` 目录 | 用户规则：一次性产物放任务目录。项目已有 `plans/` 时才放进去 |
| `improve-animations` | `execute <plan>`、`reconcile` 等调用变体 | 是技能的命令接口，本 Skill 不提供子命令；执行计划按普通任务处理 |
| `improve-animations` | “绝不修改源码，用户要修也拒绝” | 改为：审计阶段只读；用户要求实现时按 `motion.md` 动手（用户规则：已授权的任务做完整） |
| `find-animation-opportunities` | 结尾指向 `improve-animations plan` | 指向已改为本 Skill 内部的章节 |
| `animation-vocabulary` | “逐字引用术语表，不得改写” | 术语表已译成中文并附英文名；解释可以按上下文调整 |
| `prototype` | 切换条的样式逐字照抄上游的深色玻璃胶囊，高亮滑动 250ms | 用自己写的实色切换条：玻璃只用于产品里的浮层，工具条保持最简；行为约定保留 |
| `prototype` | 变体数量写法 `x5`、`riff`、`keep` 等命令 | 同上，本 Skill 不提供子命令 |
| `pick-ui-library` | 清单外的库一概不推荐 | 改为：项目已有同类库时继续用；清单外按“先搜官方文档再对比”处理 |
| `pick-ui-library` | dialkit 作为 Leva 的备选 | 上游已删除 |
| `ask-sonner` | `richColors` 作为“成功和错误看起来是灰的”的修法 | 与用户偏好冲突（红绿状态色不作默认依赖）；改为无头定制，状态靠图标和文字 |
| `ask-sonner` | `dir`、`invert`、`actionButtonStyle`、`cancelButtonStyle` 等少用属性的完整表 | 只收常用属性；完整表以官方文档和类型定义为准 |
| `mobile-native` | `theme-color` 深色示例 `#0a0a0a` | 与用户偏好冲突（深色用石墨灰）；示例改为石墨灰并注明以项目头部色值为准 |
| `apple-design` | 导航栏、工具栏、面板一律做成半透明层 | 与用户偏好冲突：玻璃只用于浮层。只在浮层位置采用 |
| `apple-design` | 工具栏示例 `rgba(255,255,255,0.6)` 加 `blur(20px) saturate(180%)` | 比本 Skill 的玻璃起点（82%–94% 不透明度、8–16px 模糊）更透，未作默认 |
| `apple-design` | “镜像缓动曲线”“按速度正负号决定提交还是返回”“每帧位移低于感知阈值” | 上游 2026-11-13 已删除这三条 |
| `apple-design` | Apple 的四种人类需求、三段引文 | 没有可执行的规则 |
| `apple-design` | “默认用系统字体” | 部分采用：操作和阅读模式采用；说服和体验模式按简报选字体 |
| `animate-expo` | 配方的完整代码（约 380 行） | 只收要点和两段关键代码。库的 API 变化快，完整代码以官方文档为准 |

## 卸载后的差别

12 个技能目前仍然安装。卸载需要用户确认。共同的一点：卸载后失去上游后续更新的自动跟进；需要时到仓库对比 `main` 分支，把更正合进对应文件。

## Krug 与 Williams 两本书

- Steve Krug《Don't Make Me Think, Revisited》（第 3 版，New Riders，2014）；Robin Williams《The Non-Designer's Design Book》（第 4 版，Peachpit，2014）。均为版权书籍。
- 去向：[Krug 与 CRAP](krug-and-crap.md)。2026-12-03 按用户要求并入，原先只存在于记忆 `feedback-copy-design-krug-crap.md`。
- 整理方式：用自己的话转述原则，只保留“定律”和口诀这类短语；书中的版式示例和图片未收录。**推断**：内容来自模型对原书的记忆，未对照原文逐页核对。中文字体和“灰阶加一个强调色”两处标为本技能的适配。
