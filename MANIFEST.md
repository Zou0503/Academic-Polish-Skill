# 交付清单（MANIFEST）

赛题：写作02｜学术语言润色（product-arena-02-7051d92d）｜ 打包日期：2026-12-07

| 赛题要求的材料 | 本包位置 | 说明 |
|---|---|---|
| Skill 本体 | `skill/SKILL.md` | 含用途、三条硬规则（最小编辑/限定强度守恒/数据引用保护）、工作流程、输出结构、异常处理、预算与限制；无任何真实论文原文或预写答案 |
| 运行必需的脚本与资源 | `skill/scripts/`（3 个，Python 3 纯标准库）、`skill/assets/`（限定词词表、输出模板） | 版本与依赖见 USAGE.md 第 2 节；总量约 39 KB，满足 ≤50 文件 / ≤2 MB |
| 规则与模式详表 | `skill/references/editing-rules.md`、`skill/references/output-schema.md` | 修改类型 taxonomy、守恒判定、异常处理矩阵、字段一致性约束 |
| 使用与方法说明 | `USAGE.md` | 调用步骤、输入输出、关键方法、适用场景、限制、失败处理、自查方法 |
| 最小调用示例 | `skill/references/example-fictional.md` | 端到端示例，全部使用虚构句子并标明为示例 |
| 测试证据 | `test-evidence/` | 两份真实讲稿的测试报告、通过全部校验的 result.json ×2、可编辑润色文本 ×2 |
| 会话轨迹文件 | `arena02-session-trace.json` | ARMI wrapped-trace 格式（steps 数组），记录本会话从赛题解析到打包的 11 个关键步骤 |

正式测试案例、白板与测评结果由平台提供/生成；本包不含预制答案。
