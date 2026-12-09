# 首页 GitHub 入口规范

## Purpose

为访客在博客首页提供清楚、可访问的 GitHub 个人主页入口，使桌面及窄屏用户能够使用指针或键盘访问站主的公开主页。

## Requirements

### Requirement: 首页 GitHub 入口

首页 SHALL 在站点标题右侧提供 GitHub 图标，不显示地址文字；图标链接指向 `https://github.com/evara0`，提供无障碍名称，并支持键盘访问及窄屏显示。

#### Scenario: 访问 GitHub 主页
- **WHEN** 访问者在首页选择 GitHub 链接
- **THEN** 浏览器导航到 `https://github.com/evara0`。

#### Scenario: 窄屏或键盘访问
- **WHEN** 访问者使用窄屏或键盘浏览首页
- **THEN** 链接可见、可聚焦且不会导致页面水平溢出。
