# 单集制作和验收

从技能根目录运行以下示例。用独立工作区保存媒体、版次记录、参数和服务回执。示例取自 30 fps 竖屏项目，替换为本集实测值。Python 脚本不会登录第三方服务或提交付费任务。

## 锁片和分工

1. 先运行 `mkdir -p work`。确认来源作品号、源 SHA-256、入出帧、有效时长、帧率、色彩矩阵、各层文字位置及当集指定项。需要配音时按下节建立工单，随选定技能交给执行机。
2. 有双机设置时，优先通过 Mac mini 上的 Codex 在 Mini 本机操作 HitPaw。不要在 MacBook 打开屏幕共享。先核查原片、Mini 上的现有作业和回执，防止并发重复提交。不得把用户的本机授权、密钥、音色 ID 或设备标识写入版本库。
3. 实测源时间戳。不要用假定帧率给变帧率片强制编号。下面的区域脚本仅用于已锁定、逐帧对齐的 CFR、8 位 YUV420P 底片。保留有效动作和单听确认干净的真实厨房声，避免把片头静帧误判为第一段动作。审片记录任何剪点。

## 逐镜删减与复查

1. 原片先按镜头看画面和原声、原字幕，记录零起点帧号或时间码。整段删掉人脸、露头、人物主体入镜、正面讲解、试吃或举物挡脸的镜头，留意转场、边角、倒影及一闪而过的插帧。保留只看到手、前臂或少量围裙的正常操作。
2. 独立检查广告。删除商品特写展示、手持包装推介、品牌植入、购物链接或二维码、价格促销、求关注点赞等推广段及相应话术。实际倒料中包装自然入镜、没有推销的操作保留，不裁切、不放大、不用遮挡代替删镜头。旁白、字幕、封面、简介同步去掉推销内容。
3. 在提交 HitPaw、合成旁白前，先逐镜看粗剪并检查每个剪点两侧，确认整道成品先入画，实操和收尾完整。返修复用干净底片时同步剪现场声，重新排旁白、音乐和字幕。检查转场及片尾，防止把原先删掉的人物、广告作为预告重新插入。
4. 粗剪和最终 MP4 分别逐帧扫描人脸，并逐镜看画面、核对转写与字幕。macOS 可用下列命令，替换输入文件和输出名执行两次。核对解码帧数和扫描帧数一致，人工复核每个标记及切点相邻帧。检测无标记仍须查看人物主体和广告。验收报告列明删去的时间段、复核结果和实际片长。漏掉任何一段都要修正后复验。

```bash
set -eo pipefail
swiftc -O scripts/scan_faces.swift -o work/scan_faces
ffmpeg -nostdin -v error -xerror -i work/locked.mp4 -map 0:v:0 -vf 'scale=270:480:flags=area,format=gray' -fps_mode passthrough -f rawvideo - | work/scan_faces > work/rough-faces.txt
```

## 开场选镜与验收

1. 通看原片，尤其看出锅、装盘和片尾。从整盘、整碗或整锅成品端出、摆上桌的实拍镜头里选最清楚的一镜（money shot）。从成品已入画、还能看清端放动作的位置起剪，保留落稳的瞬间。记录原片入出帧或时间码。
2. 这段放在成片第零帧，挑战首句随画面开始。想展示松软、酥脆或拉丝，再接与台词对应的细节。不要把静态封面、备料、掰开或试吃放到端菜之前。原片没拍端菜时，改用最清楚的完整成品动态镜头，并在验收报告说明选用依据。
3. 从原时间线移用镜头，避免为了开场重复回放或延长预告。保留成品收尾，现场声跟镜头移动。换声、镜像、片长和菜品都不改变选镜顺序。只改文案、封面等局部返修时保留已确认的剪辑。
4. 粗剪时看第一帧并播放第一镜，确认先看见整道成品、再看细节。复核挑战首句和一句短评后直接进入实操。交付前从最终 MP4 再看一次这两个切点，记录第一镜内容和开始做菜的时间。

## 选声和工单

