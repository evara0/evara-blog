## 验证结果

- `openspec validate externalize-personal-content --strict` 通过。
- 清除测试进程中不完整的 Git 配置环境变量并关闭访问统计后，Python 全量测试 80 项通过；缓存版本调整后个人内容和页面测试重跑通过。
- `node --test tests/test_personal_interactions.cjs`：23 项通过。
- 浏览器检查个人介绍保留换行，地图可见，缺失到访文件时显示空状态，足迹请求使用 `/api/footprints`。
- 验证个人介绍及足迹路径均被 Git 忽略；旧的空静态 JSON 为现有发布工具保留，页面不再读取它。
- 月份精度更新后，页面与个人内容测试共 14 项通过；浏览器确认四段居住区间完整显示，地图四个城市均出现标记。OpenSpec 再次严格校验通过。
