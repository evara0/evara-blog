## MODIFIED Requirements

### Requirement: 个人站名与文件签名

系统 SHALL 在首页和正在做的导航及浏览器标题使用 `EVARA'S BLOG`。页面每次请求 SHALL 从 `resources/signatures/YYYY-MM-DD.txt` 读取服务器当天的签名。首页顶部直接展示签名，其他页面在页尾展示，支持 UTF-8 BOM、多行和 HTML 纯文本展示。当天文件缺失、空白、不可读取或编码无效时 SHALL 省略签名。格式示例 SHALL 保留在 `resources/examples/`，实际签名由使用者维护。

#### Scenario: 更新签名
- **WHEN** 用户修改当天签名文件并刷新页面
- **THEN** 首页顶部或其他页面页尾显示新签名及其换行。

#### Scenario: HTML 纯文本
- **WHEN** 当天签名包含 HTML 标记
- **THEN** 页面将标记显示为文字。

#### Scenario: 无有效签名
- **WHEN** 当天签名文件缺失、空白、不可读取或编码无效
- **THEN** 页面省略签名，其他内容和导航正常可用。

#### Scenario: 每日轮换
- **WHEN** 多个日期的签名同时存在，服务器日期变化后访问页面
- **THEN** 页面只展示访问当天的签名。首页的心情表情使用同一个日期。