1. 当集明确点名配音人，直接运行 `python scripts/episode.py --voice wayne > work/episode.json` 或把 `wayne` 换成 `sherry`。仅换声时保留原工单的镜像、音乐及其他参数。配音人优先于手部观感。
2. 未指定声音时，助手执行 `python scripts/hand_review.py work/source.mp4 work/hands.jpg`，打开九宫格查看。不把选声交给用户。比较不同做菜阶段的手部近景，优先持续备料和烹饪的主厨，排除试吃者、帮手和无关插镜。如果有遮挡或画面太小，按输出时间附近的动作补看原片。只按外观做配音选角，不把推测写进菜谱或发布文案。
3. 依据看到的画面运行下表中相应的一条命令。只有明确要求镜像才加 `--mirror`。本次任务已指定配音时直接沿用第 1 步。

| 看片结果 | 工单命令 |
|---|---|
| 女手 | `python scripts/episode.py --hands female > work/episode.json` |
| 男手 | `python scripts/episode.py --hands male > work/episode.json` |
| 手部始终不可见、戴手套难判断或多人交替且主厨不明确 | `python scripts/episode.py --hands unclear > work/episode.json`，沿用 Sherry |

未提供 `--voice` 或 `--hands` 时，工单为 `review_required`。先取得并检查素材，确定配音人后再写旁白、合成和验收。交接和返修时沿用已确认的工单。九宫格留在工作区，交付目录和公开仓库不收录。

## 移动水印和中文字幕

- 只处理有权编辑的素材。查首、中、末帧和各转场，区分叠加文字、实物印刷、透明水印、底框及第二块配料字幕。
- **动态水印只用 HitPaw Watermark Remover**。按原片判断，移动、跳位、渐隐渐现的文字、账号名、图标都适用。追踪稳定后也保持这个选择。提交前确认侧栏选中 Watermark Remover，紧框整个水印且覆盖运动边缘。不可选 Text Remover 或失败后自行切换模式。
- 普通硬字幕单独判断。仅文字、阴影和描边优先用 Text Remover。有底条时优先用 Watermark Remover，紧框完整底条。若任务同时要求两类叠字且需不同工具，分开建立选区，按原始帧号对齐。不同对象分别按授权处理，同一对象不重复付费。
- 在原方向建立逐帧坐标。选几处清晰水印作为锚点，用高通灰度模板在预测点附近搜索，叠加轨迹预览。跳变、遮挡、淡入淡出、末尾停帧须回看原帧重新定位，不能盲目外推。位置跳变处重建锚点。确保不漏最后几帧。字幕测量包含描边和阴影，记录实际出现区间。
- 可直接在原画面作业。若两个区域相隔很远且适合同一工具，可用下述方式逐帧原尺寸拼接，减少无关像素。检查抽帧与本地运动预览。核对实际报价、余额和当前授权，只对获准任务提交一次，保存回执。没有付费授权时先报实际费用。不要拆单、默认提交付费样片、重复提交、自动充值或自动串跑两种模式。中断后先找回已有输出。

### 可选的原像素拼接与回贴

`regions.py` 使用逐帧 JSONL 地图。帧号从 0 开始，每帧一行。示例一行包含跟踪水印和固定字幕两项。x、y 为原片左上角，w、h 为原像素尺寸，u、v 为拼接图左上角。全部坐标和尺寸向外取偶数，两个拼接槽不能重叠。无文字时 regions 可为空数组。拼接不需要 mask，回贴时提供与各自裁片同大小的灰度 PNG，路径相对地图。黑色保留原像素，白色替换，灰色羽化。

```json
{"frame":0,"regions":[{"x":570,"y":860,"w":300,"h":180,"u":760,"v":0,"mask":"m/w0.png"},{"x":160,"y":248,"w":740,"h":352,"u":0,"v":0,"mask":"m/s0.png"}]}
```

以下示例假设源片为 BT.709 限幅、1080×1920、30 fps，处理条为 1080×352。先检查工作盘空间。所有中间文件留在 work，原音频单独保留。

```bash
set -euo pipefail
decode() {
  ffmpeg -nostdin -v error -xerror -i "$1" -map 0:v:0 -fps_mode passthrough -pix_fmt yuv420p -f rawvideo -
}
encode() {
  ffmpeg -nostdin -v error -f rawvideo -s "$1" -framerate 30 -pix_fmt yuv420p \
    -color_range tv -colorspace bt709 -color_trc bt709 -color_primaries bt709 -i - \
    -vf "$2" -c:v libx264 -qp 0 -preset ultrafast -color_range tv -colorspace bt709 \
    -color_trc bt709 -color_primaries bt709 -n "$3"
}
decode work/locked.mp4 | python scripts/regions.py work/map.jsonl | encode 1080x352 null work/packed.mp4
```

