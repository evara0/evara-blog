## Why

首次打开首页时，卷带、书页和拱窗插画下载较晚，文字先显示在空白区域。

## What Changes

- 让浏览器提前发现首页插画，按区块同步显示底图与文字。
- 为三张纸笺插画提供无损 WebP，减少首次加载的传输量。
- 资源失败或长时间未返回时恢复文字，保留原有布局和导航。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

- `curtain-site-style` 补充首页插画加载和异常时的阅读体验。

## Impact

仅限首页静态资源、模板及测试。
