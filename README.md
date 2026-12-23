# Paper Shelf · 文献发现和精读书架

[打开书架](https://sunhuaicheng.github.io/papers/) · [构建与手动刷新](https://github.com/sunhuaicheng/papers/actions/workflows/pages.yml)

## 使用

打开网站并解锁。文献发现分为主库、Refs 和待精读。点击多个英文标签只显示同时命中的文献，例如 LLM 和 Antibody。点击条目上的标签也能筛选。支持按年份、来源、关键词组合查询，默认按发表日期排列。移动端可展开全部标签。点击原文标题查看来源，点击「待精读」加入本机列表。点击「Biomni 精读」会填入来源链接，复制指令后粘贴到 Biomni Web。必要时自己附上有权使用的全文。下载生成的讲义 JSON，回到「添加文献」导入。日常采集无需大模型密钥，也不会自动发起精读。

使用 Biomni 时，在 Skills 中分别添加 [literature-to-lecture](https://github.com/Hronrad/literature-to-lecture) 和 [publish-lecture](biomni/publish-lecture/SKILL.md)，在论文项目中附加两项技能。只使用仅本机模式，无需授予 GitHub 写入权限。Biomni 仍会在云端处理论文并使用账户额度。

## 采集与排序

工作流计划于北京时间每天 08:17 运行，GitHub 可能延迟执行。长期没有仓库活动的公开项目可能需要在 Actions 重新启用。调节 [topics.json](topics.json) 中的采集关键词可触发重建。五个兴趣方向用于检索和推荐，标签用于浏览。Europe PMC 的检索式和 RSS 地址在 [discover.py](discover.py)。

- 从 Europe PMC 检索近 30 天的 PubMed 和预印本记录，按方向各取最多 250 条。另读 arXiv 三个分类、OpenAI 和 DeepMind 最新 RSS，以及 [LLM4Bio](https://llm4bio.github.io/) 的原始链接和书目信息。仅处理公开元数据，不托管全文。
- [LLM4Bio 目录](https://github.com/llm4bio/llm4bio.github.io/tree/main/paper-collection) 按原站分为主库和 Refs。每天读取 papers.json 和 tags.json，优先使用后者按 ID 更新的标签。未标注的记录保持原样。选择 LLM4Bio 来源可单独浏览原站分类。其他来源按标题、来源自动打标签，结果可能有偏差。
- 按主链接和规范化标题去重。一篇可同时归入多类。对蛋白质语言模型、抗体成药性、AI 与生物交叉研究加权。普通临床试验降权。按日期衰减，外部自动采集每个方向保留最多 65 条优先候选并补充最多 25 条最新候选。
- LLM4Bio 保留当次完整目录，其他来源只保留当次返回的近 60 天快照，不保证完整，RSS 会轮换。重要条目请加入待精读。某个来源不可用时，页面会提示。来源与条目数量可在 Actions 里查阅。

## 密码与隐私

[仓库 Actions secrets](https://github.com/sunhuaicheng/papers/settings/secrets/actions) 中设置 SHELF_PASSWORD。可沿用已有密码，建议使用较长且不与其他账号共用的口令。设置或修改后在 Actions 运行一次工作流。密钥缺失或仅含空白时只发布无任何文献或输入框的锁定提示页。不要在代码、聊天、日志或 Issue 中填写密码。

GitHub Pages 入口、仓库源码、关注方向和 Actions 日志公开。只有打包后的书架页面用 AES-256-GCM 加密，使用 PBKDF2-SHA256、随机盐和 1800000 次迭代。只部署 locked/index.html。密码在浏览器本地解锁，闲置 15 分钟或刷新即锁定。这是静态内容加密，不包含用户身份认证。下载密文的人可以离线尝试密码。增加迭代次数只能提高每次尝试的成本，短密码或常用密码仍然容易被猜中。请保护 GitHub 账号及代码写入权限，保持同一网站域名下的其他项目可信。

本机讲义、待精读和收藏按浏览器分别加密保存。旧版明文记录在首次成功解锁时迁移。切换密码前保留旧密码和原始 JSON，每台设备首次用新密码解锁时需要旧密码来迁移本机记录。清除网站数据或遗失旧密码可能导致本机内容无法恢复。原始下载文件由你自行保管。

**请勿往公开仓库提交讲义、原文 PDF、私有笔记或任何密钥。** 过去公开提交的内容不会因网站加密而隐藏。网站只提供本机导入。其他人仍能通过公开来源独立查询同样的研究。

## 测试

Python 3.11+ 和 Node 22+。本地依次运行 python3 -m unittest discover -s tests、python3 discover.py、python3 build.py --repo sunhuaicheng/papers、python3 build.py --demo、node tests/ui.mjs、node tests/lock.mjs。测试使用临时密码。dist、preview 和 discover.json 是明文中间产物，不能上传。只在 Actions 中用实际密钥运行最终的 node seal.mjs。
