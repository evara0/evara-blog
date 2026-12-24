# Spec Delta

## MODIFIED Requirements

### Requirement: 个人简介与足迹

个人页 SHALL 按个人介绍、个人项目、足迹地图和时间线的顺序展示内容。个人页 SHALL 从 `resources/personal/` 中读取文件名为有效 `YYYY-MM-DD.txt` 的日期最新的 UTF-8 文件，以纯文本展示完整个人介绍并保留换行。个人足迹时间线及地图到访点 SHALL 从 `resources/footprints/visits.json` 的数组读取，仅展示已确认的足迹。个人内容文件 SHALL 不纳入 Git，缺失、空或不可读时 SHALL 显示相应状态；原有地图、导航和交互保持可用。

#### Scenario: 查看个人页
- **WHEN** 访客进入 `/me` 且存在多个日期介绍文件
- **THEN** 显示最新有效日期的介绍，接着显示项目画廊或暂无项目提示，再显示足迹地图和时间线或相应状态。

#### Scenario: 文件更新
- **WHEN** 更新最新介绍文件或到访 JSON 并刷新页面
- **THEN** 新内容生效，无需修改应用代码或重启。

#### Scenario: 内容不可读取
- **WHEN** 介绍文件缺失、为空、不可读或到访 JSON 不能解析
- **THEN** 页面显示合适状态，其他内容和地图仍可访问；介绍中的 HTML 字符以文字展示。

#### Scenario: 记录按月表示的居住经历
- **WHEN** 一条足迹只有年月，日期使用 `YYYY-MM`，短记包含原始居住起止月份
- **THEN** 时间线及地图展示该记录与完整的月份区间，不虚构具体日期；已有 `YYYY-MM-DD` 记录继续正常显示。

#### Scenario: 旧宇宙控件
- **WHEN** 访客进入 `/me`
- **THEN** 页面不显示宇宙探索控件。
