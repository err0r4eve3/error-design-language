# Expo 与 React Native 动效

来源：`emilkowalski/skills` 的 `animate-expo`（MIT，Copyright (c) 2026 Emil Kowalski），按上游 2026-11-13 版取值。许可和对照见 [第三方来源与许可](third-party-sources.md)。本文用自己的写法重写。

适用：在 Expo 或 React Native 应用里做动效、手势、面板、转场、按下反馈、触感，或排查真机上卡顿的动效。网页动效见 [动效构建](motion.md)。

库的版本前提：Reanimated 4（需要 New Architecture）、`react-native-worklets`、Gesture Handler、Expo Router。这些库的 API 变化快，动手前用 `npx expo install` 装与 SDK 匹配的版本，并对照官方文档确认 API 名称。

移动端与网页的三点区别：

1. 没有 hover。网页上放在 hover 里的提示，改用按下、位置表达，或直接去掉。
2. 有两个运行时：跑 React 和业务逻辑的 RN 运行时，和每帧执行 worklet 的 UI 运行时。动效一旦碰到 RN 运行时，应用忙的时候就卡。
3. 手指就在元素上。可中断和速度衔接是基线。

## 1. 先定是否要动

| 情境 | 做法 |
|---|---|
| 一天 100 次以上：切换标签、键盘开合、滚动、设置里的开关 | 用平台默认，或零动画 |
| 一天几十次：按下反馈、列表导航、选中一行 | 只留几乎察觉不到的变化，150ms 以内 |
| 偶尔：面板、对话框、toast、引导步骤 | 标准动效 |
| 少见或首次：成功状态、空状态插画、庆祝 | 可以加有性格的动效 |

标签之间直接切换：`animation: 'none'`。标签是并列关系，滑动会暗示一个实际没有的层级。

## 2. 说出目的

与 `motion.md` 第 2 步相同：反馈、空间一致、状态指示、避免突变、讲解、愉悦（只用于少见的时刻）。说不出就保持即时切换。

## 3. 选工具

从上往下，第一个够用的就停。

| 需要 | 工具 |
|---|---|
| 由状态驱动、没有手势的变化：按下、开关、颜色 | Reanimated 的 CSS transition（样式里写 `transitionProperty`） |
| 循环、多段、挂载时自动播放 | Reanimated 的 CSS animation（`animationName`） |
| 元素挂载、卸载，或列表重排 | 布局动画：`entering`／`exiting`／`itemLayoutAnimation` |
| 手指碰的东西，或由滚动推导的值 | `useSharedValue` 加 `Gesture` 加 `useAnimatedStyle` |
| 页面到页面 | Expo Router 原生栈的选项 |
| 作为独立页面的底部面板 | `presentation: 'formSheet'` |
| 标签栏 | `NativeTabs`（`expo-router/unstable-native-tabs`） |
| 上下文菜单、长按预览（iOS） | `Link.Menu`／`Link.Preview` |
| 折叠成大标题的头部（iOS） | 原生栈的 `headerLargeTitleEnabled` |
| 下拉刷新 | `RefreshControl` |
| 滑动露出操作按钮的列表行 | Gesture Handler 的 `ReanimatedSwipeable` |
| 跟随键盘的界面 | `react-native-keyboard-controller` |
| 矢量插画、庆祝动画、空状态 | Lottie（只用于插画，UI 状态用上面的工具） |
| 超大的动画场景、自由绘制 | `@shopify/react-native-skia` |

- 平台已经提供的转场、面板、标签栏、菜单用平台的。原生实现带着返回手势，并与设备上的其他应用一致。
- 值连续变化或可中断时才用 shared value。按下缩放用 CSS transition；拖拽用 shared value。
- 灰阶结构加一个强调色、玻璃只用于浮层这两条用户偏好在原生应用里同样适用；平台原生组件（系统面板、系统标签栏）自带的材质保持原样。

## 4. 选属性

| 情境 | 做法 | 保留情况 |
|---|---|---|
| 任何动画 | 只动 `transform` 和 `opacity` | 例外：绝对定位且没有子元素的元素（标签指示条、进度条填充）可以动 `width`，这样圆角保持正确 |
| 进场 | 从 `scale(0.95)` 加 `opacity: 0` 开始，范围 0.9–0.97 | — |
| `transform` 数组 | 顺序有影响。平移放在缩放前面：`[{ translateY }, { scale }]` | 需要缩放一并作用于平移量时才反过来 |
| Android 阴影 | 预先做好带阴影的图层，动它的透明度 | 动 `elevation` 会每帧重绘阴影 |
| `BlurView` | 用静态的 `BlurView`，动它的透明度 | 动模糊强度在 Android 上每帧重绘 |
| 位移量 | 可以用百分比：`translateY('100%')` 等于元素自身高度 | — |
| 折叠头部 | 容器固定高度，内部内容做位移，`overflow: 'hidden'` 裁切 | 动头部高度会让头部和下方全部内容每帧重新布局 |
| 目标高度 | 用 `onLayout` 测量，或改用位移 | 系统字号放大后，写死的高度是错的 |

