# Design

## Context

现有文章既包含 Markdown 也包含完整 HTML，部分有本地资源和脚本授权；线上本地内容不由 Git 管理。

## Goals / Non-Goals

**Goals:** 正文平铺、按文件元数据分类、保留已有链接并支持安全迁移。

**Non-Goals:** 自动合并、部署或覆盖运行中服务的内容。

## Decisions

文件命名为 `YYYY-MM-DD-slug.md/html`，URL 继续使用不含日期的 slug。HTML 可带 YAML front matter，读取时去除 front matter 后再交给沙箱。资源放在 `assets/<slug>/`，旧路径保留兼容。旧目录继续读取，迁移脚本先复制到独立目标并验证，不原地删除。

## Risks / Trade-offs

- 同 slug 的多个平铺文件造成歧义 → 视为冲突，不随意选择。
- 当前服务尚使用旧代码 → 隔离迁移并等待用户授权切换，避免中断。
