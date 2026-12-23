# Proposal

## Why

长文章滚动后，正文前的目录随页面离开视野。读者切换章节或返回文章开头时，需要反复向上滚动。

## What Changes

- 在文章阅读页固定显示回到顶部入口，一次操作即可回到页首。
- 宽屏左侧常驻章节目录，窄屏左侧保留可展开的目录入口。长目录可独立滚动。
- 支持 Markdown 和隔离展示的 HTML，保留原有书签、静态阅读和脚本授权。没有章节时隐藏空目录。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

- `technical-articles` 在站内正文页提供随时可用的章节定位和回顶操作。

## Impact

涉及 /blog/<slug> 的正文模板、样式、阅读交互、HTML 章节提取及测试。保持文章列表、见闻栏目、原始文章文件及独立 HTML 访问方式不变。
