## MODIFIED Requirements

### Requirement: 独立博客主页

系统 SHALL 在 `/` 提供博客主页，保留站点名称和七项主导航。主内容 SHALL 依次展示可用签名、最多两篇已发布的 Markdown 技术文章、最近一天的正在做。文章 SHALL 按现有发布顺序倒序展示标题、摘要、日期、标签和正文链接。正在做 SHALL 展示不晚于服务器当天的最新便签及日期，并链接到 `/now`。首页 SHALL 直接渲染内容，保留简洁布局，并省略完整便签日历、大幅站点介绍及其标识。

#### Scenario: 访问主页
- **WHEN** 用户直接打开 `/`
- **THEN** 顶部直接显示可用签名及可选的心情表情，下方依次显示最多两篇技术文章和最近一条正在做便签。

#### Scenario: 没有便签或接口失败
- **WHEN** 没有可展示的便签，或便签无法读取
- **THEN** 正在做区域显示相应状态，导航与栏目入口仍可用。

#### Scenario: 没有文章
- **WHEN** 没有符合发布条件的文章
- **THEN** 首页显示文章空状态，正在做入口和导航仍可用。

### Requirement: 便签接口与内容兼容

系统 SHALL 保持 `/api/current` 与 `/api/notes?month=YYYY-MM` 的返回结构、日期筛选、排序及无效月份校验行为，并从 `resources/notes/` 读取日期命名的 UTF-8 文本便签。便签文本 SHALL 作为文字展示，不执行其中的 HTML。

#### Scenario: 已有内容无需迁移
- **WHEN** 已有日期命名的便签放入 `resources/notes/` 后，用户访问 API 和 `/now`
- **THEN** 返回与展示原有便签，HTML 字符作为文字呈现，文件内容无需转换。

#### Scenario: 无效月份
- **WHEN** 请求 `/api/notes?month=2026-13`
- **THEN** 返回 HTTP 422。

### Requirement: 个人站名与文件签名

系统 SHALL 在首页和正在做的导航及浏览器标题使用 `EVARA'S BLOG` 站名。签名 SHALL 从 `resources/signature.txt` 读取，首页顶部直接展示内容，其他页面在页尾展示。每次请求 SHALL 重新读取签名，支持 UTF-8 BOM、多行和 HTML 纯文本展示。文件缺失、空白、读取失败或编码无效时 SHALL 省略签名。项目 SHALL 在 `resources/examples/` 保留格式示例，实际签名由使用者维护。

#### Scenario: 更新签名
- **WHEN** 用户修改 `resources/signature.txt` 并刷新页面
- **THEN** 首页顶部或其他页面页尾显示新签名及换行。

#### Scenario: HTML 纯文本
- **WHEN** 签名包含 HTML 标记
- **THEN** 页面将标记显示为文字。

#### Scenario: 无有效签名
- **WHEN** 签名缺失、空白、不可读取或编码无效
- **THEN** 页面省略签名，其他内容和导航正常可用。

## ADDED Requirements

### Requirement: 签名前的心情表情

首页 SHALL 按服务器当天日期读取 `resources/moods/YYYY-MM-DD.txt` 中的一个 UTF-8 心情表情，并在签名首行前展示。签名区域 SHALL 仅显示具体签名及可用表情。文件修改后刷新 SHALL 生效。当天表情缺失、无效或读取失败时 SHALL 仅显示签名。签名缺失时 SHALL 省略整个区域。

#### Scenario: 当天与其他日期同时存在
- **WHEN** 存在当天、以往和未来的心情文件
- **THEN** 首页只在签名前展示当天的一个表情。

#### Scenario: 当天没有心情
- **WHEN** 仅有其他日期的心情文件
- **THEN** 首页直接显示签名。
