# 成就解锁规则引擎

一个功能强大的成就解锁规则引擎，支持多种复杂条件组合、上下文范围限定、状态保存恢复等功能。

## 为什么用 Python 实现？

本项目选择使用 Python 实现，主要基于以下考虑：

### 1. 快速原型和开发效率
- Python 拥有简洁的语法和丰富的标准库，能够快速实现复杂的业务逻辑
- `dataclasses` 模块让数据模型定义简洁清晰
- 无需编译，修改代码后可立即运行测试

### 2. 优秀的测试生态
- `pytest` 是最流行的 Python 测试框架，功能强大且易用
- 测试代码简洁易读，便于维护
- 支持各种高级测试功能：参数化测试、fixture、mock 等

### 3. 灵活的数据结构
- 字典、列表等内置数据结构非常适合处理成就规则
- 序列化和反序列化简单直接（JSON、pickle 等）
- 动态类型让规则定义更加灵活

### 4. 易于集成和扩展
- 大多数游戏引擎（Unity、Unreal、Godot）都支持 Python 脚本
- Web 后端（Django、Flask、FastAPI）也广泛使用 Python
- 便于实现跨设备同步、成就补发等后续功能

### 5. 可读性和可维护性
- 代码逻辑清晰，便于理解和修改规则
- 类型提示（Type Hints）让 API 更清晰
- 适合多人协作开发

---

## 功能特性

- **多种条件类型**：计数型、时间窗口型、属性匹配型、连续登录型、逻辑组合型
- **灵活的逻辑组合**：支持 AND/OR/NOT 三种逻辑操作符
- **上下文范围限定**：支持全历史、当前会话、当前挑战三种范围
- **防重复解锁**：一次性成就解锁后不再检查
- **状态保存恢复**：支持序列化引擎状态，为跨设备同步做准备
- **详细解锁原因**：记录成就解锁的详细原因

## 规则口径说明

### 1. 连续登录条件 (DAILY_STREAK)

**规则定义：**
- **按自然日去重**：同一天内多次登录只算 1 天
- **断签清零**：如果中间有一天没有登录，连续天数重置为 0
- **从最后一次登录向前追溯**：计算连续天数时，从最后一次登录日期向前追溯

**示例：**
```python
from achievement_engine import Condition, ConditionType

# 连续登录 7 天的成就条件
condition = Condition(
    condition_type=ConditionType.DAILY_STREAK,
    event_type="player_login",
    target_days=7  # 或使用 target_count=7
)
```

**行为示例：**
- 第 1 天登录 3 次 → 算 1 天
- 第 2 天登录 → 连续天数 2
- 第 3 天没登录 → 断签，连续天数重置
- 第 4 天登录 → 连续天数 1（重新开始计算）

---

### 2. NOT 条件的语义

**重要：NOT 条件的行为由 `context_scope` 决定。**

#### 上下文范围 (ContextScope)

| 范围 | 说明 | 适用场景 |
|------|------|----------|
| `ALL_HISTORY` (默认) | 基于全部历史事件判断 | "历史上从未使用过作弊码" |
| `CURRENT_SESSION` | 仅基于当前会话内的事件判断 | "本次游戏会话中没有死亡" |
| `CURRENT_CHALLENGE` | 仅基于当前挑战/关卡内的事件判断 | "本次关卡中没有受到伤害" |

#### 事件的上下文标识

事件可以通过 `session_id` 和 `challenge_id` 来标识所属的上下文：

```python
from achievement_engine import Event

# 第 1 关的事件
event1 = Event(
    event_type="game_event",
    challenge_id="level_1",  # 标识属于第 1 关
    data={"damage_taken": True}
)

# 第 2 关的事件
event2 = Event(
    event_type="game_event",
    challenge_id="level_2",  # 标识属于第 2 关
    data={"level_completed": True}
)
```

#### 示例："无伤通关"成就

**错误做法（全历史范围）：**
```python
# ❌ 错误：如果玩家上一关受过伤，这一关即使无伤也无法解锁
no_damage_condition = Condition(
    condition_type=ConditionType.LOGIC_COMBINATION,
    logic_operator=LogicOperator.NOT,
    conditions=[
        Condition(
            condition_type=ConditionType.PROPERTY_MATCH,
            property_key="damage_taken",
            property_value=True,
            # context_scope 默认是 ALL_HISTORY
        )
    ]
)
```

