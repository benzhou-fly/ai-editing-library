# 可拖帧的口播组件

打开 [四段预览](preview.html) 选取样段、播放、暂停或拖帧。[自检页](test.html) 可离线重跑。预览使用原创风景图，数字和帧号仅用于演示。复用 [动作代码](motion.js) 和 [样式](motion.css) 即可，无外部库、字体、照片或音效依赖。保留相对路径，在支持现代浏览器 DOM 的动画工程里加载这两个文件。实际素材、来源和音频仍由项目提供。

## 组件索引

按[镜头需求检索](../references/cue-sheet.md#组件检索)。下表 `m` 指 `TutorialMotion`，点击组件名看调用示例，在[预览页](preview.html)按按钮名选样段。各项共用上面的浏览器依赖，[已验范围](#验证边界)限离线测试，换宿主或素材须复测。

| 组件与调用 | 功能与适用场景 | 可调参数 | 所需素材或节点 | 预览按钮 | 验证状态与限制 |
| --- | --- | --- | --- | --- | --- |
| [连续计数](#调用约定) `m.counter` | 同一数值分段增减，强调最终数量 | `fps, from, steps`（起止帧、值、缓动） | 一个数字节点 | 相册初选 | 已验递减和回拖。只收整数，数值需有依据 |
| [逐字或分词输入](#调用约定) `m.typing` | 逐步显示输入内容，另排键音触点 | `fps, tokens, taps, sampleRate, origin, peak` | 文本节点与出字帧 | 相册初选 | 已验按键与出字分离。键音按事件表另配 |
| [单行字幕](#调用约定) `m.caption` | 口播按意群分屏，检查字数和宽度 | `cues, maxHan` | 可见节点、目标字体和已断句文本 | 相册初选 | 已验边界及超宽。读速与缺字另查 |
| [窗口交接](#同组窗口交接与双扇形卡) `m.handoff` | 同一操作中旧页后退、新页接入 | `at, fps` | 同舞台两个独立窗口 | 画面交接 | 已验交接与回拖。样图仅示运动，真实地址与页面另核 |
| [扇形卡](#同组窗口交接与双扇形卡) `m.fan` | 并排对照，清晰前卡背后依次展图 | `at, fps, side`、图片样式 `--tm-blur` | 每侧一张前卡、1～4 张后卡 | 展开双组卡片 | 已验展开与回拖。重复后卡不能代表新增成果 |
| [四层拆解](#从短片拆出四层) `m.breakdown` | 从短片抽出脚本、字幕、动效、节奏并回放 | `fps, cues, cuts, shots, text` | 专用容器、三张分镜图与标签 | 拆解短片 | 已验三镜切点与高亮。仅三镜，实拍同步由宿主管理 |

## 调用约定

每个动作初始化一次，向返回的绘制函数传入从零开始的整数帧号。动作、声音和字幕选用同一时基。子合成按本地时间采样时，将各输入帧号先减去同一个合成起帧。回拖时只重绘，不重复发声。画布按 1080 × 1920 设计，换尺寸整体等比缩放，再量实际素材。参数按样段调整。

```html
<link rel="stylesheet" href="motion.css">
<script src="motion.js"></script>
<div style="position:relative;width:1080px;height:1920px">
  <strong id="number"></strong><span id="prompt"></span><div id="subtitle"></div>
</div>
<script>
  const m = TutorialMotion, fps = 30;
  const count = m.counter(document.querySelector('#number'), {fps, from:24, steps:[
    {start:37,end:62,value:12}, {start:71,end:82,value:8,ease:'sine'},
    {start:92,end:110,value:4,ease:'linear'}
  ]});
  const type = m.typing(document.querySelector('#prompt'), {fps, tokens:[
    {frame:5,text:'选'}, {frame:9,text:'图'}
  ]});
  const caption = m.caption(document.querySelector('#subtitle'), {cues:[
    {start:0,end:37,text:'先看整组照片'}, {start:37,end:92,text:'逐步缩小范围'}
  ]});
  function render(frame) {
    type.seek(frame);
    caption(frame);
    return count(frame);
  }
  document.fonts.ready.then(() => render(37));
</script>
```

- **连续计数**。按口播设 `steps`，上一步终点自动成为下一步起点。返回当前整数，可同步驱动纸张、条形或相册数量。缓动支持 `smooth`、`sine`、`linear`。移植自单节点计数动效，数字字号 143 → 196 → 190 px，字重 810 → 900，终值前约 0.09 秒开始放大，落稳前上移 23 → 20 px。只传有依据的数值。
- **逐字或分词输入**。`type.events` 输出按键帧、秒、瞬态目标采样点 `localSample` 和音源起点 `firstSample`。默认每组出字一键。实际键帽动作较多时，另传 `taps:[3,5,7,9]`，按实测按键帧替代出字帧。可传 `sampleRate`（默认 48000）、音轨起帧 `origin`（默认 0）、裁好音源的瞬态采样偏移 `peak`（默认 0）。先对齐帧，再减去偏移，负起点会报错。按表在独立轨上放已获准使用的声音，核对实际输出首个可见帧与瞬态。模块不采集或播放音频。
- **单行字幕**。区间左闭右开，空隙自动隐藏。只接收已语义断句的纯文本，按汉字数（`maxHan` 默认 13）、换行和时间重叠检查，超限报错，保留原文。加载目标字体后挂载到可见画布，逐条调用起帧再查像素溢出。复用 49 px、字重 710、行高 1.22、最大宽 914 px、底距 280 px 的样式，仍要复核字形缺失、英文长词、人物及安全区遮挡。

## 同组窗口交接与双扇形卡

```js
const swap = m.handoff(oldWindow, newWindow, {at:55, fps});
const fanA = m.fan(leftPanel, {at:15, fps, side:'left'});
const fanB = m.fan(rightPanel, {at:15, fps, side:'right'});
// 各自所在镜头每帧调用 swap(frame) 或同时调用 fanA(frame)、fanB(frame)
```

- **交接**。同组两个 `.tm-window` 分别放入同一 `.tm-stage`，设好舞台的 top。窗口本地宽 908 px，外层在 1080 画布等比铺满。每个真实页面独立携带 `.tm-toolbar`，里面的 `.tm-address` 按顺序放站标 img 和地址 span，正文紧接工具栏放 `.tm-capture` 原图。核对站点与页面实际对应，去除私密参数。没有真实网页时直接放主体，预览只演示两张图的运动。先将旧窗口后退，再于 0.02 秒引入新窗口，透视 1320 px，0.46 秒落稳。此效果限同组内对象交接，整页切换仍按主规则计数。
- **扇形卡**。两个 `.tm-panel` 各自设置位置。容器内按从远到近顺序放 1～4 个 `.tm-back`，每个后卡内放一张竖图，再放清晰的 `.tm-front`。每层错峰 92 ms，左右镜像位移 50 px、下移 10 px、旋转 3.7°。前卡用原视频或清晰帧。已模糊的后卡设 `--tm-blur:0px`，未处理素材的 8 px 是预览起点，按画面调。禁止用重复卡片冒充真实新增成果。

## 从短片拆出四层

```js
const split = m.breakdown(container, {
  fps, cues:{script:22, caption:41, effects:54, rhythm:73},
  cuts:[89,107,119,143], text:'山里的傍晚',
  shots:[{image:first,label:'日落'},{image:second,label:'薄雾'},{image:third,label:'夜幕'}]
});
const activeShot = split(113); // 从 0 开始，此处为 1
```

设置专用空容器 top，传入三个已加载的可信分镜图节点及短标签。也可在初始化前放入一个由宿主管理的静音 video 直接子节点，组件将它移入左侧画框。宿主负责真实视频的取帧、同步和静音。没有视频时按切点用分镜图回放，不能据此声称已验证实拍。

四项触发帧依次取自口播。分镜从片内错开 104 ms 飞出，各用 0.43 秒。字幕和波形沿用片内对象，转移各 0.45 秒。波形只表达动效，不代表测得的声音。节奏条 0.48 秒展开。三镜回放提供四个严格递增的边界，前面三个为各镜首帧，末个为结束边界。等宽缩略图内按各段帧数推算播放头，切点同步换画面与高亮。新片须重测四个边界、每行字宽、遮挡和可读停留。

## 单行字幕批检

在技能根目录用 Python 3 标准库运行 [SRT 检查](../scripts/check_captions.py)。只读 UTF-8 文件。按本片替换参数，纯拆分时才加基线。

```sh
python3 scripts/check_captions.py 断句后.srt --fps 30 --frames 3600
python3 scripts/check_captions.py 断句后.srt --fps 30000/1001 --baseline 断句前.srt
```

两个入口统一按 Unicode 17.0 已分配码位计数，含 CJK 统一表意文字及 A–J 扩展、兼容表意文字、〇和苏州码子（U+3021–3029、U+3038–303A）。々、〻、部首符号、标点、字形选择符及保留位不计汉字，仍需检查实际显示宽度。用 `python3 -B scripts/test_check_captions.py` 和[浏览器自检](test.html)复测边界。

逐条查空字幕、换行、汉字数、倒序、非正时长、毫秒及取整后的帧重叠、零帧。可选 `--frames` 检查成片边界，`--max-han` 指定约定字数。时码取最近帧，半帧向上。基线比较全文（NFC、忽略空白）和有字幕区间的并集，保留标点差异。已授权改名也会触发差异，应单列核实。报告为 JSON，退出码 0 通过、1 校验问题、2 输入或参数错误。脚本无法判断语义断句、词内切分、同一覆盖范围内的字幕错拍、字形和实际显示宽度，仍按[检查清单](../references/checklist.md)复看成片。

## 验证边界

2026-12-17 在 Chrome 159 离线运行 403 项断言，逐帧采样四个预览共 600 帧。检查了计数与交接在 25、30、60 fps 下的边界、回拖、字幕超宽、按键与出字分离、双扇形及三镜非等时回放。另在桌面和窄屏视口抽查构图。与实际逐字事件表对照，音源起点和目标瞬态采样点均一致。Python 3.9 检查真实拆分前后及改字版 SRT 和 16 组正反例，验证换行、超字、时序、零帧、文案和覆盖差异可被发现。两端的固定码段对照本地 Unicode 17.0 逐码位检查，未发现差异。此处验证限浏览器组件与字幕文件。新素材、真实视频同步、音频混合、字体、宿主导入和最终导出须按项目复测。
