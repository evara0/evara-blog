# Proposal

## Why

站主希望在「正在做」个人面回顾博客建设过程。目前 Blog 主题默认出现在技术面，历史记录也需要按相同规则展示。

## What Changes

- 将新旧便签中的 Blog 主题及其正文自动归入个人面，兼容早期没有标题的个人 Blog 记录。
- 保留同日其他主题的分类和手动标记的优先级，保持原文与首页内容不变。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

- `daily-notes` 的最新便签和月历按新规则识别 Blog。

## Impact

涉及便签分类函数、接口回归测试和维护指南。复用现有按次读取逻辑，无需迁移文件或更改接口。