取回 HitPaw 结果后核查尺寸、时间戳、帧序、帧数及是否存在首尾重复。对照原片使用实际字形、描边和局部差异生成蒙版，排除背景运动及压缩噪声。回贴按地图顺序执行。返回区域若有残笔，先核对原帧、HitPaw 返回帧和回贴蒙版，调整回贴范围并复核。去字幕只用 HitPaw，不擅自改用其他修复工具或重复提交。不允许用整条模糊遮挡。以下从原方向重建，镜像选择仅在这一步应用一次。

```bash
decode work/returned.mp4 > work/returned.yuv
orientation=$(python -c 'import json; print(json.load(open("work/episode.json"))["clean_plate_filter"])')
decode work/locked.mp4 | python scripts/regions.py work/map.jsonl --restore work/returned.yuv | encode 1080x1920 "$orientation" work/plate.mp4
```

回贴前后逐帧比对修复区外的样本，镜像时先反向对齐。重点检查手、锅沿、擀面杖经过遮罩时的纹理、抖动、接缝和拖影。仅极短且修复会损伤运动的残留可记录时间和帧号交给用户，持续残字要返修。

## 固定配乐

本技能的所有新菜谱都用 **Sunday Kitchen**。无论选 Sherry 或 Wayne，工单的 `music` 默认指向 `~/Music/Wayne Cooking/Sunday Kitchen.mp3`。只有用户指定换曲或无配乐时才给工单加 `--music "路径"` 或 `--no-music`，此时跳过下方默认脚本。返修旧集只改指定范围。

从锁片读取实际时长。下方单轨命令仅用于试听。正式混音会自动从同一母带制备一次，不把试听轨再次叠入。脚本核对 SHA-256，保持 108 BPM 原速。短片截取并淡出，长片按两小节或四小节乐句扩展主体，接点做 57 毫秒交叉淡化，避免循环尾部余音。按实际片长，输出 48 kHz 立体声浮点 WAV。母带缺失或校验失败时优先取回另一台制作机的同一文件，不改用其他系列音乐或重新生成。

```bash
seconds=$(ffprobe -v error -select_streams v:0 -show_entries stream=duration -of csv=p=0 work/locked.mp4)
python scripts/prepare_music.py "$seconds" work/music.wav
```

输出是降低 16.6 dB 的独立音乐轨。按旁白和厨房声调整相对音量，轻声配料、酥脆声和结尾两句话要清楚。长片复听乐句衔接处和片尾，报告里记录曲名和任何当集改动。

## 混音和旁白间隔

1. 在 `work/narration-plan.json` 写入各条原速独立录音的实际落点，例如 `[{"id":"01","start":0,"file":"tts/01.mp3"},{"id":"02","start":2.85,"file":"tts/02.mp3"}]`。正式工单含完整开场、步骤和两条独立结尾。只放干净的说话声。检查每条首尾、旁白内部及转场是否有长停顿。平均约半秒作参考，保留自然换气。按波形量上一段末音到下一段起音，超过 1 秒逐项修正。先移动整句，删重复动作，必要时补符合实拍的短句。不要掐词、加速，或用延长字幕掩盖静音。修改后重测片长并同步剪辑、旁白、配料、字幕和音乐。工单和时间线必须是同一版。
2. 先听原片、单独的分离结果及每个拟保留的动作声，覆盖剪点两侧。分离人声不会自动去配乐。禁止把 Instrumental、no_vocals 或改名的整条原声带入。听到旋律、节拍、歌声、说话声或明显失真，放弃污染片段。保留干净同期声，缺失处仅按接触物、力度、时机补合适的拟音。无法分干净可只留旁白和指定配乐。禁止用转写无中文、低音量或响度合格代替单听。
3. 对每条实际使用的干净动作声，单独截取并听完整条。在 `work/effects.json` 记数组，每项如 `{"file":"fx/pour.wav","start":12.4,"action":"水倒入碗中","solo_clean":true,"sha256":"实际文件的64位SHA256","gain":0.45}`。文件相对清单路径。只有实际听过且确认干净才标 true。禁止把有音乐的轨道拆成多段来通过。删掉已污染或不合动作的音效。没有干净音效时省略 --effects，并在报告写明原因。
4. 运行下列命令。工作区为每一版新建混音目录。脚本从独立录音重建纯旁白，测量全部段间停顿，超限直接报出时间码。仅从工单添加一次音乐。指定其他音乐时准备足够长的单曲，无配乐时使用工单的 --no-music。回执与录音、试听文件留在工作区。额外诊断可运行 `python scripts/narration_gaps.py work/voice.wav work/narration-plan.json`，此处 voice.wav 必须是全长纯旁白。

