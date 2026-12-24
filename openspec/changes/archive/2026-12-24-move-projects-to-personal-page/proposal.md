# Proposal

## Why

访客阅读个人介绍后可以直接查看站主的作品，再往下浏览足迹。独立项目页和对应导航入口可以移除。

## What Changes

- 将原项目画廊放到个人介绍与足迹地图之间，保留配置、空状态和交互。
- 全站移除个人项目导航，两个旧入口均重定向到 `/me#projects`。
- 首页保留帘幕下的悬挂纸签，其他页面采用纯文字导航和细下划线。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

- `blog-navigation` 将独立项目页改为个人页内的画廊，兼容原地址。
- `blog-pages` 首页及跨页导航改为六项。
- `articles-carousel` 见闻目录同步六项导航。
- `personal-page` 明确介绍、项目、足迹的顺序。

## Impact

影响 FastAPI 路由、页面模板、画廊样式、测试及文档。配置文件和足迹数据保持不变。
