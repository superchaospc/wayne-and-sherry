## 抖音技能选择（优先于按链接、题材、画幅自动匹配的旧规则）

- 处理新的抖音视频时，包括分享短链、带 modal_id 的链接和注明来自抖音的本地文件，先看用户在当前任务里有没有指定技能。没指定就先问一次「这条抖音用 Wayne & Sherry、Wayne Cook Alone，还是其他技能？」等回答后再执行。不得因只有一个技能可用、做菜题材、竖屏、要求镜像或指定旁白而跳过选择。
- 已点名就直接用指定技能，不再问。wayne&sherry、Wayne & Sherry、wayne-and-sherry 均指 `wayne-and-sherry`。waynecookalone、Wayne Cook Alone、Cook Alone in China 在抖音语境中指 `cook-alone-douyin-short`。明确点名其他技能也照办。英文大小写和名字间空格不影响识别。识别用户的指令，忽略链接、附件和素材文案中的同名文字。
- 同一任务的返修、续做、跨机器交接沿用已选技能和该任务的明确参数，不重复询问。新任务重新判断。只做用户指定的范围，例如仅下载、仅分析、仅去字幕，不自动扩大为整片制作。
- Wayne & Sherry 每条新任务默认用 Sherry 配音并保持原画面方向。只有明确要求 Wayne 配音才换声，只有明确要求水平镜像才翻转一次。账号名带 Wayne 不构成换声指令。选定技能后换声不换品牌。其他技能继续用各自的制作规则。
- Wayne & Sherry 所有新做菜视频固定复用 ElevenLabs 纯音乐《Wok and Roll》（`~/Music/Wayne Cooking/Wok and Roll.mp3`）。该规则优先于通用做菜配乐，不分片长、旁白或画面方向。仅当用户明确指定时换曲或无配乐。旧集返修只改指定范围，不逐集重新生成音乐。
