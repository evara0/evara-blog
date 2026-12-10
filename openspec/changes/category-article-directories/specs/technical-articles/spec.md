# Spec Delta

## ADDED Requirements

### Requirement: 分类目录中的文章

系统 SHALL 根据分类 JSON 中的英文目录映射读取分类目录中的日期前缀文章，以目录映射为分类依据，忽略文章元数据中的类别。文章 slug、资源路径和 HTML 授权 SHALL 保持不变，旧格式 SHALL 继续可读。

#### Scenario: 目录类别优先
- **WHEN** 分类目录中的文章缺少类别或元数据类别与目录不同
- **THEN** 文章按目录映射类别显示。

#### Scenario: 重复文章标识
- **WHEN** 不同文章位置使用相同 slug
- **THEN** 系统不发布有歧义的文章及其资源。

#### Scenario: 未配置目录
- **WHEN** 文件位于未配置的分类目录
- **THEN** 文章不被发布。

#### Scenario: 迁移后的原链接
- **WHEN** 合法文章移入分类目录且保留 slug
- **THEN** 原正文链接、配图以及 HTML 授权继续生效。