**正确做法（当前挑战范围）：**
```python
# ✅ 正确：只检查当前挑战是否受伤，上一关的伤害不影响
no_damage_condition = Condition(
    condition_type=ConditionType.LOGIC_COMBINATION,
    logic_operator=LogicOperator.NOT,
    conditions=[
        Condition(
            condition_type=ConditionType.PROPERTY_MATCH,
            property_key="damage_taken",
            property_value=True,
            context_scope=ContextScope.CURRENT_CHALLENGE,  # 限定在当前挑战
        )
    ]
)
```

#### 边界情况：CURRENT_CHALLENGE 和 CURRENT_SESSION 的直白规则

**核心问题："当前挑战"到底是指哪些事件？**

---

**CURRENT_CHALLENGE 范围规则（一步一步说清楚）：**

**第一步：先问一个问题**
> 有没有任何事件带 `challenge_id`？

---

**情况 A：完全没有事件带 `challenge_id`**
> 所有事件都算"当前挑战"

**示例：**
```python
# 事件 1：受伤（没有 challenge_id）
event1 = Event(
    event_type="game_event",
    data={"damage_taken": True}  # 没有 challenge_id
)

# 事件 2：完成关卡（没有 challenge_id）
event2 = Event(
    event_type="game_event",
    data={"level_completed": True}  # 没有 challenge_id
)

# 结果：成就不会解锁
# 原因：所有事件都没有 challenge_id，
#      它们都算"当前挑战"，之前受过伤
```

---

**情况 B：有事件带 `challenge_id`**

**第二步：找到"最新的 challenge_id"**
> 看所有带 `challenge_id` 的事件，取最后那个事件的 `challenge_id`

**第三步：只看匹配的事件**
> 只看 `challenge_id` 等于"最新的 challenge_id"的事件

**关键结论：**
> - 没有 `challenge_id` 的事件 **不算** "当前挑战"
> - `challenge_id` 不等于"最新值"的事件 **不算** "当前挑战"

---

**示例 1：不同 challenge_id 的事件（关卡独立）**

```python
# 第 1 关：有 challenge_id="level_1"，受伤
event1 = Event(
    event_type="game_event",
    challenge_id="level_1",  # 有 challenge_id
    data={"damage_taken": True}
)

# 第 2 关：有 challenge_id="level_2"，完成关卡
event2 = Event(
    event_type="game_event",
    challenge_id="level_2",  # 有不同的 challenge_id
    data={"level_completed": True}
)

# 结果：成就会解锁
# 原因：
# 1. 有事件带 challenge_id（两个事件都有）
# 2. 最新的 challenge_id = "level_2"（最后那个事件的）
# 3. 只看 challenge_id = "level_2" 的事件
# 4. 第 1 关的事件（challenge_id = "level_1"）不算"当前挑战"
# 5. 第 2 关没有受伤，成就解锁
```

---

**示例 2：混合有/无 challenge_id 的事件**

```python
# 第 1 关：有 challenge_id="level_1"，受伤
event1 = Event(
    event_type="game_event",
    challenge_id="level_1",  # 有 challenge_id
    data={"damage_taken": True}
)

# 第 2 关：没有 challenge_id，完成关卡
event2 = Event(
    event_type="game_event",
    data={"level_completed": True}  # 没有 challenge_id
)

# 结果：成就不会解锁
# 原因：
# 1. 有事件带 challenge_id（event1 有）
# 2. 最新的 challenge_id = "level_1"
# 3. 只看 challenge_id = "level_1" 的事件
# 4. 第 2 关的事件（没有 challenge_id）不算"当前挑战"
# 5. 条件中的"完成关卡"只检查 challenge_id = "level_1" 的事件
# 6. 第 1 关有受伤，成就不解锁
```

---

**CURRENT_SESSION 范围规则同理：**

| 场景 | 行为 |
|------|------|
| 完全没有事件带 `session_id` | 所有事件都算"当前会话" |
| 有事件带 `session_id` | 只看 `session_id` 等于"最新的 session_id"的事件<br>没有 `session_id` 的事件不算 |

---

**最佳实践总结：**

| 需求 | 做法 |
|------|------|
| 希望关卡之间独立（第 1 关受伤不影响第 2 关） | 给每个关卡的事件一个**唯一的 `challenge_id`** |
| 希望所有事件属于同一"当前挑战" | **不给任何事件** `challenge_id` |
| 不要做 | 部分事件有 `challenge_id`，部分没有（容易混淆） |

