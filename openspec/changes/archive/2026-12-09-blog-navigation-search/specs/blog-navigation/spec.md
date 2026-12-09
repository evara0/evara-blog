# Spec Delta

## ADDED Requirements

### Requirement: 技术博客筛选

`/blog` SHALL 默认按发布日期倒序和同日 slug 顺序展示全部已发布文章，并提供关键词、大类和年份组合筛选。关键词 SHALL 匹配标题、摘要或标签；大类选项和默认类别 SHALL 来自 JSON 配置，文章归属 SHALL 使用 front matter 的 `category`，缺少时使用默认类别并忽略旧 JSON slug 映射。年份选项 SHALL 来自已发布文章，已有标签筛选地址 SHALL 继续有效。筛选状态 SHALL 可通过地址分享并通过浏览器历史恢复。

#### Scenario: 组合筛选
- **WHEN** 读者输入关键词并选择标签和年份
- **THEN** 仅显示同时满足条件的文章，保留标题、摘要、日期及标签。

#### Scenario: 即时选择
- **WHEN** 读者点击文章大类、选择年份或排序
- **THEN** 结果立即更新，无需点击应用按钮；已选大类以强调样式呈现，并可单独移除筛选条件。

#### Scenario: 配置文章大类
- **WHEN** 维护者编辑 JSON 中的大类列表、默认大类或文章 front matter 的 `category` 并刷新
- **THEN** 页面按配置展示大类和文章类别；未填写 `category` 时归入默认大类，即使旧 JSON slug 映射指定了其他类别。

#### Scenario: 空结果和清除
- **WHEN** 筛选没有匹配文章
- **THEN** 显示无匹配提示并可清除筛选；没有已发布文章时显示暂无文章。

#### Scenario: 响应式及兼容
- **WHEN** 读者在窄屏浏览或打开旧文章锚点
- **THEN** 筛选位于列表上方且无横向溢出，旧锚点仍能进入或定位文章。