```bash
set -euo pipefail
seconds=$(ffprobe -v error -select_streams v:0 -show_entries stream=duration -of csv=p=0 work/plate.mp4)
mixdir=work/mix-01
# 有审核过的现场声时在下一行末尾加 --effects work/effects.json
python scripts/mix_episode.py work "$seconds" "$mixdir"
```

5. 单听混音，再连画面听最终 MP4 全片，特别是开头、中段、结尾和每个转场，查节奏跳变、第二首曲子和残声。记录旁白段数、平均及最大间隔、可用和弃用的动作声、唯一曲名和实际复听结果。成片只映射已核准的 AAC。验收脚本比较成片与本次混音的音频包 SHA-256，不能代替人耳判断素材是否干净。只改封面或文案等旧片局部返修时保留原音轨，缺历史回执不得伪造，按原版与返修版音轨逐字节一致性单独记录局部验收范围。

## 独白和字幕

谁配音，谁就接受对方的做菜挑战。整道成品端上桌时，旁白和字幕都从对方的名字开始，不加 Today 或问候语。交付前核对成片转写和第一条字幕的首词。先看成品，再找实拍能证明的难点。只有菜名也够用，不额外编造难度。

- Sherry 配音用 **Wayne challenged me to …**。例如 “Wayne challenged me to make scallion pancakes.” 或 “Wayne challenged me to make crispy tofu without deep-frying it.”
- Wayne 配音用 **Sherry challenged me to …**。例如 “Sherry challenged me to make crispy tofu without deep-frying it.” 接着用 I / my 讲自己怎么做。
- 挑战首句后只接一句简短的点评或双关，然后立即开始做。粗剪时确认下一镜就是第一步实际操作，复核成片转写，避免再插入成品预告或第二句铺垫。按实际读音落剪，不固定秒数。
- 以豆腐为例，拍到裹粉、平底锅煎和掰开时，两种旁白都可以接 “A thin coat of cornstarch is the trick. I let each side turn golden before I flip it.” 掰开时接 “Hear that crunch? Still soft inside.” 让动作和成品回应开场，不必反复说 challenge。
- Sherry 只在首句说一次 Wayne。后续旁白、双关和字幕都不再点名。交付前分别查成片转写与英文字幕，封面、署名和发布文案不计入次数。

写稿时对照工单的 `voice`、`opening_prefix` 和 `ending`。换声时先更新工单，核对首句人名以及后续的 he / she、his / her，重新配音后同步字幕和 TXT 简介。第一句可按自然停顿拆成多条字幕。最后两段分别独立录制 **Done and dusted.** 和 **Out of this world!**，字幕各占一条，第二句持续到最后一帧。合成前核对台词，交付前从 MP4 复听首句和最后两句，确认没有额外口播。验收用 `--episode work/episode.json` 从工单读取配音人，检查挑战开场和最后两句是否正确。省略工单参数时读取交付文件夹上一级的 `episode.json`。单独验收无工单的成片时按已选配音传 `--voice wayne` 或 `--voice sherry`。仅限旧集保留原台词的局部返修，才使用 `verify_delivery.py` 的 `--legacy-dialogue` 跳过这项检查。仅当原 TXT 也要原样保留时，加 `--legacy-copy` 跳过简介的挑战措辞检查。

使用当前机器的私有音色映射和授权。按每个独立时间段合成原速音频，缓存键包括音色、模型、原文和设置，禁止把整段相接的读音硬切。对照实测波形和发音时间戳安排气口，时长紧先精简词句。即使没有说话声，也先查原片配乐。只用单听确认干净的声音。根据实物接触时刻补足缺失的声响，原声清楚处不重复。把最终混音预编码为与画面等长的 AAC。

在 work/cues.json 写入实际起音秒数，第一条从零开始，最后一条延续至尾帧。下面的精简示例演示 Sherry 版开场和共用收尾，正式制作时补齐中间步骤。以下单区示例的中心位置每集实测，水平镜像后按最终位置计算 x，字幕本身正读。