---

### 3. 条件类型详解

#### 计数型条件 (COUNTER)

统计事件发生的次数。

```python
condition = Condition(
    condition_type=ConditionType.COUNTER,
    event_type="enemy_killed",
    target_count=100,  # 目标次数
    description="累计击杀 100 个敌人"
)
```

#### 时间窗口型条件 (TIME_WINDOW)

在指定时间窗口内统计事件发生次数。

```python
condition = Condition(
    condition_type=ConditionType.TIME_WINDOW,
    event_type="combo_hit",
    target_count=10,              # 目标次数
    time_window_seconds=10,       # 时间窗口（秒）
    description="在 10 秒内达成 10 连击"
)
```

#### 属性匹配条件 (PROPERTY_MATCH)

检查事件的属性是否匹配目标值。

```python
condition = Condition(
    condition_type=ConditionType.PROPERTY_MATCH,
    property_key="item_collected",
    property_value="fire_heart",  # 目标值
    description="收集火焰之心"
)
```

#### 连续登录型条件 (DAILY_STREAK)

按自然日计算连续登录天数。

```python
condition = Condition(
    condition_type=ConditionType.DAILY_STREAK,
    event_type="player_login",
    target_days=7,  # 目标连续天数
    description="连续登录 7 天"
)
```

#### 逻辑组合条件 (LOGIC_COMBINATION)

使用 AND/OR/NOT 组合多个条件。

**AND 示例：**
```python
# 完成关卡 AND 没有受到伤害
condition = Condition(
    condition_type=ConditionType.LOGIC_COMBINATION,
    logic_operator=LogicOperator.AND,
    conditions=[
        Condition(condition_type=ConditionType.PROPERTY_MATCH, ...),
        Condition(condition_type=ConditionType.LOGIC_COMBINATION, logic_operator=LogicOperator.NOT, ...)
    ]
)
```

**OR 示例：**
```python
# 击杀 10 个敌人 OR 击杀 1 个 Boss
condition = Condition(
    condition_type=ConditionType.LOGIC_COMBINATION,
    logic_operator=LogicOperator.OR,
    conditions=[
        Condition(condition_type=ConditionType.COUNTER, event_type="enemy_killed", target_count=10),
        Condition(condition_type=ConditionType.COUNTER, event_type="boss_killed", target_count=1)
    ]
)
```

**NOT 示例：**
```python
# 没有使用治疗道具（当前挑战范围内）
condition = Condition(
    condition_type=ConditionType.LOGIC_COMBINATION,
    logic_operator=LogicOperator.NOT,
    conditions=[
        Condition(
            condition_type=ConditionType.PROPERTY_MATCH,
            property_key="item_used",
            property_value="healing_potion",
            context_scope=ContextScope.CURRENT_CHALLENGE
        )
    ]
)
```

---

### 4. 一次性成就防重复解锁

**规则：**
- 如果 `is_one_time=True`（默认），成就解锁后不再检查
- 如果 `is_one_time=False`，每次事件都会检查条件

```python
from achievement_engine import Achievement

# 一次性成就（默认）
achievement = Achievement(
    id="first_blood",
    name="第一滴血",
    description="击杀第一个敌人",
    condition=Condition(...),
    is_one_time=True  # 解锁后不再检查
)

# 可重复成就（如每日任务）
achievement = Achievement(
    id="daily_login",
    name="每日登录",
    description="今日已登录",
    condition=Condition(...),
    is_one_time=False  # 每次都会检查
)
```

---

### 5. 状态保存与恢复

引擎支持保存和恢复状态，用于跨设备同步。

#### 保存状态

```python
state = engine.get_state()
# state 包含：
# - unlocked_achievements: 已解锁的成就 ID 列表
# - events: 历史事件列表（包含时间戳和数据）
# - unlock_history: 解锁历史列表
```

#### 恢复状态

```python
new_engine = AchievementEngine()
new_engine.register_achievements(achievements)  # 需要重新注册成就
new_engine.restore_state(state)
```

#### 恢复后的行为

| 状态类型 | 恢复后的行为 |
|----------|--------------|
| 已解锁成就 | 一次性成就不会重复解锁 |
| 历史事件 | 计数型条件继续累计 |
| 时间窗口 | 根据事件时间戳正确计算 |
| 连续登录 | 根据事件日期正确计算连续天数 |