## 5. 弹簧还是定时

手指在拖、甩或松开时用弹簧。按下反馈是离散的状态切换，用定时。其余也用定时。

弹簧用 Reanimated 的时长加阻尼比写法：

| 情境 | 参数 |
|---|---|
| 默认落位，无回弹 | `{ duration: 400, dampingRatio: 1 }` |
| 拖拽后回位或重新定位 | `{ duration: 400, dampingRatio: 0.8, velocity }` |
| 面板、抽屉 | `{ duration: 300, dampingRatio: 0.8, velocity }` |
| 不能越过硬边界（如面板关闭到屏幕底） | 加 `overshootClamping: true` |

回弹只用在手势带了动量的地方。

定时的缓动：

```js
import { Easing } from 'react-native-reanimated';

const EASE_OUT = Easing.bezier(0.23, 1, 0.32, 1);      // 进场、退场
const EASE_IN_OUT = Easing.bezier(0.77, 0, 0.175, 1);  // 屏幕内移动
const EASE_SHEET = Easing.bezier(0.32, 0.72, 0, 1);    // iOS 面板曲线
```

匀速运动（进度、跑马灯）用 `linear`。UI 元素上的 `Easing.in(...)` 一律换成 `EASE_OUT`。

| 元素 | 时长 |
|---|---|
| 按下反馈 | 100–150ms |
| 开关、标签、小的状态变化 | 150–200ms |
| 面板、对话框、抽屉 | 弹簧，感知约 300ms |
| 页面转场 | 平台默认值，保持原样 |
| toast | 进 300ms，出 250ms（比进场快约 20%） |

应用内的 UI 动效上限见 [动效构建](motion.md) 第 5 节（ui_lint U10 只检查网页源码）；原生 toast 也在 300ms 以内。

## 6. 留在 UI 运行时

| 情境 | 做法 | 原因 |
|---|---|---|
| 手势或滚动回调里要更新界面 | 写 shared value，由 `useAnimatedStyle` 读取 | 在回调里 `setState` 等于每帧一次 React 渲染 |
| 需要回到 RN 运行时（调业务函数、触感） | 用 `react-native-worklets` 的 `scheduleOnRN(fn, ...args)`，放在 `onEnd` 里，或放在越过阈值时触发的 `useAnimatedReaction` 里 | 放在 `onUpdate` 里每秒会调用 60–120 次。`runOnJS` 在 Reanimated 4 已弃用 |
| 读写 shared value | 只在 worklet、事件处理、effect 里，用 `.get()`／`.set()` | 渲染期间读到的是不会更新的快照；React Compiler 看不穿 `.value` |
| worklet 里调用的函数 | 函数体第一行写 `'worklet'` | 缺了会在真机上运行时报错 |
| 手势对象 | 用 `useMemo` 包住（Gesture Handler v2 的 `Gesture.Pan()` 写法） | 每次渲染重建会打断进行中的拖拽。v3 的 hook 写法自行管理，无需 `useMemo` |
| 手势驱动的动画 | 用 Reanimated | RN 自带的 `Animated` 无法在 UI 线程上跑阈值判断和松手弹簧 |
| 拖拽 | 用 Gesture Handler 的 `Gesture.Pan()` | `PanResponder` 跑在 JS 线程 |

越过阈值时只触发一次：

```jsx
useAnimatedReaction(
  () => pullDistance.get() > REFRESH_THRESHOLD,
  (isArmed, wasArmed) => {
    if (isArmed !== wasArmed) {
      scheduleOnRN(Haptics.impactAsync, Haptics.ImpactFeedbackStyle.Light);
    }
  }
);
```

## 7. 按下

