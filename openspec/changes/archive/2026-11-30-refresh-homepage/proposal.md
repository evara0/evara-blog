# Proposal

## Why

首页访客需要快速看到站主的签名、最新技术文章和最近在做的事。

## What Changes

- 在首页顶部直接展示签名，可在签名前加上当天选用的一个心情表情。
- 在个人内容下方展示最近发布的两篇技术博客和最近一天的正在做便签。
- 标明文章和便签日期，并保留技术博客与正在做的完整栏目入口。
- 将签名、心情表情、便签与 Markdown 文章统一迁入根目录 `resources/`。

## Capabilities

### New Capabilities

### Modified Capabilities

- `blog-pages` 更新首页内容顺序、展示数量和签名位置。
- `daily-notes` 统一便签文件路径。
- `technical-articles` 统一 Markdown 文章及其相对配图的目录。

## Impact

变更涉及首页模板、样式、数据路径、内容维护说明和回归测试。已有文章和便签保留原文件名、格式及公开访问地址，心情表情使用独立日期文件。