```json
{"video_duration":8,"cx":540,"cy":423,"fontsize":70,"cues":[
  {"start":0,"text":"Wayne challenged me"},
  {"start":1.1,"text":"to make"},
  {"start":2.3,"text":"scallion pancakes."},
  {"start":4,"text":"Done and dusted."},
  {"start":5.8,"text":"Out of this world!"}
]}
```

若左上另有配料表，优先采用双区模板。口播固定下方居中 (540,1388)，配料固定左上左对齐 x=60。不要沿用单区 cy。可省略 cx、cy、ingredient_x 让脚本自动选用双区默认值，设置 fps 和 ingredients 数组，每项写 start_frame、end_frame（不含结束帧）、cy、lines。另交付 ingredients.srt。底部署名使用 `Wayne & Sherry Chinese Cooking Challenge`，不加竖线。两种比例海报第一行均为 `WAYNE & SHERRY`，第二行均为 `CHINESE COOKING CHALLENGE`，保留两侧细线。新片使用当前技能目录下的 `assets/wayne-and-sherry.png`。核对工单中的 `watermark_text` 与成片底部文字，确认 Chinese 清晰完整，且没有重复署名。若需重建，运行 `python scripts/make_watermark.py` 重新生成。脚本在 2 倍分辨率使用 62 像素，成片为 31 像素，维持原生尺寸。白色、50% 不透明度，单行居中，文字约占画宽 43%，默认中心 y=1755，必要时用 --watermark-y 调整其上边缘。

```bash
# 替换为本集中文菜名与交付日期，目录与视频同名
name=葱油饼20261222
out="work/$name"
film="$out/$name.mp4"
mkdir -p "$out"
python scripts/continuous_subtitles.py build work/cues.json --out-dir "$out"
python scripts/render_final.py work/plate.mp4 "$out/en_subtitles.ass" assets/wayne-and-sherry.png "$film" --audio "$mixdir/mix.m4a"
python scripts/continuous_subtitles.py verify work/plate.mp4 "$film" "$out/en_subtitles.ass" > work/pixels.json
python scripts/covers.py work/still.png work/art --preview
cp work/art/Cover-3x4.jpg work/art/Cover-9x16.jpg "$out/"
```

单区按实测字框调整 --band。双区默认核查上下两区，按实测字框保证完整覆盖。脚本报错要回到 cues.json 修正并重新生成。禁止手改 ASS 或把检查区移到错误位置。对照原片、实际 ASS 和成片抽帧，再核查全帧检查结果。像素报告绑定实际 MP4 和 ASS 校验值，导出或替换后必须重跑。用全片转写检查残声，再从最终 MP4 逐句复听首末词和两侧停顿，与独立录音核对。检查中英文位置、字幕切换、无空帧、无重叠、无文字截断。检查封面 3:4 上下各裁 48 像素和 9:16 的 2:3 居中裁切。预览图不放进交付包。

## 双关的编写与验收

这套规则同时适用于 Sherry 和 Wayne。工单的 `humor_brief` 给出当前配音人的表演方向。老工单没有该字段时按 `voice` 选择。用户当次明确要求收敛、加重或取消荤段子时照办。

1. 先把粗剪中有意思的动作、变化和时码写下来。例如手指按下后蛋糕弹起来，或者锅盖快被发起的面团顶开。找一句既说得通做法、又容易让人想歪的英文。只用实拍能证实的细节，不给搭档编台词或私生活。挑最自然的一处，控制密度，别把每个动词都写成黄腔。
2. 配音稿分列「实读英文」「语气与重音」「画面动作和时码」。正常讲挑战和关键步骤。铺垫可以略早于动作，揭晓要等画面跟上。分镜放置的两句分别录音，原速留出停顿，时长紧就精简。缓存键包含实际使用的表演提示、台词、音色、模型和设置，复用前听语气。
3. 以本集配音人的视角重写。Sherry 的笑意藏在语气里，关键词前轻停，收低声音，点到就回到菜谱。Wayne 用认真讲解和简短自嘲制造反差，停顿后把最后一词落在动作上。换声时同步改台词、表演、字幕和角色关系，确保配音人接下对方的挑战。
4. 字幕只上实际说出的英文。后半句按实际起音切换，别把包袱和铺垫提前放在同一屏。双关词的重音要能听清，不把演绎标签、重音标记或笑点解释烧进画面。Sherry 的首句之后不再提 Wayne。两人的笑点都在 “Done and dusted.” 前结束。