- 按下时给反馈，松开时提交。
- 可按元素：`scale: 0.97`，120ms，`Pressable` 加 CSS transition。这里 `setState` 可以用，因为一次按压只触发两次。原生应用里沿用上游的 0.97；网页按本 Skill 的 0.96。
- 触控目标按 [工艺审计清单](craft-checklist.md) 第 1 节取值，Expo 里单位是 pt（Android 48dp）。视觉更小时加 `hitSlop`，视觉尺寸保持不变。
- 加 `pressRetentionOffset`，手指偏移几像素时按压仍然成立。
- Android 水波纹只用在 Material 风格的应用里。自定义设计的应用两个平台用同一种缩放。

```jsx
const styles = StyleSheet.create({
  box: {
    transform: [{ scale: 1 }],
    transitionProperty: 'transform',
    transitionDuration: '120ms',
    transitionTimingFunction: 'cubic-bezier(0.23, 1, 0.32, 1)',
  },
  pressed: { transform: [{ scale: 0.97 }] },
});
// <Pressable onPressIn onPressOut hitSlop={12} pressRetentionOffset={16}>
```

## 8. 触感

| 时刻 | 调用 |
|---|---|
| 数值跳过一格：选择器、滑块刻度、分段控件 | `Haptics.selectionAsync()` |
| 吸附到位、面板停靠位卡住、拖拽提交 | `Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light)` |
| 重物落下、破坏性操作执行 | `Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium)` |
| 操作成功或失败 | `Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success)` 或 `.Error` |

- 与画面同一帧，在因果时刻触发（停靠位卡住的那一刻）。
- 一个语义事件一次：一格、一次吸附、一次提交。滚动、每帧、非用户引起的进场动画保持无触感。
- 画面反馈必须单独成立。很多用户关了触感，多数 Android 硬件也没有。
- 在 worklet 里触发时用 `scheduleOnRN(Haptics.selectionAsync)`。

## 9. 减少动态效果

```jsx
import { useReducedMotion, ReduceMotion, withSpring } from 'react-native-reanimated';

const reduced = useReducedMotion();
withSpring(0, { duration: 300, dampingRatio: 0.8, reduceMotion: ReduceMotion.System });
```

保留解释状态变化的透明度和颜色变化，去掉位移、缩放、视差和回弹。页面转场改为 `animation: 'fade'`。这一段随动效一起交付。

## 10. 手势配方要点

两个通用 worklet 与 `motion.md` 第 8 节的 `project` 和 `rubberband` 相同，函数体第一行加 `'worklet'`。

**可拖拽关闭的底部面板**（面板是独立页面时改用 `formSheet`）

```jsx
const pan = useMemo(() => Gesture.Pan()
  .activeOffsetY([-10, 10])
  .onStart(() => { cancelAnimation(translateY); context.set(translateY.get()); })
  .onUpdate((e) => {
    const next = context.get() + e.translationY;
    translateY.set(next >= 0 ? next : rubberband(next, HEIGHT));
  })
  .onEnd((e) => {
    const projected = translateY.get() + project(e.velocityY);
    if (projected > HEIGHT * 0.4) {
      translateY.set(withSpring(HEIGHT, {
        duration: 300, dampingRatio: 1, velocity: e.velocityY, overshootClamping: true,
      }, (finished) => { if (finished) scheduleOnRN(onClose); }));
    } else {
      translateY.set(withSpring(0, { duration: 300, dampingRatio: 0.8, velocity: e.velocityY }));
      scheduleOnRN(Haptics.impactAsync, Haptics.ImpactFeedbackStyle.Light);
    }
  }), [onClose]);
```

四个细节：

1. `onStart` 先 `cancelAnimation`，再记下当前值，抓住运动中的面板时从当前位置继续。
2. 由推算落点决定去留，快速的短甩也能关闭。
3. 松手速度传给弹簧。
4. 关闭时 `overshootClamping`，面板停在屏幕底边。

遮罩的透明度从同一个值用 `interpolate(..., Extrapolation.CLAMP)` 推导。

**滑动删除一行**：`activeOffsetX([-10, 10])` 声明方向，让纵向滚动照常工作；`onStart` 先 `cancelAnimation`；用推算落点判断是否提交；删除后的空位由列表的 `itemLayoutAnimation={LinearTransition.duration(200)}` 收拢，构建器放在模块作用域。

**滚动折叠头部**：`useAnimatedScrollHandler` 写入 `scrollY`；标题的透明度和位移用 `interpolate(scrollY.get(), [0, 60], …, Extrapolation.CLAMP)`。`CLAMP` 必写，否则继续滚动会把标题推出容器。

