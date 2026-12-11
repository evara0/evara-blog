# Design

## Context

导航分布在静态页面和模板中，见闻内容由独立目录渲染。

## Goals / Non-Goals

保持栏目地址和现有内容来源；不合并目录或迁移正文。

## Decisions

沿用 `/blog` 与 `/articles`，分别呈现文章和见闻；同步更新导航、标题及返回入口。保留旧链接避免书签失效。

## Risks / Trade-offs

名称分散可能遗漏 → 检查全部页面及目录和正文的导航。
