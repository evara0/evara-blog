## Why

源码仓库包含实际个人文章和图片，不符合网站框架与个人内容分离的目标。

## What Changes

- 移除两篇技术文章及另外两篇图文文章和配图，不改写 Git 历史。
- 将图文文章目录和图片入口迁至 resources，空目录可以正常运行。
- 交付各资源类别的占位目录，忽略实际内容并说明格式和用途。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

- `technical-articles`: 技术文章不再随源码交付。
- `articles-carousel`: 图文目录与图片从本地资源读取，不交付个人文章。
- `repository-local-boundary`: 资源目录只跟踪占位文件和示例。

## Impact

影响资源目录、Git 忽略规则、文章读取与图片路由、README 和测试；现有个人文章链接在内容删除后不再显示。