**重要：**
- 恢复状态后，需要重新注册成就定义
- 一次性成就即使再次满足条件也不会重复解锁
- 计数型和时间窗口型成就会基于恢复的历史事件继续累计

---

## 快速开始

### 安装

```bash
# 无需安装，直接使用 Python 3.10+
```

### 基本用法

```python
from achievement_engine import (
    AchievementEngine, Event, Achievement, Condition,
    ConditionType, LogicOperator, ContextScope
)

# 1. 创建引擎
engine = AchievementEngine()

# 2. 创建成就
achievement = Achievement(
    id="kill_10_enemies",
    name="初露锋芒",
    description="击杀 10 个敌人",
    condition=Condition(
        condition_type=ConditionType.COUNTER,
        event_type="enemy_killed",
        target_count=10
    )
)

# 3. 注册成就
engine.register_achievement(achievement)

# 4. 处理事件
for i in range(10):
    event = Event(event_type="enemy_killed")
    results = engine.process_event(event)
    
    if results:
        for result in results:
            print(f"成就解锁: {result.achievement_name}")
            print(f"解锁原因: {result.unlock_reason}")
```

### 运行示例

```bash
python main.py
```

### 运行测试

```bash
python -m pytest tests/ -v
```

---

## API 参考

### AchievementEngine

#### 方法

| 方法 | 说明 |
|------|------|
| `register_achievement(achievement)` | 注册单个成就 |
| `register_achievements(achievements)` | 批量注册成就 |
| `process_event(event)` | 处理单个事件，返回解锁的成就 |
| `process_events(events)` | 批量处理事件 |
| `is_achievement_unlocked(achievement_id)` | 检查成就是否已解锁 |
| `get_unlocked_achievements()` | 获取所有已解锁的成就 ID |
| `get_unlock_history()` | 获取所有解锁历史 |
| `get_events()` | 获取所有历史事件 |
| `get_achievements()` | 获取所有注册的成就 |
| `get_achievement(achievement_id)` | 根据 ID 获取成就 |
| `get_state()` | 获取引擎状态（用于序列化） |
| `restore_state(state)` | 从状态恢复引擎 |
| `reset()` | 重置引擎状态 |

### Event

#### 属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `event_type` | `str` | 事件类型 |
| `timestamp` | `datetime` | 事件发生时间 |
| `data` | `dict` | 事件附加数据 |
| `session_id` | `str \| None` | 会话标识符 |
| `challenge_id` | `str \| None` | 挑战/关卡标识符 |

### Condition

#### 属性

| 属性 | 类型 | 适用条件类型 | 说明 |
|------|------|-------------|------|
| `condition_type` | `ConditionType` | 所有 | 条件类型 |
| `event_type` | `str` | COUNTER, TIME_WINDOW, DAILY_STREAK | 相关事件类型 |
| `target_count` | `int` | COUNTER, TIME_WINDOW, DAILY_STREAK | 目标计数 |
| `target_days` | `int` | DAILY_STREAK | 目标连续天数 |
| `time_window_seconds` | `int` | TIME_WINDOW | 时间窗口（秒） |
| `property_key` | `str` | PROPERTY_MATCH | 属性键 |
| `property_value` | `Any` | PROPERTY_MATCH | 属性值 |
| `logic_operator` | `LogicOperator` | LOGIC_COMBINATION | 逻辑操作符 |
| `conditions` | `List[Condition]` | LOGIC_COMBINATION | 子条件列表 |
| `context_scope` | `ContextScope` | 所有 | 上下文范围 |
| `description` | `str` | 所有 | 条件描述 |

---

## 项目结构

```
achievement_unlock_rule_engine/
├── achievement_engine/          # 核心引擎模块
│   ├── __init__.py
│   ├── models.py               # 数据模型定义
│   ├── engine.py               # 成就引擎核心
│   └── conditions/
│       ├── __init__.py
│       └── evaluator.py        # 条件评估器
├── examples/                    # 示例成就
│   ├── __init__.py
│   └── sample_achievements.py  # 示例成就定义
├── tests/                       # 测试用例
│   └── test_achievement_engine.py
├── main.py                      # 主入口（演示用法）
└── README.md                    # 本文档
```

---

## 后续扩展

本引擎已预留以下扩展接口：

1. **跨设备同步**：通过 `get_state()` 和 `restore_state()` 实现
2. **补发成就**：可以通过重新处理历史事件来补发
3. **成就进度查询**：可以扩展查询每个成就的当前进度

---

## 许可证

MIT License
