# Paper Shelf v3.0 配图精读

原始项目 [Hronrad/literature-to-lecture](https://github.com/Hronrad/literature-to-lecture/tree/831d6f0dde52be9a88af8cbdea5ad5f9ad96a59f)。保留原参考资料与核查脚本。新增单篇中文精读、独立 HTML 和 PDF 配图交接与图表清单。请与同目录下的 publish-lecture v3.0 配套使用。书架预设页数，其他场景按原版询问。

# Literature to Lecture · 从文献到讲义

将科学文献整理为忠于原文的教学讲义、单篇论文导读或综述，默认交付配图 PDF，并保留可编辑源文件。更适合人工智能、计算机科学、物理等理科与技术领域，但不限于这些领域。

- 获取并核查全文，保留可追溯来源。
- 根据读者基础补齐先修概念，用可手算的例子讲清方法。
- 对照论文和实现证据，按领域惯例绘制架构图。
- 检查原文覆盖、读者理解和文档排版。

**使用：** 将本技能添加到支持技能指令的助手中，提供论文或主题，可同时说明页数、读者基础和范围。未指定页数时，技能优先询问页数范围。详见 [SKILL.md](SKILL.md)。

---

Turn scientific papers into source-faithful lectures, single-paper handouts, and surveys as illustrated PDFs with editable sources by default. Best suited to science and technical fields such as artificial intelligence, computer science, and physics, but not limited to them.

- Retrieve and inspect full texts with traceable sources.
- Teach prerequisites in context and explain methods with worked examples.
- Draw architecture figures using field conventions and verified implementation details.
- Check source coverage, reader comprehension, and document layout.

**Use:** Add this skill to an assistant that supports skill instructions, provide a paper or topic, and share the page budget, audience, and scope if known. The skill asks about the page range first if it is unspecified. See [SKILL.md](SKILL.md).

附带 Python 3 文献记录核查脚本；它检查证据记录，不证明科学结论正确或文献覆盖穷尽。  
Includes a Python 3 corpus audit script; it checks evidence bookkeeping, not scientific correctness or exhaustive coverage.
