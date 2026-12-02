# 技术文章规范

## Purpose

让维护者通过本地 Markdown 和 HTML 文件发布技术文章，读者能够浏览列表、直接阅读正文并访问文章资源。静态阅读无需浏览器脚本，互动 HTML 的脚本可按篇授权。

## Requirements

### Requirement: 本地文章与发布条件

系统 SHALL 从 `resources/articles/<slug>/index.md` 的 YAML 元数据或 `index.html` 的文档头读取文章信息。两种格式 SHALL 共用标题、摘要、日期和标签规则。指定日期晚于服务器当天、内容标记为草稿或元数据无效的文章 SHALL 不发布。两种文件同时存在时 SHALL 优先使用 Markdown。保存后刷新 SHALL 生效。

#### Scenario: 无效或未发布文章
- **WHEN** 文章缺少有效元数据、标记为草稿或日期为未来
- **THEN** 列表不显示该文章，正文及其资源不可访问。

#### Scenario: 发布独立 HTML 文件
- **WHEN** 维护者保存包含有效标题、日期和摘要的 `index.html`
- **THEN** 文章和 Markdown 一起参与目录与首页排序，使用同一正文路由。

### Requirement: 浏览文章

系统 SHALL 在 `/blog` 按日期倒序显示全部已发布 Markdown 和 HTML 技术文章的标题、摘要、日期及标签，空列表显示空状态。发布日期相同的文章 SHALL 沿用 slug 排序。两篇已公开的迁移文章 SHALL 与源码交付。独立的 `/articles` SHALL 保留文章转盘和原正文地址。

#### Scenario: 浏览列表
- **WHEN** 读者打开文章列表
- **THEN** 可通过真实链接进入各文章的独立正文页。

#### Scenario: 阅读迁移后的文章
- **WHEN** 读者打开两篇已迁移的公开文章
- **THEN** 正文保留原标题、摘要和段落，发布日期均为 2026-11-22。

### Requirement: 阅读正文

系统 SHALL 在 `/blog/<slug>` 提供无需脚本的正文阅读。Markdown SHALL 支持表格、代码块、图片和标题目录，原始 HTML 作为文字显示。独立 HTML 文档 SHALL 保留文档结构和样式，并在文章页隔离展示，提供直接打开文档的链接。

#### Scenario: Markdown 阅读
- **WHEN** 发布文章包含标题、表格、代码块和相对图片
- **THEN** 正文正确呈现且目录链接指向相应标题。

#### Scenario: HTML 阅读
- **WHEN** 访客在文章页阅读或直接打开已发布的 HTML 文档
- **THEN** 页面保留文档样式和相对配图。默认静态阅读，脚本仅可按篇核准，表单不运行。

### Requirement: 安全访问资源

系统 MUST 限制资源为所属已发布文章目录内的图片，以及 HTML 文章的 CSS 和正文文件。系统 MUST 拒绝目录穿越、符号链接逃逸、未支持的类型和缺失文件，并在 HTML 正文响应施加隔离策略。

#### Scenario: 请求私有文件
- **WHEN** 请求文章目录外的文件、私有文件或不属于发布格式的资源
- **THEN** 系统返回 404，不返回文件内容。

### Requirement: 按篇授权 HTML 脚本

系统 SHALL 从本地 `resources/html-script-allowlist.toml` 按 slug 读取内联脚本 SHA-256 哈希。只有发布的 HTML 文档与已核准哈希集合完整匹配且无外部脚本时，系统 SHALL 允许对应脚本在站内阅读和独立正文页的沙箱中运行。系统 SHALL 保持来源隔离、禁止表单及外部脚本。缺少或无法读取配置、授权值无效或脚本不匹配时 SHALL 静态展示。保存后刷新 SHALL 生效。

#### Scenario: 阅读已授权的互动文档
- **WHEN** 维护者给 Transformer 翻译文章登记完整的脚本哈希，访客打开正文
- **THEN** 可通过播放和单步操作查看动画，脚本不能访问外层博客页面。

#### Scenario: 其他文档或改动后的脚本
- **WHEN** 访客阅读未授权的文章，或授权文档的脚本变更后尚未重新登记
- **THEN** 文章正常静态展示，文档脚本不运行。
