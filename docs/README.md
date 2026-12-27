# OpenCode 配置与安全技能仓库

本仓库同步 OpenCode 的跨平台配置、技能、插件、知识库与初始化脚本。

## 仓库结构

```
agent-dotfiles/
├─ skills/                      # 技能库（根索引 skills/INDEX.md → indexes/ 三个中间页）
│  ├─ platform-specific/        # 按平台分类
│  ├─ framework-specific/       # 按框架分类
│  └─ function-specific/        # 按功能域分类
├─ skills-archive/              # 归档技能（移动非删除）
├─ knowledge/                   # 知识库
├─ scripts/                     # 维护脚本（含 hooks/pre-push）
├─ platforms/                   # 平台特定配置
├─ plugin/                      # 插件（自动发现）
├─ design-systems/              # 设计系统
├─ opencode.base.jsonc          # 基础配置（跨平台）
├─ AGENTS.md                    # 全局工作规则
├─ README.md                    # 总览
└─ QUICKSTART.md                # 快速开始
```

完整说明见 [`../README.md`](../README.md)。

## 快速开始

- Windows：`powershell -ExecutionPolicy Bypass -File .\setup.ps1`
- Linux/macOS：`bash setup.sh`

## 安全规则

本仓库包含 `ai-safety-sop` 技能，提供四层漏斗模型与不可逆操作阻断规则。

如需立即应用到本机：
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\init-security.ps1
```

验证：
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\validate-security.ps1
```
