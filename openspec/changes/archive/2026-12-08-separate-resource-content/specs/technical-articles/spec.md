## MODIFIED Requirements

### Requirement: 浏览文章

系统 SHALL 在 `/blog` 按日期倒序显示全部已发布 Markdown 和 HTML 技术文章的标题、摘要、日期及标签，空列表显示空状态。发布日期相同的文章 SHALL 沿用 slug 排序。实际文章 SHALL 不随源码交付。独立的 `/articles` SHALL 保留文章转盘和正文地址。

#### Scenario: 浏览列表
- **WHEN** 读者打开文章列表
- **THEN** 可通过真实链接进入各文章的独立正文页。

#### Scenario: 阅读迁移后的文章
- **WHEN** 使用者自行提供并发布技术文章
- **THEN** 读者可按文章链接阅读相应正文。

#### Scenario: 新检出项目
- **WHEN** 没有本地技术文章
- **THEN** 列表显示空状态，不包含个人文章。