**同一画面的两种写法**（只示范如何跟镜头现写，每集重新构思，不当固定台词库）

| 实拍条件 | Sherry 的演法 | Wayne 的演法 |
|---|---|---|
| 轻按蛋糕，松手后切面确实回弹 | “I like a little give.” 带笑轻读 *give*，松手回弹时接 “And a quick recovery.” | “I gave it a little poke.” 等它弹回来，平静补一句 “Wish I bounced back that fast.” |
| 包馅时又添了一勺，最后成功捏口 | “I can take a little more.” 在 *more* 前停一下，捏好才说 “There. Nice and snug.” | “I may have overstuffed it.” 等捏紧后说 “Good thing it stretches.” |

**交付前复听**。从最终 MP4 连画面听铺垫与揭晓，核实字面意思、停顿、重音、字幕切换都贴动作，配料用量和步骤仍清楚。文案有梗但声音平淡时，只调整相应句的表演并重新对齐。笑点抢了步骤时先删弱梗。成品揭晓后仍以原定两句独立收尾，不追加笑话。

## 发布文案和验收

`Title and Description.txt` 使用 UTF-8，标题、正文和标签各用空行隔开。Description 用两三句讲清谁挑战谁、做法和结果。Sherry 配音写 “Wayne challenged Sherry to …”，Wayne 配音写 “Sherry challenged Wayne to …”。也可写成 “Sherry’s challenge for Wayne …” 等同方向的变体。标题中的双人署名不能代替正文交代角色。可以用 we / our 描述共同体验。只写本集拍到的动作和成品，避免套用别集细节。

以下为 Wayne 配音的示例。

> Crispy Pan-Fried Tofu | Wayne & Sherry
>
> Sherry challenged Wayne to make crispy tofu without deep-frying it. He dusted each cube with cornstarch and pan-fried it until the edges turned golden. Listen to that first crunch!
>
> #chinesefood #cooking #recipe

验收脚本按工单或指定配音人核对正文中的挑战方向。交付前人工对照开场、做法、成品、英文字幕和 TXT，确认同一道菜、同一个挑战，结果有实拍依据。

加入验收报告，记录关键剪点、音色、方向、修复记录、实际费用、帧数、音画时长和需说明的瑕疵。目录仅放定稿文件。中文菜名紧接 YYYYMMDD，目录与 MP4 主文件名完全一致，不交付 final.mp4。多版并存时分别验收。

```bash
(cd "$out" && shasum -a 256 ./*.mp4 ./*.jpg ./*.srt ./*.ass "Title and Description.txt" 验收报告.txt > SHA256SUMS.txt)
python scripts/verify_delivery.py "$out" --episode work/episode.json --mix-report "$mixdir/mix-review.json" --pixel-report work/pixels.json --json work/report.json
```

双机工作流按两台设备本地配置确认移动盘真实挂载与卷标识，分别复制同一份定稿目录。逐盘执行 `shasum -a 256 -c SHA256SUMS.txt` 并比对清单本身。若缺盘，如实标明待同步的设备，不回落到系统盘。交付时给出路径与验收结果。

## 新版替换旧版

1. 通过来源作品 ID、原片校验值或明确的返修记录确认同一集，记录本次被替代的交付目录和清单。不要按菜名、日期、后缀或修改时间批量清理。
2. 在工作区组装完整新版。局部返修也带上未改动的定稿文件，重新生成清单并运行验收。新版缺文件、未通过验收或交付盘未全部就绪时，保留旧版并说明待办。
3. 将新版暂存到每个交付盘，逐盘校验 SHA-256 并比对清单。核验通过后切换为新版，再复核最终路径。若使用自动同步，将对应来源更新为新版，避免旧文件回流。
4. 各盘新版都核验通过后，只清理明确被替代的旧版交付文件和空目录。原目录更新时保护新版同名文件。保留不同集、用户明确要求并存的版本、同版的多种画幅和语言、用户另加的文件，以及工作区的原片、工程、底片和回执。
5. 复查各盘只剩本次应交付的版本，交付时链接最新版。若有缺盘或校验失败，恢复后先补齐核验再清理。
