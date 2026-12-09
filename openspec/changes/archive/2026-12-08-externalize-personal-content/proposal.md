## Why

个人介绍写在页面模板中，到访记录放在源码静态目录，更新个人内容需要修改应用文件。

## What Changes

- 个人页从 `resources/personal/` 中读取最新日期命名的 UTF-8 文本作为介绍。
- 足迹到访记录从 `resources/footprints/visits.json` 读取；保留地图和交互。
- 个人内容不纳入 Git，提供样例和维护说明；缺失或读取失败时给出清晰状态。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

- `personal-page`: 个人介绍和足迹的数据来源改为本地资源文件。

## Impact

影响个人页、足迹读取、资源忽略规则、说明文档和测试；现有地图地理数据和站点路由保留。
