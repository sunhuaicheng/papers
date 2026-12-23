# Paper Shelf · 指定论文精读书架

在 Biomni Web 指定一篇论文，使用原版 [literature-to-lecture](https://github.com/Hronrad/literature-to-lecture/tree/831d6f0dde52be9a88af8cbdea5ad5f9ad96a59f) 精读。用附带的 publish-lecture 整理成中文网页讲义，默认下载到本机，或明确选择公开并借助 Biomni 的 GitHub 连接器写入 [sunhuaicheng/papers](https://github.com/sunhuaicheng/papers)。GitHub Actions 只构建书架和部署 Pages，不会调用 Biomni API 或自动搜索新论文。

## 打开书架

[在线书架](https://sunhuaicheng.github.io/papers/) · [讲义目录](papers/) · [构建记录](https://github.com/sunhuaicheng/papers/actions)

首次启用时，在 [Pages 设置](https://github.com/sunhuaicheng/papers/settings/pages) 将 Source 选择为 **GitHub Actions**，再到 [Build reading shelf](https://github.com/sunhuaicheng/papers/actions/workflows/pages.yml) 点 Run workflow，分支选 main。以后提交讲义会自动构建，无需手工更新目录。

本仓库公开。所有提交过的文件都可能保留在 Git 历史里，包括构建未通过的文件。请勿提交原论文、内部项目笔记、密钥或受限材料。

## 自己阅读

书架网站公开，默认“仅本机”。完成下面的技能配置后，点 **添加文献**，复制指令到 Biomni Web 并附上论文。下载生成的 JSON，在 **添加文献 → 导入本机讲义** 中选择文件。网页不会把这份文件提交到 GitHub。仅本机模式无需设置 GitHub 连接器。打开本机讲义后可在阅读页移除。

文件保存在当前浏览器的网站存储中，没有跨设备同步，也没有加密或登录保护。共用设备上的其他使用者可能读到。请保留下载的 JSON 备份，清除网站数据会删除本机记录。Biomni 处理论文时仍使用其云服务和账户额度。

## 配置 Biomni Web

1. 从原作者仓库[下载本次核对过的版本](https://github.com/Hronrad/literature-to-lecture/archive/831d6f0dde52be9a88af8cbdea5ad5f9ad96a59f.zip)，解压，保留 SKILL.md、references 和 scripts。原仓库未标明开源许可证，本包不再分发其源码。
2. 打开 [Biomni Web](https://biomni.phylo.bio/) 的 Skills → New skill → Upload skill。分别上传原版技能根目录和[本仓库](https://github.com/sunhuaicheng/papers/archive/refs/heads/main.zip) 解压后的 biomni/publish-lecture 文件夹。创建专门的论文项目，在项目设置的 Auto attached skills 中添加这两项。只对新任务生效。
3. 仅公开发布需要此步。在 Settings → Connectors 中连接 GitHub。用对 sunhuaicheng/papers 有写权限的账号授权。尽可能限于该仓库，检查 Tools 中能列目录、读取文件、创建和更新文件。若连接器呈灰色或没有文件写入工具，需由工作区管理员开放后再用。只在连接器授权界面处理凭证。
4. 新建任务，附上 PDF 或指定 DOI。可从网页“添加文献”复制指令。按钮只生成指令，无需把凭证放进网页。示例首次试跑如下。

> 请用 literature-to-lecture 精读我附上的一篇论文，给熟悉机器学习的研究者写约 6–10 页中文配图讲义，可按覆盖需要加页。核对原文和配图后，用 publish-lecture 整理完整网页讲义。这次只给我查看待发布的 JSON，不提交。

确认内容适合公开后，可在同一任务继续说

> 请用 publish-lecture 将这份讲义通过 GitHub MCP 公开提交到 sunhuaicheng/papers 的 main 分支。回读核对并返回 commit 链接。不要上传原始 PDF 或私人材料。

此后可在“添加文献”中切换到“公开发布到 GitHub”，复制对应指令。如果 Biomni 缺少写入权限，可把它输出的 JSON 放进 GitHub 的 papers/ 目录，提交后会自动重新构建。连接器是否支持文件写入、是否逐次授权，取决于你的工作区设置。

## 文件约定与排查

- 每篇一份 `papers/<slug>.json`。请参考 [字段说明](biomni/publish-lecture/SKILL.md) 和 [演示数据](examples/esmfold.json)。示例均为人工编写的短导读，演示日期用于排序，未经过 Biomni 原文精读。示例 status 为 demo，正式记录只接受 ready。
- 若需展示有权公开的配图讲义，可将导出的 PDF 与 JSON 同名放在 papers/，网页会自动显示 PDF 链接。只接受头部以 %PDF- 开头且不大于 50 MB 的文件。该检查不能确认文件内容或版权。默认 PDF 留在 Biomni，网页也能通过浏览器打印为 PDF，版式与原始配图版不同。
- 网页使用纯文本和 Unicode 公式，不执行正文中的 HTML，不加载第三方脚本。分享阅读链接可用 `https://sunhuaicheng.github.io/papers/#<slug>`。收藏仅保存在当前浏览器。
- 不合规的 JSON、重复的规范链接和非 ready 记录会让构建失败，旧页面保持不变。构建校验只负责格式，不会验证论文结论。修正出错文件后重新提交。请勿把草稿提交到公开仓库。
- 本地预览运行 `python build.py --demo`，打开 preview/index.html。正式构建运行 `python build.py --repo sunhuaicheng/papers`，打开 dist/index.html。运行 `python -m unittest discover -s tests` 测试数据校验。生成两个版本后可用 Node.js 运行 `node tests/ui.mjs`，这是离线 DOM 模拟测试。
- 该模板将所有讲义一次性编入首页。积累到几百篇长讲义后，建议改为分文件按需加载。

[Biomni 技能说明](https://docs.biomni.phylo.bio/features/skills-and-capabilities) · [连接器设置](https://docs.biomni.phylo.bio/features/connectors) · [GitHub Pages 工作流](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