**列表进场**：`FadeInDown.duration(250).delay(index * 40)`，在行组件里用 `useMemo` 生成。间隔 30–80ms。虚拟化列表（`FlatList`、`FlashList`）的行上不加 `entering`：行会被回收，滚回视野时动画重播。改为列表容器整体进场一次，或只用 `itemLayoutAnimation` 处理重排。

**跟随键盘**：根布局加 `KeyboardProvider`，用 `useReanimatedKeyboardAnimation()` 的 `height` 驱动位移。键盘走的是系统私有曲线，用 `Keyboard.addListener` 加定时动画总会超前或落后。

**标签指示条**：用 `onLayout` 测一次每个标签的位置，再用 `withTiming(…, { duration: 250, easing: EASE_IN_OUT })` 动 `translateX` 和 `width`。触感在按下时触发。

**页面转场**

| 导航 | 选项 |
|---|---|
| 进入更深一层 | `animation: 'default'` |
| 可以中途放弃的独立任务 | `presentation: 'modal'` |
| 短暂打断：选择器、筛选、分享 | `presentation: 'formSheet'` 加停靠位 |
| 标签之间 | `animation: 'none'` |
| 减少动态效果 | `animation: 'fade'` |

自定义了 `animation` 时同时设 `animationMatchesGesture: true`，iOS 的返回手势会按同一个转场反向播放。`formSheet` 在两个平台的差异：Android 最多三个停靠位；`sheetGrabberVisible` 只在 iOS 生效；Android 的 form sheet 内不能放原生头部和嵌套栈；`fitToContents` 需要内容有明确尺寸。

**toast**：`FadeInDown.duration(300).easing(EASE_OUT)` 进，`FadeOutDown.duration(250).easing(EASE_OUT)` 出，进出同一条边；位置加安全区：`bottom: insets.bottom + 16`。

## 11. 环境检查

动效不跑时先查：

- 用 `npx expo install react-native-reanimated react-native-worklets` 安装。Expo 项目里 `babel-preset-expo` 自动配置 worklets 的 Babel 插件；裸 RN 项目手动加，并放在插件列表最后。缺插件时运行时报 `Failed to create a worklet`。
- `GestureHandlerRootView` 包住整个应用，否则手势无反应也不报错。
- Reanimated 4 需要 New Architecture。
- ProMotion 屏幕上要到 120fps，需要 `Info.plist` 里的 `CADisableMinimumFrameDurationOnPhone`。新的 Expo SDK 默认已设，确认一下：`{ "expo": { "ios": { "infoPlist": { "CADisableMinimumFrameDurationOnPhone": true } } } }`。120fps 下每帧预算是 8ms。

## 12. 验证与交付

手感在 release 构建、所支持的最慢设备上判断。Expo Go、模拟器和开发构建的 JS 线程表现与正式环境不同，只能算“未在真机验证”。

交付时说明：

- 判断结果：频率档和目的；拒绝了哪部分、为什么。
- 取值：工具、属性、弹簧或曲线加时长、跑在哪个运行时。
- 需要在真机上试的动作：甩一下、中途打断、反向拖、在最慢的 Android 上跑。

## 自查表

| 发现 | 改成 |
|---|---|
| `PanResponder` | `Gesture.Pan()` |
| 手势或滚动回调里 `setState` | shared value 加 `useAnimatedStyle` |
| `runOnJS` | `scheduleOnRN` |
| 每帧 `scheduleOnRN` | `onEnd`，或阈值处的 `useAnimatedReaction` |
| 渲染期间读写 shared value | 在 worklet、处理函数、effect 里 `.get()`／`.set()` |
| 手指碰的东西用 RN 自带 `Animated` | Reanimated |
| 动 `height`／`width`／`margin`／`flex`／`top` | `transform` 加 `opacity`（绝对定位且无子元素的除外） |
| 动 `BlurView` 强度或 Android `elevation` | 静态图层做透明度过渡 |
| 虚拟化列表的行上加 `entering` | 容器进场，或 `itemLayoutAnimation` |
| 用 JS 重写页面转场 | 原生栈的 `animation` |
| 标签之间滑动 | `animation: 'none'` |
| UI 元素上的 `Easing.in(...)` | `Easing.bezier(0.23, 1, 0.32, 1)` |
| 进场用 `scale(0)` | `scale(0.95)` 加 `opacity: 0` |
| 只按距离判断关闭 | 用推算落点：速度或距离任一满足 |
| 边界硬停 | 橡皮筋阻尼 |
| 每帧触感，或只有触感 | 每个语义事件一次，并配画面反馈 |
| 在 Expo Go 或模拟器里判断手感 | release 构建，最慢的支持设备 |
