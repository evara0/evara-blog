## MODIFIED Requirements

### Requirement: 日期文件作为便签来源

系统 SHALL 从 `resources/notes/` 中读取 UTF-8 编码的 `YYYY-MM-DD.txt` 文件，并将文件名中的日期作为便签日期。系统 SHALL 忽略无效日期命名的文件。

#### Scenario: 有效便签

- **WHEN** `resources/notes/2026-09-23.txt` 包含文本
- **THEN** 系统将其作为 2026-09-23 的便签返回。

#### Scenario: 无效文件名

- **WHEN** 目录中存在 `today.txt` 或不存在的日期命名文件
- **THEN** 系统不将这些文件显示为便签。
