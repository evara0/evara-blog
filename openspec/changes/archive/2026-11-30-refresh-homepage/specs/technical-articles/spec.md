## MODIFIED Requirements

### Requirement: 本地文章与发布条件

系统 SHALL 从 `resources/articles/<slug>/index.md` 读取 YAML 元数据和正文，仅发布元数据有效、日期不晚于服务器当天且非草稿的文章。文章相对配图随文章目录存放。保存文件后刷新 SHALL 生效。

#### Scenario: 无效或未发布文章
- **WHEN** 文章缺少有效元数据、标记为草稿或日期为未来
- **THEN** 列表不显示该文章，正文及其资源不可访问。
