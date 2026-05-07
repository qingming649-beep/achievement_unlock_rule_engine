from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union


class ConditionType(Enum):
    """条件类型枚举"""
    # 计数型条件 - 统计事件发生次数
    COUNTER = "counter"
    # 时间窗口条件 - 在指定时间范围内满足条件
    TIME_WINDOW = "time_window"
    # 属性匹配条件 - 检查事件属性是否匹配
    PROPERTY_MATCH = "property_match"
    # 逻辑组合条件 - 组合多个条件
    LOGIC_COMBINATION = "logic_combination"
    # 连续登录条件 - 按自然日去重，断签清零
    DAILY_STREAK = "daily_streak"


class LogicOperator(Enum):
    """逻辑操作符枚举"""
    AND = "and"
    OR = "or"
    NOT = "not"


class ContextScope(Enum):
    """
    条件判断的上下文范围枚举
    
    用于明确 NOT 条件等的判断范围：
    - ALL_HISTORY: 基于全部历史事件判断（默认）
    - CURRENT_SESSION: 仅基于当前会话内的事件判断
    - CURRENT_CHALLENGE: 仅基于当前挑战/关卡内的事件判断
    """
    ALL_HISTORY = "all_history"
    CURRENT_SESSION = "current_session"
    CURRENT_CHALLENGE = "current_challenge"


@dataclass
class Event:
    """
    事件模型
    
    表示游戏或应用中发生的一个事件，是成就解锁的基础。
    
    Attributes:
        event_type: 事件类型，用于标识事件的种类
        timestamp: 事件发生的时间戳
        data: 事件的附加数据，包含事件的具体信息
        session_id: 会话标识符，用于限定条件判断范围
        challenge_id: 挑战/关卡标识符，用于限定条件判断范围
    """
    event_type: str
    timestamp: datetime = field(default_factory=datetime.now)
    data: Dict[str, Any] = field(default_factory=dict)
    session_id: Optional[str] = None
    challenge_id: Optional[str] = None
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取事件数据中的值"""
        return self.data.get(key, default)
    
    def __str__(self) -> str:
        parts = [f"type={self.event_type}", f"time={self.timestamp}"]
        if self.session_id:
            parts.append(f"session={self.session_id}")
        if self.challenge_id:
            parts.append(f"challenge={self.challenge_id}")
        parts.append(f"data={self.data}")
        return f"Event({', '.join(parts)})"


@dataclass
class Condition:
    """
    条件模型
    
    定义成就解锁所需满足的条件。支持多种类型的条件，
    包括计数型、时间窗口型、属性匹配型、连续登录型，以及逻辑组合型。
    
    Attributes:
        condition_type: 条件类型
        event_type: 相关的事件类型（适用于计数型、时间窗口型、连续登录型条件）
        target_count: 目标计数（适用于计数型、时间窗口型、连续登录型条件）
        target_days: 目标连续天数（适用于连续登录型条件，与 target_count 二选一）
        time_window_seconds: 时间窗口（秒，适用于时间窗口型条件）
        property_key: 属性键（适用于属性匹配型条件）
        property_value: 属性值（适用于属性匹配型条件）
        logic_operator: 逻辑操作符（适用于逻辑组合型条件）
        conditions: 子条件列表（适用于逻辑组合型条件）
        context_scope: 条件判断的上下文范围（默认 ALL_HISTORY）
        description: 条件的描述信息
    """
    condition_type: ConditionType
    event_type: Optional[str] = None
    target_count: int = 1
    target_days: Optional[int] = None
    time_window_seconds: Optional[int] = None
    property_key: Optional[str] = None
    property_value: Optional[Any] = None
    logic_operator: Optional[LogicOperator] = None
    conditions: List['Condition'] = field(default_factory=list)
    context_scope: ContextScope = ContextScope.ALL_HISTORY
    description: str = ""
    
    def __post_init__(self):
        """初始化后验证条件的有效性"""
        if self.condition_type == ConditionType.LOGIC_COMBINATION:
            if self.logic_operator is None:
                raise ValueError("逻辑组合条件必须指定 logic_operator")
            if self.logic_operator != LogicOperator.NOT and len(self.conditions) < 2:
                raise ValueError("AND/OR 逻辑组合条件至少需要 2 个子条件")
            if self.logic_operator == LogicOperator.NOT and len(self.conditions) != 1:
                raise ValueError("NOT 逻辑组合条件必须恰好有 1 个子条件")
        
        elif self.condition_type == ConditionType.COUNTER:
            if self.event_type is None:
                raise ValueError("计数型条件必须指定 event_type")
        
        elif self.condition_type == ConditionType.TIME_WINDOW:
            if self.event_type is None:
                raise ValueError("时间窗口型条件必须指定 event_type")
            if self.time_window_seconds is None:
                raise ValueError("时间窗口型条件必须指定 time_window_seconds")
        
        elif self.condition_type == ConditionType.PROPERTY_MATCH:
            if self.property_key is None:
                raise ValueError("属性匹配条件必须指定 property_key")
        
        elif self.condition_type == ConditionType.DAILY_STREAK:
            if self.event_type is None:
                raise ValueError("连续登录型条件必须指定 event_type")
            # 连续登录型条件使用 target_days 或 target_count 都可以，但至少有一个
            if self.target_days is None and self.target_count <= 0:
                raise ValueError("连续登录型条件必须指定 target_days 或 target_count > 0")
            # 如果指定了 target_days，优先使用
            if self.target_days is not None and self.target_days > 0:
                self.target_count = self.target_days


@dataclass
class Achievement:
    """
    成就模型
    
    定义一个完整的成就，包括其解锁条件和元数据。
    
    Attributes:
        id: 成就的唯一标识符
        name: 成就的名称
        description: 成就的描述信息
        condition: 成就解锁所需满足的条件
        is_one_time: 是否为一次性成就（解锁后不再检查）
        category: 成就的分类
        points: 成就的点数
        icon: 成就的图标标识
    """
    id: str
    name: str
    description: str
    condition: Condition
    is_one_time: bool = True
    category: str = "general"
    points: int = 10
    icon: Optional[str] = None


@dataclass
class ConditionEvaluation:
    """
    条件评估结果
    
    记录单个条件的评估结果，包括是否满足、满足的原因等信息。
    
    Attributes:
        condition_id: 条件的标识符（用于追踪）
        is_satisfied: 条件是否满足
        current_value: 当前值（如计数型条件的当前计数）
        target_value: 目标值
        reason: 条件满足或不满足的原因
        sub_evaluations: 子条件的评估结果（适用于逻辑组合条件）
    """
    condition_id: str
    is_satisfied: bool
    current_value: Any = None
    target_value: Any = None
    reason: str = ""
    sub_evaluations: List['ConditionEvaluation'] = field(default_factory=list)


@dataclass
class UnlockResult:
    """
    解锁结果
    
    记录成就解锁的结果，包括解锁的成就和详细的解锁原因。
    
    Attributes:
        achievement_id: 解锁的成就 ID
        achievement_name: 解锁的成就名称
        unlocked_at: 解锁时间
        evaluation: 条件评估的详细结果
        unlock_reason: 解锁原因的简要描述
    """
    achievement_id: str
    achievement_name: str
    unlocked_at: datetime
    evaluation: ConditionEvaluation
    unlock_reason: str
