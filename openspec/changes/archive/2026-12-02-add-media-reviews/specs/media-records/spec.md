## ADDED Requirements

### Requirement: 书影音长评页面

书影音记录 SHALL 支持可选的 `review`，以小写字母、数字和连字符组成的标识关联 `resources/media/reviews/<slug>.md`。有有效正文时，卡片 SHALL 在短评右侧显示有可访问名称的箭头，无短评时仍提供入口。长评页 SHALL 在 `/records/media/reviews/<slug>` 展示作品名、渲染后的 Markdown 和返回栏目入口。原始 HTML SHALL 作为文字显示。

#### Scenario: 浏览长评
- **WHEN** 访客点击有长评作品的箭头，或直接打开长评地址
- **THEN** 访客看到作品与长评正文，可返回书影音，主导航标识书影音为当前栏目。

#### Scenario: 不可用长评
- **WHEN** 文件缺失、为空、无法读取、越出长评目录，或没有作品引用它
- **THEN** 卡片省略箭头，直接访问不可用的长评地址返回 404，其他卡片可浏览。

#### Scenario: 编辑长评
- **WHEN** 维护者修改有效的 Markdown 文件并刷新长评页
- **THEN** 页面呈现更新后的正文，无需重启服务。
