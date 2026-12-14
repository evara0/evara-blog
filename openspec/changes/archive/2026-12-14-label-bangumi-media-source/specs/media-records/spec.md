## ADDED Requirements

### Requirement: Bangumi 来源链接文案

书影音卡片的有效来源网址主机名为 `bangumi.tv` 或 `bgm.tv` 时，链接 SHALL 显示「Bangumi」，无障碍名称 SHALL 包含 Bangumi 和作品标题。其他有效来源 SHALL 显示「来源」。链接 SHALL 使用记录中的原网址并沿用来源点击统计。

#### Scenario: 动漫卡片链接到 Bangumi

- **WHEN** 作品的来源是 `https://bangumi.tv/subject/389156`
- **THEN** 卡片下方显示可跳转到该地址的「Bangumi」链接，且无障碍名称包含 Bangumi 和作品标题。

#### Scenario: 其他来源

- **WHEN** 作品的有效来源网址使用其他主机名
- **THEN** 卡片下方显示「来源」并链接到该地址。

### Requirement: 卡片记录日期的显示顺序

书影音卡片有有效记录日期时 SHALL 显示该日期。卡片同时有短评时，日期 SHALL 位于短评区域下方。有来源链接时，日期 SHALL 位于链接上方。

#### Scenario: 动漫同时有短评、看完日期和来源

- **WHEN** 动漫记录包含短评、`2026-12-07` 的看完日期和 Bangumi 来源
- **THEN** 卡片按短评、`2026-12-07`、Bangumi 链接的顺序显示。
