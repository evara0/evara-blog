## ADDED Requirements

### Requirement: 资源目录与实际内容分离

共享仓库 SHALL 包含资源各类别目录的占位文件和格式示例，实际个人内容 SHALL 默认被 Git 忽略。README SHALL 描述各类别内容和文件格式。

#### Scenario: 新检出与添加内容
- **WHEN** 使用者检出项目并向资源目录添加实际内容
- **THEN** 类别目录存在且实际内容不进入普通 Git 添加候选。
