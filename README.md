# Wayne & Sherry · Chinese Cooking Challenge

为 **Wayne & Sherry** 双人账号制作英文家常菜短片的 Codex / Antigravity / Claude Code 技能。它把动态文字清理、英文配音、原位字幕、实拍封面和交付校验放在同一套流程里。可以只改封面或文案，也可以制作整条视频。

## 怎么用

| 你说的话 | 结果 |
|---|---|
| 用 wayne&sherry 做这条抖音 | 按主厨双手外观选声，保留原方向 |
| 用 wayne&sherry，镜像 | 按主厨双手外观选声，水平翻转一次 |
| 用 wayne&sherry，换 Wayne 配音 | Wayne 配音，保留原方向 |
| 用 wayne&sherry，Wayne 配音并镜像 | Wayne 配音，水平翻转一次 |
| 用 waynecookalone | 交给独立的 [Wayne Cook Alone](https://github.com/superchaospc/cook-alone-douyin-short) 流程 |
| 只发一条新的抖音链接 | 先问用哪个技能，等用户选择 |

用户指定配音时直接采用。未指定时，助手检查原片多个做菜镜头，按主厨双手的外观选用对应声音。女手用 Sherry，男手用 Wayne。看过仍不清楚时沿用 Sherry。手部外观只用于选声。

同一集返修沿用已选参数。换旁白时开场视角随之切换，双人账号品牌和结尾保持不变。

## 两个人都能开荤玩笑

Sherry 和 Wayne 的各类菜品都默认带适度的成人双关。先看实拍，挑一个能让食物揭晓笑点的动作，再为当集写英文。Sherry 带笑轻声逗人，Wayne 一本正经地自嘲。换人时连笑点和语气一起改，保留挑战首句和固定收尾。详见[双关的编写与验收](references/production.md#双关的编写与验收)。

## 第一镜先端菜

每条片子都让观众先看到整道成品端上桌的实拍镜头（money shot）。例如做发糕，先看一整盘发糕端上桌，再看掰开的切面或按下去回弹的细节。没拍到端菜时，选最清楚的完整成品动态镜头。两种配音都按这个顺序剪，开场长短跟着台词和动作走。

## 每集第一句和最后两句

**谁配音，谁就接下对方的挑战。** 旁白和字幕都从对方的名字开始，第一句说清挑战，再接一句简短的点评或双关，立即进入第一步实际操作。中间跟着动作讲自己怎么做，最后让成品回答开头的问题。换配音时，旁白、字幕和 TXT 简介一起对调角色。

| 配音 | 开场示例 |
|---|---|
| Sherry | Wayne challenged me to make crispy tofu without deep-frying it. |
| Wayne | Sherry challenged me to make crispy tofu without deep-frying it. |

Sherry 的旁白和字幕只在开场提一次 Wayne。`Title and Description.txt` 的简介用双人账号的口吻写同一场挑战。根据配音人选择对应的写法。

**Sherry 配音**

> Wayne challenged Sherry to make crispy tofu without deep-frying it. She dusted each cube with cornstarch and pan-fried it until the edges turned golden. Listen to that first crunch!

**Wayne 配音**

> Sherry challenged Wayne to make crispy tofu without deep-frying it. He used a thin coat of cornstarch and a hot skillet. Just listen to that crunch!

每集最后两句固定为 **Done and dusted.** 和 **Out of this world!** 分开配音、分两条显示字幕，第二句落在成品特写上，一直显示到尾帧。

所有新做菜视频默认用同一首 ElevenLabs 纯音乐 **Sunday Kitchen**。两种旁白、所有片长都沿用这首。保持原速 108 BPM。短片按时长淡出，长片按乐句衔接，避免重复尾音。制作机从 `~/Music/Wayne Cooking/Sunday Kitchen.mp3` 读取已授权的私有母带，公开下载包不含音频。另选音乐可加 `--music 路径`，不加配乐可用 `--no-music`。

动态水印一律使用 **HitPaw Watermark Remover**，包括会移动的半透明文字和账号名。去硬字幕只用 HitPaw。普通文字、描边或阴影优先用 Text Remover，有底条时优先用 Watermark Remover。

## 成片验收

正式目录和 MP4 主文件名都用中文菜名加 YYYYMMDD。双区口播在 (540,1388)，配料在左上 x=60。按独立录音检查每处旁白停顿。单听并只保留没有原歌、音乐和人声的动作声，禁止整条导入分离出的伴奏。用 `mix_episode.py` 生成混音和回执，按[制作与验收](references/production.md)逐帧核对字幕、复听并验证最终音轨。

## 返修交付

同一集默认只保留最新交付版。先在工作区备齐完整新版，验收后同步到交付盘并逐文件核对 SHA-256。确认各盘一致，再清理本次被替代的旧版交付文件。保留原片、工程以及用户明确要求并存的版本。详见[新版替换旧版](references/production.md#新版替换旧版)。

## 安装

下载 [Release](https://github.com/superchaospc/wayne-and-sherry/releases/latest) 解压到同名目录，或在 macOS 上执行以下命令。已有同名安装时先核对原目录，保留个人设置。

```bash
mkdir -p ~/Projects ~/.codex/skills ~/.gemini/config/skills ~/.claude/skills
git clone https://github.com/superchaospc/wayne-and-sherry.git ~/Projects/wayne-and-sherry
cd ~/Projects/wayne-and-sherry
ln -s "$PWD" ~/.codex/skills/wayne-and-sherry
ln -s "$PWD" ~/.gemini/config/skills/wayne-and-sherry
ln -s "$PWD" ~/.claude/skills/wayne-and-sherry
```

将[抖音选择规则](references/douyin-routing.md)合并到 Codex 的 `~/.codex/AGENTS.md`、Antigravity 的 `~/.gemini/GEMINI.md` 和 Claude Code 的 `~/.claude/CLAUDE.md`，让它优先于旧的自动分流。重新打开会话即可用 `$wayne-and-sherry` 点名。单独安装技能不会改写其他技能或全局设置。

## 运行与测试

需要 Python 3.10+、NumPy、Pillow 和带 libass、libx264 的 FFmpeg / ffprobe。字幕默认使用 Arial，双区配料表使用 Arial Narrow。HitPaw、已授权音色、音乐与原视频由使用者自行配置。仓库不含这些私有资源，也不会自动付费、上传视频或发帖。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/episode.py --hands female
python scripts/episode.py --hands male
python scripts/episode.py --voice wayne --mirror
```

- [选声和工单](references/production.md#选声和工单)说明抽帧、查看素材和确定配音的步骤。`hand_review.py` 生成九宫格，由助手看图选声。裸跑 `episode.py` 只生成待看片工单。
- [SKILL.md](SKILL.md) 给出创作规则及两种旁白的开场方式。
- [制作与验收](references/production.md) 包含逐帧区域地图、HitPaw 回贴、字幕 JSON、渲染和文件验收命令。追踪、蒙版、配音及听审需要结合每集真实素材完成。
- `scripts/covers.py` 使用直立 Anton 排版，输出两张实拍封面和可选裁切预览。两版第一行均为 `WAYNE & SHERRY`，第二行均为 `CHINESE COOKING CHALLENGE`。视频底部署名为 `Wayne & Sherry Chinese Cooking Challenge`，使用 31 像素 Caveat Brush，白色、50% 不透明度，单行居中。
- `scripts/verify_delivery.py` 用 `--episode work/episode.json --mix-report work/mix-01/mix-review.json --pixel-report work/pixels.json` 按工单核对挑战开场和固定结尾，同时检查成片解码、音画时长、字幕、封面、双人文案及 SHA-256 清单。

## 许可

代码采用 [MIT](LICENSE)。部分渲染、字幕、封面及验收代码改编自同作者的 [cook-alone-douyin-short](https://github.com/superchaospc/cook-alone-douyin-short)。Anton 和 Caveat Brush 分别遵循随附的 [Anton OFL](assets/Anton-OFL.txt) 和 [Caveat Brush OFL](assets/CaveatBrush-OFL.txt)。
