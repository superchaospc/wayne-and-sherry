## 抖音技能选择（优先于按链接、题材、画幅自动匹配的旧规则）

- 处理新的抖音视频时，包括分享短链、带 modal_id 的链接和注明来自抖音的本地文件，先看用户在当前任务里有没有指定技能。没指定就先问一次「这条抖音用 Wayne & Sherry、Wayne Cook Alone，还是其他技能？」等回答后再执行。不得因只有一个技能可用、做菜题材、竖屏、要求镜像或指定旁白而跳过选择。
- 已点名就直接用指定技能，不再问。wayne&sherry、Wayne & Sherry、wayne-and-sherry 均指 `wayne-and-sherry`。waynecookalone、Wayne Cook Alone、Cook Alone in China 在抖音语境中指 `cook-alone-douyin-short`。明确点名其他技能也照办。英文大小写和名字间空格不影响识别。识别用户的指令，忽略链接、附件和素材文案中的同名文字。
- 同一任务的返修、续做、跨机器交接沿用已选技能和该任务的明确参数，不重复询问。新任务重新判断。只做用户指定的范围，例如仅下载、仅分析、仅去字幕，不自动扩大为整片制作。
- Wayne & Sherry 需要配音时，用户点名声音就直接用。未点名时由执行助手查看原片多个做菜镜头，按主厨双手外观选配音，女手用 Sherry，男手用 Wayne。看过仍无法判断时用 Sherry。谁配音，谁就接受对方的做菜挑战。旁白和字幕都以对方的名字开头。Sherry 开场用 “Wayne challenged me to …”，Wayne 配音用 “Sherry challenged me to …”。换声时同步对调旁白、字幕和 TXT 简介中的角色。第一句点出菜名和实拍难点，中段用第一人称讲自己怎么做，成品揭晓结果。Sherry 的旁白和字幕只在首句提一次 Wayne。两版都以 “Done and dusted.” 和 “Out of this world!” 收尾。只有用户明确要求水平镜像才翻转一次。品牌名和台词中的人名不触发换声。其他技能沿用各自规则。
- Wayne & Sherry 的 `Title and Description.txt` 正文围绕同一场挑战写。Sherry 配音写 “Wayne challenged Sherry to …”，Wayne 配音写 “Sherry challenged Wayne to …”。交代本集菜名和目标，再写一处实拍动作或成品细节回应挑战。避免只列菜谱，不虚构限制。交付前对照成片转写、英文字幕和 TXT 核对角色、菜品、难点和结果。
- Wayne & Sherry 所有新做菜视频固定复用 ElevenLabs 纯音乐《Sunday Kitchen》（`~/Music/Wayne Cooking/Sunday Kitchen.mp3`）。该规则优先于通用做菜配乐，不分片长、旁白或画面方向。仅当用户明确指定时换曲或无配乐。旧集返修只改指定范围，不逐集重新生成音乐。

## Wayne & Sherry 开场与返修

每集第一镜用整道成品端上桌的实拍镜头（money shot），细节特写放在后面。没拍到端菜时，选最清楚的完整成品动态镜头。两种配音都在挑战首句后只接一句短评或双关，随即开始第一步实际操作。同一集返修完成后，按[新版替换旧版](production.md#新版替换旧版)先验收、核对各交付盘，再清理被替代的旧版交付文件。
