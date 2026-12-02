# Design

## Context

首页页眉已经包含站名链接和七项站内主导航。

## Goals / Non-Goals

提供可识别的仓库入口，维持首页页眉布局与站内导航顺序。

## Decisions

- 独立链接使用项目远端仓库的网页地址。页眉使用响应式网格，桌面端将图标放在「个人」后，手机端将图标放在与站名同一行的最右侧。
- 在项目中保存 Octicons 的 GitHub 图标与许可证。用 CSS 实现一次短动画和交互反馈，响应减少动态效果偏好。 [图标来源](https://github.com/primer/octicons/blob/35b70b19ae02abf88ae6d91af1e523ac44b9d9eb/icons/mark-github-16.svg)

## Risks / Trade-offs

图标保留触控区域。键盘焦点以图标下方短线提示。手机端导航占下一整行，以便按原间距展示或换行。
