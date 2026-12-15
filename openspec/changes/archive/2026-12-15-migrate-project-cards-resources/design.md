# Design

## Context
项目卡目前随源码跟踪，资源目录可通过环境变量指定。

## Decisions
应用只读取资源根目录的 project_cards.json。已有配置通过复制迁移，遇到目标文件时保留已有内容。仓库保留虚构示例供新环境使用。