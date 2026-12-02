# Proposal

## Why

技术博客的旧文章和新文章目前使用不同的内容入口。移除旧 JSON 目录，并让已有的静态 HTML 文档也能进入常规发布流程。

## What Changes

- 将两篇旧技术文章按 2026-11-22 迁入 Markdown，保留原标题、摘要、正文和 slug。
- 技术博客从 Markdown 和 HTML 生成统一目录，旧锚点保留兼容入口。
- HTML 文档在文章页隔离展示，保留同目录的配图和 CSS。
- 维护者可按篇授权内联脚本，让获准的 HTML 文档在沙箱内提供交互。
- 新打开量由独立正文页统计，保留已记录的历史数据。

## Capabilities

### New Capabilities

### Modified Capabilities

- `technical-articles` 统一技术文章的发布、目录与旧链接。
- `blog-pages` 让两种已发布的技术文章共同参与首页排序。
- `blog-navigation` 将技术博客统一为目录到独立正文的导航。
- `visit-analytics` 已迁移文章按独立正文页统计。

## Impact

涉及技术博客数据、模板、旧链接兼容、访问统计和发布说明。独立的文章转轮栏目继续使用现有目录数据。
