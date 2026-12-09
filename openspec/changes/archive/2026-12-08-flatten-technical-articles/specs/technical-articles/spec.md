# Spec Delta

## MODIFIED Requirements

### Requirement: 本地文章与发布条件

系统 SHALL 支持 `resources/articles/YYYY-MM-DD-<slug>.md` 和 `.html` 平铺正文，日期前缀 SHALL 与元数据日期一致。Markdown 和 HTML SHALL 支持 YAML front matter 的标题、摘要、日期、标签和类别；类别 SHALL 对应配置的 JSON 大类。旧目录格式 SHALL 兼容读取。指定日期晚于服务器当天、内容标记为草稿或元数据无效的文章 SHALL 不发布。两种文件同时存在时 SHALL 优先使用 Markdown。保存后刷新 SHALL 生效。

#### Scenario: 无效或未发布文章
- **WHEN** 文章缺少有效元数据、标记为草稿或日期为未来
- **THEN** 列表不显示该文章，正文及其资源不可访问。

#### Scenario: 发布独立 HTML 文件
- **WHEN** 维护者保存包含有效标题、日期和摘要的 HTML 文件
- **THEN** 文章和 Markdown 一起参与目录与首页排序，使用同一正文路由。

#### Scenario: 平铺文件和类别
- **WHEN** 维护者在文章根目录保存带日期前缀和有效类别的正文
- **THEN** 文章可在原 slug 路由阅读，并按类别筛选。

## ADDED Requirements

### Requirement: 安全迁移本地文章

系统 SHALL 提供非破坏式迁移方法，将旧正文转换为带日期前缀的文件，保留类别、文章资源、正文链接和 HTML 脚本授权所需内容，并在冲突时停止而不覆盖已有文件。

#### Scenario: 迁移已有文章
- **WHEN** 维护者迁移带资源的旧文章
- **THEN** 可在隔离目标验证新文件和资源，旧正文地址及资源链接继续有效。
