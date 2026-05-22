# 方向01-知识增强智能体（Knowledge-enhanced LLM Agent）

## 题目描述

构建一个基于LLM的记忆增强型文本交互智能体，在一个公开的文本模拟环境（如 ScienceWorld、TextWorld 或 Jericho 等）中执行复杂任务。智能体需要通过与环境的文字交互（读取环境描述、输入动作）来完成一个或多个复杂目标，并必须具备长期记忆能力，能存储历史经验、任务状态及环境知识，以优化决策与执行效率。

## 题目要求

- **数据准备**：选择一个公开的文本模拟环境（如 ScienceWorld、TextWorld），环境本身已包含大量可生成的任务与场景，无需额外数据集。

- **模型选择**：基于LLM（如GPT-3.5/4、Qwen、Llama 3等）实现感知-规划-行动闭环。

- **Agent实现**：使用 ReAct 或 CoT 等方法进行推理与决策，通过prompt的方式指引LLM完成行动。可结合多Agent 协作实现。


- **核心功能**：
  |  - 多步规划： Agent 需要可以持续性与环境交互，理解自身目前状况，规划动作，路线直到当前任务结束或者达到最大尝试次数。
  |  - 记忆模块： Agent 需要能够记住并理解环境中可执行的操作（如移动、使用物品、与环境互动），执行过的操作以及错误或者正确经验。可结合检索增强生成（RAG）实现，并在路径规划，动作执行中使用这些知识
  |  - 错误恢复： Agent 需要可以从目前的错误动作中跳出，根据过往轨迹找到正确动作。

- **迭代优化**：
  |   - 通过对比实验分析记忆模块带来的收益。
  |   - 尝试概括获取跨任务的通用记忆经验，使得知识适用范围更加泛化

- **部署**：在所选文本模拟器中运行Demo，录制完整的交互视频。

- **评估**：任务成功率，记忆模块检索速度与成功率。

## 最后提交要求

1. **代码提交**
   - 独立公开GitHub仓库，包含环境配置和运行脚本。(注意敏感内容脱敏处理)

2. **报告提交**
   - 报告需包含任务执行视频链接或嵌入截图、成功率表格。

3. **文件名命名规范**
   - 报告文件：学号-姓名-Agent-Memory.md 或 学号-姓名-Agent-Memory.pdf

4. **Pull Request 要求**
   - 提交至 Agent-Memory/submissions
   - PR 标题：[作业03-Agent] 学号 姓名 - 记忆增强型文本交互智能体系统
   - PR 描述附视频链接、代码仓库链接。

请严格遵守以上规范，否则将影响评分。

## 参考文献及代码

https://arxiv.org/pdf/2310.10134
https://github.com/allenai/clin

---

## 项目实现说明

### 环境要求

- Python 3.10+
- Java 11（ScienceWorld 依赖）
- DeepSeek API Key

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置 API Key

```bash
export DEEPSEEK_API_KEY=your_deepseek_api_key_here
```

### 单任务运行

```bash
# 运行 boil 任务变体0，使用记忆模块
python run.py --task boil --var 0

# 不使用记忆模块
python run.py --task boil --var 0 --no-memory

# 支持的任务：boil, freeze, melt, find-animal
```

### 对比实验

```bash
python experiment.py
```

运行结果保存至 `results/experiment_results.json`，同时打印有无记忆模块的成功率对比表。

### 项目结构

```
.
├── agent/
│   ├── llm.py          # DeepSeek LLM 封装
│   ├── memory.py       # 短期 + 长期记忆模块
│   └── react_agent.py  # ReAct 智能体
├── memory_store/
│   └── long_term.json  # 预置长期记忆（boil 任务经验）
├── results/            # 实验结果输出目录
├── run.py              # 单任务运行脚本
├── experiment.py       # 对比实验脚本
└── requirements.txt
```