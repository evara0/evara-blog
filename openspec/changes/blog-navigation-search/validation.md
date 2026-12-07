# Agent 验收记录

- 版本：`codex/blog-navigation-search`，基线 `523edfb070ed5e749b43abeaf0e57b3b8468d311`，包含本次未提交改动。
- 环境：Windows，本地 FastAPI 服务，使用独立临时资源目录中的虚构 Markdown 文章；Python 依赖复用 `E:/evara-blog/.venv`。没有使用线上服务或真实私人文章。
- 真实路由测试：Python unittest 49 项，48 项通过、1 项跳过；跳过的书影音封面符号链接测试因 Windows 权限不足，非本次博客功能。包含 Markdown、HTML、草稿和资源规则等既有测试，以及组合筛选、排序、空结果和旧锚点测试。
- JavaScript 测试：Node 测试 24 项通过。`openspec validate blog-navigation-search --strict` 通过；规范校验不代表功能验收。
- 浏览器：本地服务检查桌面及 390×844 窄视口；验证组合筛选、URL、前进后退恢复、筛选在列表上方及无横向溢出。测试数据为虚构内容。
- 未覆盖：线上部署、真实私人内容和跨浏览器人工验证；禁用脚本的旧锚点回退通过服务端输出与样式检查，未在禁用脚本浏览器实测。
