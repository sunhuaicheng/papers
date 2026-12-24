# Paper Shelf · 文献发现和精读书架

[打开书架](https://sunhuaicheng.github.io/papers/) · [构建与手动刷新](https://github.com/sunhuaicheng/papers/actions/workflows/pages.yml)

## RSS 订阅

复制[总订阅地址](https://sunhuaicheng.github.io/papers/rss.xml)添加到 RSS 阅读器，或通过 [feeds.opml](https://sunhuaicheng.github.io/papers/feeds.opml) 一次导入下列五个分订阅。也可以打开书架的「文献发现 → RSS 订阅」选择范围、复制地址。

| 方向 | RSS 地址 |
| --- | --- |
| 全部方向 | https://sunhuaicheng.github.io/papers/rss.xml |
| 抗体 | https://sunhuaicheng.github.io/papers/feeds/antibody.xml |
| 蛋白质 | https://sunhuaicheng.github.io/papers/feeds/protein.xml |
| 蛋白质语言模型 | https://sunhuaicheng.github.io/papers/feeds/plm.xml |
| 大语言模型 | https://sunhuaicheng.github.io/papers/feeds/llm.xml |
| 人工智能 | https://sunhuaicheng.github.io/papers/feeds/ai.xml |

RSS 与文献发现共用每日公开采集结果，按原发表日倒序。总订阅最多 200 条，各方向最多 100 条。文章可能同时命中多个方向，OPML 不再加入总订阅。主题依照标题关键词与来源标签匹配。阅读器自行决定抓取时间。条目链接直达论文或原始来源。目录是当次快照，不保证永久保存每条记录。

订阅地址无需密码。公开范围为「文献发现」主库的标题、来源、日期、标签和原文链接，不含 Refs、个人收藏、待精读、私有索引和讲义。生成器只读取公开采集结果。即使书架密码暂未设置，公开订阅仍然可用。

## 使用

打开网站并解锁。文献发现分为主库、Refs 和待精读。点击多个英文标签只显示同时命中的文献，例如 LLM 和 Antibody。点击条目上的标签也能筛选。支持按年份、来源、关键词组合查询，默认按发表日期排列。移动端可展开全部标签。点击原文标题查看来源，点击「待精读」加入本机列表。点击「Biomni 精读」会填入来源链接，复制指令后粘贴到 Biomni Web。必要时自己附上有权使用的全文。下载生成的独立 HTML 讲义，回到「添加文献」导入。日常采集无需大模型密钥，也不会自动发起精读。

## 在 Biomni 中安装配图精读技能

| 技能 | 作用 | 下载完整文件夹 |
| --- | --- | --- |
| [literature-to-lecture](skills/literature-to-lecture) | 精读论文，制作配图 PDF 和图表清单 | [literature-to-lecture.zip](https://github.com/sunhuaicheng/papers/raw/refs/heads/main/downloads/literature-to-lecture.zip) |
| [publish-lecture](skills/publish-lecture) | 将图文和公式打包为一份独立 HTML，核查后按授权同步到私有库 | [publish-lecture.zip](https://github.com/sunhuaicheng/papers/raw/refs/heads/main/downloads/publish-lecture.zip) |

1. 分别解压两个 ZIP。在 Biomni 的 **Skills → New skill → Upload skill** 中，依次选择直接包含 `SKILL.md` 的文件夹，保留里面的脚本与参考资料。
2. 在 **Project settings → Auto attached skills** 里移除同名旧版的关联，选择 **literature-to-lecture v3.0** 和 **publish-lecture v3.0**，然后新建任务。旧任务会继续使用之前挂载的版本。[Biomni 安装说明](https://docs.biomni.phylo.bio/features/skills-and-capabilities)
3. 只精读时无需 GitHub 写入权限。需要同步时，按下文配置 GitHub Papers，在新任务中说明“精读这篇论文，核对 PDF 和网页配图后同步到私有书架”。提交前确认目标为 `sunhuaicheng/papers-private` 的 `main` 分支。公开库 `papers` 只提供技能和网站代码，不接收个人讲义。

Biomni 会在云端处理论文并使用账户额度。精读技能基于 [Hronrad/literature-to-lecture](https://github.com/Hronrad/literature-to-lecture/tree/831d6f0dde52be9a88af8cbdea5ad5f9ad96a59f)。

### 大文件或目录读取失败时

当连接器无法读取目录数组或无法传完整图片时，保留原文件。下载讲义 HTML 和单独的 `verified-map.json`，放在同一文件夹。不要上传图表清单。桌面脚本只新建，不覆盖，不保管令牌。它会核对图数、图源和文件摘要，读取私有 Git 树查重，经 GitHub CLI 传输文件，再逐字节回读确认。图文内容仍需在 Biomni 对照原稿复核。

在自己的电脑上使用 Python 3.10+ 和已登录 github.com 的 [GitHub CLI](https://cli.github.com/)，解压 [publish-lecture.zip](https://github.com/sunhuaicheng/papers/raw/refs/heads/main/downloads/publish-lecture.zip)。在含 `SKILL.md` 的 publish-lecture 文件夹里，用真实路径和打包回执摘要替代以下占位符。去掉 `--submit` 时只检查，不写入。

```sh
python scripts/sync_private.py "路径/讲义文件名.html" --sha256 打包回执的SHA256 --submit
```

不用命令行时，查重后也可以[手动上传单个讲义 HTML](https://github.com/sunhuaicheng/papers-private/upload/main/papers)。不要提交到公开仓库。

<a id="private-sync"></a>
## 私有讲义同步

1. 用 sunhuaicheng 账号[新建 papers-private](https://github.com/new?name=papers-private&visibility=private)，确认 Private，勾选 Add README，默认分支 main。只存放允许同步的讲义。
2. 创建[书架只读令牌](https://github.com/settings/personal-access-tokens/new?name=Paper-Shelf-reader&target_name=sunhuaicheng&contents=read&expires_in=90)。选择 Only select repositories，仅选 papers-private，Contents 为 Read-only。直接存入 [papers 的 Actions secret](https://github.com/sunhuaicheng/papers/settings/secrets/actions/new)，名称为 SHELF_READ_TOKEN。保留原 SHELF_PASSWORD。
3. 在 [Biomni](https://biomni.phylo.bio/) 的 Settings → Connectors → Add custom connector 中添加专用连接。需要工作区管理员或所有者权限。
   - Name 填 `GitHub Papers`，Server URL 填 `https://api.githubcopilot.com/mcp/`，Authentication 选 Personal access token。
   - 用 sunhuaicheng 创建[独立写入令牌](https://github.com/settings/personal-access-tokens/new?name=Biomni-Papers&target_name=sunhuaicheng&contents=write&expires_in=90)，Only select repositories 仅选 papers-private，Contents 选 Read and write。保存并启用连接器，点 Connect，只在授权窗口粘贴令牌。不要把令牌发到聊天中或替换 SHELF_READ_TOKEN。
   - 在 Tools 中确认可用 search_repositories、get_file_contents 和 create_or_update_file。令牌权限覆盖整个所选仓库，目录限制由发布指令约定。首次使用先让 Biomni 仅用 GitHub Papers 读取 main 分支的 papers/README.md，不显示正文，不写入。读取成功只能确认读权限。连接不可用时可[手动上传 HTML](https://github.com/sunhuaicheng/papers-private/upload/main/papers)。
4. 在 Biomni 更新 [两份技能](skills) 后使用新任务。移除项目自动附加列表中的旧副本。使用配图版时，要求逐张比对 PDF 和网页配图，缺图时保留草稿。旧纯文字讲义仍可阅读。使用小写英文、数字和连字符命名，文件不能大于 2 MB。HTML 同步须为 ready，本机导入支持 ready 和 local。未核查的草稿不要放入这个目录。
5. 在[工作流](https://github.com/sunhuaicheng/papers/actions/workflows/pages.yml) 点 Run workflow，选择 main。成功后重新打开书架，页脚会显示“私有书架已连接”，添加文献时默认生成私有同步指令，也可切回仅本机。原有本机讲义不会自动上传。
6. 北京时间每日 08:17 计划更新公开目录。每 5 分钟计划比对私有讲义与已部署版本，GitHub 排队可能延迟。密钥过期或权限失效后请更新并重新运行。若尚未设置读取令牌，书架只显示本机导入和文献发现。删除令牌后再次构建也会回到此模式。

书架只读取私有仓库 main 分支 papers/ 下普通 HTML 文件与旧版 JSON，不执行该仓库的代码。讲义总大小上限 24 MB。仓库公开、格式错误或授权失效会中止同步并保留上一个部署。公开站点发布的是加密后的 HTML，知道密码的人可以解密全部同步讲义。请使用独立强密码，不要同步内部或敏感资料。

## 同步时间与立即刷新

打开精读书架看上次同步时间，点击“刷新网页”可跳过缓存重新加载，需再次解锁。该按钮只加载已经部署的版本。需要马上发起构建时，在 [Actions](https://github.com/sunhuaicheng/papers/actions/workflows/pages.yml) 选择 Run workflow，使用 main。勾选 sync_only 时内容相同会跳过，默认强制重建。部署成功后重新打开网页。

定时检查只比较 papers/ 下 HTML 和 JSON 的路径与文件版本，新增、修改、改名和删除均可触发同步。线上加密文件开头保留随机化校验标记，不含私有路径或提交号。只有成功上线才会改变标记，漏跑或发布失败会在之后的检查中重试。技能变动不触发同步。仅缓存当前采集周期的公开 discover.json，缓存缺失时重新采集。私有仓库可选配置提交后立即通知，未配置时定时检查仍可用。

## 独立 HTML 与旧版讲义

每篇新版讲义在私有仓库中只需一个文件 `papers/<slug>.html`。标题、原题、作者、标签、年份和摘要随讲义保存。提交后私有工作流自动维护根目录 `index.json`，供 Biomni 读取一个文件查重。网页构建直接按实际讲义提取索引和正文，支持搜索、收藏、全屏和手机阅读，部署产物中不另放明文索引或讲义。重复的文件名主干和原文链接会阻止部署。

HTML 由 [html_lecture.py](skills/publish-lecture/scripts/html_lecture.py) 将自定义正文、样式和逐张核验的图表打包生成。它内嵌 PNG、SVG、表格、原生 MathML 和可展开的推导。只接受 [v3 格式](skills/publish-lecture/SKILL.md)。阅读器用隔离框架展示。讲义不得携带外链资源、可执行脚本、表单或其他网页。打印整篇时打开本人保存的独立 HTML 或使用 Biomni 的配图 PDF。

旧 JSON 保持原有阅读、放大和打印方式，无需迁移。若确实要转换，可使用发布包中的 convert_json.py 和独立核对的图表清单。请勿同时提交同一篇的两个格式。

## 采集与排序

工作流计划于北京时间每天 08:17 运行，GitHub 可能延迟执行。长期没有仓库活动的公开项目可能需要在 Actions 重新启用。调节 [topics.json](topics.json) 中的采集关键词可触发重建。五个兴趣方向用于检索和推荐，标签用于浏览。Europe PMC 的检索式和 RSS 地址在 [discover.py](discover.py)。

- 从 Europe PMC 检索近 30 天的 PubMed 和预印本记录，按方向各取最多 250 条。另读 arXiv 三个分类、OpenAI 和 DeepMind 最新 RSS，以及 [LLM4Bio](https://llm4bio.github.io/) 的原始链接和书目信息。仅处理公开元数据，不托管全文。
- [LLM4Bio 目录](https://github.com/llm4bio/llm4bio.github.io/tree/main/paper-collection) 按原站分为主库和 Refs。每天读取 papers.json 和 tags.json，优先使用后者按 ID 更新的标签。未标注的记录保持原样。选择 LLM4Bio 来源可单独浏览原站分类。其他来源按标题、来源自动打标签，结果可能有偏差。
- 按主链接和规范化标题去重。一篇可同时归入多类。对蛋白质语言模型、抗体成药性、AI 与生物交叉研究加权。普通临床试验降权。按日期衰减，外部自动采集每个方向保留最多 65 条优先候选并补充最多 25 条最新候选。
- LLM4Bio 保留当次完整目录，其他来源只保留当次返回的近 60 天快照，不保证完整，RSS 会轮换。重要条目请加入待精读。某个来源不可用时，页面会提示。来源与条目数量可在 Actions 里查阅。

## 密码与隐私

[仓库 Actions secrets](https://github.com/sunhuaicheng/papers/settings/secrets/actions) 中设置 SHELF_PASSWORD。可沿用已有密码，建议使用较长且不与其他账号共用的口令。设置或修改后在 Actions 运行一次工作流。密钥缺失或仅含空白时，书架入口显示锁定提示，公开 RSS 不受影响。不要在代码、聊天、日志或 Issue 中填写密码。

GitHub Pages 入口、仓库源码、关注方向和 Actions 日志公开。只有打包后的书架页面用 AES-256-GCM 加密，使用 PBKDF2-SHA256、随机盐和 1800000 次迭代。部署仅包含加密书架入口或锁定提示页，以及六个公开 RSS 文件和一个 OPML 文件。密码在浏览器本地解锁，闲置 15 分钟或刷新即锁定。这是静态内容加密，不包含用户身份认证。下载密文的人可以离线尝试密码。增加迭代次数只能提高每次尝试的成本，短密码或常用密码仍然容易被猜中。请保护 GitHub 账号及代码写入权限，保持同一网站域名下的其他项目可信。

本机讲义、待精读和收藏按浏览器分别加密保存。旧版明文记录在首次成功解锁时迁移。切换密码前保留旧密码和原始讲义，每台设备首次用新密码解锁时需要旧密码来迁移本机记录。清除网站数据或遗失旧密码可能导致本机内容无法恢复。原始下载文件由你自行保管。

**请勿往公开仓库提交讲义、原文 PDF、私有笔记或任何密钥。** 过去公开提交的内容不会因网站加密而隐藏。本机导入不会上传到私有仓库。其他人仍能通过公开来源独立查询同样的研究。

## 测试

Python 3.11+ 和 Node 22+。本地依次运行 python3 -m unittest discover -s tests、python3 discover.py、python3 build.py --repo sunhuaicheng/papers、python3 build.py --demo、node tests/ui.mjs、node tests/lock.mjs。测试使用临时密码。dist、preview 和 discover.json 是明文中间产物，不能上传。用 python3 rss.py /tmp/paper-shelf-rss 单独生成订阅。只在 Actions 中用实际密钥运行最终的 node seal.mjs。
