## 验证结果

- `openspec validate unify-curtain-site --strict` 通过。
- 清除测试进程中不完整的 Git 配置环境变量并关闭访问统计后，`uv run --frozen python -m unittest discover -s tests`：77 项通过。
- 浏览器检查桌面和 375×667 手机首页、滚动展开和正在做页面；导航、内容和空状态可见。
- `git diff --check` 通过。
