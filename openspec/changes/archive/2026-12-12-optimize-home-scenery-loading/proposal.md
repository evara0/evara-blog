## Why

首页在本地测得 LCP 为 4.06 秒，候选元素为窄屏前景层。各幕景层共用约 561 KiB 的 WebP，浏览器从外部样式表发现这张图。

## What Changes

- 在窄屏初始 HTML 提前请求幕景图，并减小窄屏和桌面首屏图片的传输量。
- 保留幕景构图、滚动展开和减少动态效果设置。
- 在固定的冷缓存条件下比较窄屏和桌面的 LCP、图片请求时机和传输量。

## Capabilities

### New Capabilities

### Modified Capabilities

- `curtain-site-style` 支持首页响应式幕景资源和提前加载。

## Impact

涉及首页 HTML、幕景样式和本地图片文件。
