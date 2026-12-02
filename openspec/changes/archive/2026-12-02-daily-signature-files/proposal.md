# Proposal

## Why

签名每天轮换，日期文件可以保留往日签名，并允许提前写好以后要展示的内容。

## What Changes

- 从 `resources/signatures/YYYY-MM-DD.txt` 读取服务器当天的签名。
- 将现有本地签名保存到对应日期，沿用首页和其他页面的签名位置。

## Capabilities

### New Capabilities

### Modified Capabilities

- `blog-pages` 更新签名来源及日期选择规则。

## Impact

涉及签名读取、资源目录的 Git 忽略规则、维护说明和回归测试。
