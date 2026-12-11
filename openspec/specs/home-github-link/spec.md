# 站点 GitHub 入口规范

## Purpose

在博客首页和各导航页的站名旁提供可访问的 GitHub 个人主页入口，使桌面及窄屏访客能够使用指针或键盘访问站主的公开主页。

## Requirements

### Requirement: 首页 GitHub 入口

首页及各导航页 SHALL 紧跟 `EVARA'S BLOG` 站名提供一个 GitHub 图标链接。沿用内页页眉的详情页 SHALL 同样在站名后提供入口。图标大小 SHALL 随站名字号变化，首页图标的视觉高度 SHALL 接近站名文字。入口以图标呈现，指向 `https://github.com/evara0`，提供无障碍名称并支持键盘访问及窄屏显示。

#### Scenario: 访问 GitHub 主页
- **WHEN** 访问者选择站名旁的 GitHub 链接
- **THEN** 浏览器导航到 `https://github.com/evara0`。

#### Scenario: 导航页站名与图标
- **WHEN** 访问者打开任一导航页
- **THEN** 页眉的站名链接返回首页，紧随其后的 GitHub 图标是独立链接，栏目主标题区域保持原样。
- **AND** 图标与站名的相对视觉高度、字后间距和基线对齐参照首页，并随站名字号缩放。

#### Scenario: 首页标题与图标对齐
- **WHEN** 访问者查看首页的站点标题
- **THEN** 图标与站名位于同一行且视觉高度接近。

#### Scenario: 窄屏或键盘访问
- **WHEN** 访问者使用窄屏或键盘浏览公开页面
- **THEN** 链接可见、可聚焦且不会导致页面水平溢出。
