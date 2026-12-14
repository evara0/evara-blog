# Proposal

## Why

按类别整理本地文章，保持文章网址和资源稳定，并以目录作为分类依据。

## What Changes

- 支持英文分类目录与 JSON 类别映射，目录优先决定文章类别。
- 兼容旧平铺和旧目录文章；拒绝有歧义的重复 slug。
- 保持资源和脚本授权按 slug 查找，并提供非覆盖迁移与验证。
- 更新文章处理 skill 和使用说明。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

- `technical-articles`：增加分类目录读取和迁移。

## Impact

文章读取、分类配置、资源迁移、测试、维护文档和本地文章处理 skill。
