---
name: wayne-and-sherry
description: '用户明确指定 Wayne & Sherry、wayne&sherry 或 wayne-and-sherry 时，制作或返修 Chinese Home Cooking 英文竖屏菜谱视频、实拍海报和双人做菜挑战的社媒文案。抖音未点名技能时先问，不能仅凭链接、题材或音色选用。'
metadata:
  version: "1.5.1"
---

# Wayne & Sherry · Chinese Home Cooking

遵循[抖音选择规则](references/douyin-routing.md)。已选本技能，直接执行当前范围，不再问是否使用它。不要继承其他账号的片头、结尾、角标、文案或历史命令。

## 开工前锁定本集选项

同一集返修沿用已确认的声音和方向，用户明确要求换声时再调整。新集需要配音时按下表选择。仅下载、改封面或文案等无需配音的任务跳过选声。

| 选声依据（按优先级） | 配音 | 第一句开头 |
|---|---|---|
| 用户指定 Sherry | Sherry | Today, Wayne challenged me to … |
| 用户指定 Wayne | Wayne | Today, Sherry challenged me to … |
| 未指定，主厨双手看起来像女性的手 | Sherry | Today, Wayne challenged me to … |
| 未指定，主厨双手看起来像男性的手 | Wayne | Today, Sherry challenged me to … |
| 已查看多个镜头仍无法判断 | Sherry | Today, Wayne challenged me to … |

未点名声音时，执行助手先按[选声流程](references/production.md#选声和工单)从原片抽帧并查看备料、操作和装盘等多个镜头，自行选声，不向用户重复询问。双手外观只作选声参考，不据此断言人物身份。用 `scripts/episode.py` 记录结果。未审片时不提前作决定。选声与镜像相互独立。

品牌里的 Wayne、画面里出现 Wayne、台词中提及 Wayne 都不触发换声。遇到音色不可用先核查本机授权与配置，不自动换人、克隆或调速。

## 画面与声音

1. 从分享链接取正确作品，核对作品 ID、实际菜品和源文件。保留原片，锁定剪辑、帧率、色彩与声音时间轴。去掉静态封面，以成品动态特写开场，保留关键动作和成品收尾。按实测原片时长，超过 180 秒剪到 178 秒，其余沿用自然时长，静态封面等必要剪点写入报告。
2. 先取代表帧，量出移动水印轨迹和中文字幕位置。按[制作与验收](references/production.md)在 Mini 上使用 Codex 本机操作 HitPaw，按原像素回贴，先处理动态水印，再处理中文字幕。**动态水印一律用 HitPaw Watermark Remover**，包括半透明纯文字、移动账号名和图标。跟踪后即使看起来静止，仍按动态水印处理。普通字幕另行判断，不把动态水印送入 Text Remover。没有相应叠字就跳过该项。不得用裁画面、遮条或删掉动作掩盖残留。
3. **默认保留原方向。** 仅在用户要求镜像时，对修复好的无英文底片水平翻转一次。英文字幕、署名、封面排字都在此之后制作，始终正读。
4. **按工单选定的声音独白。** 使用本机已授权的对应 ElevenLabs 音色，原速逐段独立合成，保留呼吸与首尾。**谁配音，谁就接受对方的挑战做菜。** Sherry 用 “Today, Wayne challenged me to …” 开场。Wayne 配音用 “Today, Sherry challenged me to …”。两人都用第一人称讲自己怎么做。第一句直接说本集菜名，有实拍难点就带上。中段讲自己怎么解决这个难点，成品特写揭晓结果。没有额外限制就只挑战做这道菜，别编限时、食材数量或工具限制。Sherry 的旁白和对应字幕只在开场提一次 Wayne，后续双关也不再点名。换声时对调出题人和做菜人，同步工单、台词、配音、字幕和 TXT 简介，参考[开场示例](references/production.md#独白和字幕)。配料、克数、火候、时间按实拍核实。Sherry 的双关贴着动作，关键词前稍停、带笑放轻，然后自然接回菜谱。金额按用户的美元取整规则处理。
5. **每集固定用两段独立旁白收尾**，先 **Done and dusted.** 再 **Out of this world!** 把第二句落在成品最诱人的瞬间。字幕分别为 `DONE AND DUSTED` 和 `OUT OF THIS WORLD`，尾帧仍显示第二句。之后不追加台词、口号或回放。
6. 保留厨房现场声，压低或分离原人声，必要时按实际接触动作补拟音。**本技能所有新做菜视频固定复用 ElevenLabs 纯音乐《Sunday Kitchen》**（`~/Music/Wayne Cooking/Sunday Kitchen.mp3`），不限片长、旁白和方向。该规则优先于通用做菜配乐。按[制作与验收](references/production.md)保留 108 BPM 原速，按片长截取或按乐句衔接，旁白和厨房声优先。仅当用户明确要求时换曲或不加配乐。母带缺失先从另一台制作机恢复，不逐集生成，不自动换曲。检查成片每段首末词、两侧余量、原声和现场声，目标约 −15 LUFS，真峰值低于 −1 dBTP。

## 字幕、封面与交付

- 1080×1920 原速竖屏。字幕贴原中文的实测位置，粗白字、深描边，按实际读音换行，首尾连续，大写，句末无句号，克数如 300g。双区片另排左上左对齐配料。底部署名固定为 `Wayne & Sherry | Chinese Home Cooking`，单行横排，底部居中。1080 像素宽时用 31 像素 Caveat Brush，50% 半透明白色，整行可见文字约占画宽 40%。
- 从当前方向的干净底片选择实拍，轻修食物光线与质感。保留物体、食材和构图。无动漫、无人物插画、无斜体。直立 Anton 首行 `WAYNE & SHERRY`，按选定参考图 WAYNE & 米白、SHERRY 暖黄。第二行 `CHINESE HOME COOKING` 两侧细线。检查两版缩略图裁切。
- 英文标题写具体菜名和 Wayne & Sherry。`Title and Description.txt` 的 Description 也讲同一场挑战。Sherry 配音写 “Wayne challenged Sherry to …”，Wayne 配音写 “Sherry challenged Wayne to …”。点明菜名和目标，再用一处实拍动作或成品细节回应挑战。可以自然使用 we / our，避免只罗列做法。交付前对照成片转写、英文字幕和 TXT，核对出题人、接招人、菜品、难点和结果。末行 `#chinesefood #cooking #recipe`。不自动发帖。
- 用[制作与验收](references/production.md)里的命令生成成片、字幕、海报和 SHA-256 清单，验收后按本机交付设置双盘核验。仅返修某一项时保留其他已确认内容。
