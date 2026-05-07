from datetime import datetime
from typing import Dict, List, Optional, Set

from achievement_engine.conditions import ConditionEvaluator
from achievement_engine.models import (
    Achievement, ConditionEvaluation, Event, UnlockResult
)


class AchievementEngine:
    """
    成就解锁引擎
    
    核心功能：
    1. 管理成就列表
    2. 存储历史事件
    3. 跟踪已解锁的成就（防重复解锁）
    4. 处理新事件，检查哪些成就解锁
    5. 返回解锁结果和详细原因
    """
    
    def __init__(self):
        """初始化成就解锁引擎"""
        self._achievements: Dict[str, Achievement] = {}
        self._events: List[Event] = []
        self._unlocked_achievements: Set[str] = set()
        self._unlock_history: List[UnlockResult] = []
        self._evaluator = ConditionEvaluator()
    
    def register_achievement(self, achievement: Achievement) -> None:
        """
        注册一个成就
        
        Args:
            achievement: 要注册的成就
        """
        if achievement.id in self._achievements:
            raise ValueError(f"成就 ID '{achievement.id}' 已存在")
        
        self._achievements[achievement.id] = achievement
    
    def register_achievements(self, achievements: List[Achievement]) -> None:
        """
        批量注册成就
        
        Args:
            achievements: 要注册的成就列表
        """
        for achievement in achievements:
            self.register_achievement(achievement)
    
    def process_event(self, event: Event) -> List[UnlockResult]:
        """
        处理一个事件，检查是否有成就解锁
        
        Args:
            event: 要处理的事件
            
        Returns:
            List[UnlockResult]: 本次解锁的成就列表
        """
        # 记录事件
        self._events.append(event)
        
        # 检查所有成就
        unlocked_results: List[UnlockResult] = []
        
        for achievement_id, achievement in self._achievements.items():
            # 跳过已经解锁的一次性成就
            if achievement.is_one_time and achievement_id in self._unlocked_achievements:
                continue
            
            # 评估成就条件
            evaluation = self._evaluator.evaluate(
                condition=achievement.condition,
                events=self._events,
                current_time=event.timestamp
            )
            
            # 如果条件满足，解锁成就
            if evaluation.is_satisfied:
                unlock_result = self._unlock_achievement(achievement, evaluation, event.timestamp)
                unlocked_results.append(unlock_result)
        
        return unlocked_results
    
    def process_events(self, events: List[Event]) -> List[UnlockResult]:
        """
        批量处理事件
        
        Args:
            events: 要处理的事件列表
            
        Returns:
            List[UnlockResult]: 所有解锁的成就列表
        """
        all_unlocked: List[UnlockResult] = []
        
        for event in events:
            unlocked = self.process_event(event)
            all_unlocked.extend(unlocked)
        
        return all_unlocked
    
    def _unlock_achievement(
        self, 
        achievement: Achievement, 
        evaluation: ConditionEvaluation,
        unlocked_at: datetime
    ) -> UnlockResult:
        """
        解锁一个成就
        
        Args:
            achievement: 要解锁的成就
            evaluation: 条件评估结果
            unlocked_at: 解锁时间
            
        Returns:
            UnlockResult: 解锁结果
        """
        # 生成解锁原因
        unlock_reason = self._generate_unlock_reason(achievement, evaluation)
        
        # 创建解锁结果
        unlock_result = UnlockResult(
            achievement_id=achievement.id,
            achievement_name=achievement.name,
            unlocked_at=unlocked_at,
            evaluation=evaluation,
            unlock_reason=unlock_reason
        )
        
        # 记录解锁
        self._unlocked_achievements.add(achievement.id)
        self._unlock_history.append(unlock_result)
        
        return unlock_result
    
    def _generate_unlock_reason(
        self, 
        achievement: Achievement, 
        evaluation: ConditionEvaluation
    ) -> str:
        """
        生成解锁原因的简要描述
        
        Args:
            achievement: 解锁的成就
            evaluation: 条件评估结果
            
        Returns:
            str: 解锁原因
        """
        reason_parts = [f"成就 '{achievement.name}' 已解锁"]
        
        # 添加主要评估原因
        if evaluation.reason:
            reason_parts.append(f"原因: {evaluation.reason}")
        
        return " | ".join(reason_parts)
    
    def is_achievement_unlocked(self, achievement_id: str) -> bool:
        """
        检查成就是否已解锁
        
        Args:
            achievement_id: 成就 ID
            
        Returns:
            bool: 是否已解锁
        """
        return achievement_id in self._unlocked_achievements
    
    def get_unlocked_achievements(self) -> List[str]:
        """
        获取所有已解锁的成就 ID 列表
        
        Returns:
            List[str]: 已解锁的成就 ID 列表
        """
        return list(self._unlocked_achievements)
    
    def get_unlock_history(self) -> List[UnlockResult]:
        """
        获取所有解锁历史
        
        Returns:
            List[UnlockResult]: 解锁历史列表
        """
        return self._unlock_history.copy()
    
    def get_events(self) -> List[Event]:
        """
        获取所有历史事件
        
        Returns:
            List[Event]: 历史事件列表
        """
        return self._events.copy()
    
    def get_achievements(self) -> List[Achievement]:
        """
        获取所有注册的成就
        
        Returns:
            List[Achievement]: 成就列表
        """
        return list(self._achievements.values())
    
    def get_achievement(self, achievement_id: str) -> Optional[Achievement]:
        """
        根据 ID 获取成就
        
        Args:
            achievement_id: 成就 ID
            
        Returns:
            Optional[Achievement]: 成就对象，如果不存在则返回 None
        """
        return self._achievements.get(achievement_id)
    
    def reset(self) -> None:
        """
        重置引擎状态
        
        清空所有事件、解锁记录和成就注册。
        """
        self._achievements.clear()
        self._events.clear()
        self._unlocked_achievements.clear()
        self._unlock_history.clear()
    
    def get_state(self) -> Dict:
        """
        获取引擎状态（用于序列化和跨设备同步）
        
        Returns:
            Dict: 引擎状态字典
        """
        return {
            "unlocked_achievements": list(self._unlocked_achievements),
            "events": [
                {
                    "event_type": e.event_type,
                    "timestamp": e.timestamp.isoformat(),
                    "data": e.data
                }
                for e in self._events
            ],
            "unlock_history": [
                {
                    "achievement_id": r.achievement_id,
                    "achievement_name": r.achievement_name,
                    "unlocked_at": r.unlocked_at.isoformat(),
                    "unlock_reason": r.unlock_reason
                }
                for r in self._unlock_history
            ]
        }
    
    def restore_state(self, state: Dict) -> None:
        """
        从状态字典恢复引擎状态（用于跨设备同步）
        
        Args:
            state: 状态字典
        """
        # 恢复已解锁成就
        self._unlocked_achievements = set(state.get("unlocked_achievements", []))
        
        # 恢复事件
        self._events = []
        for event_data in state.get("events", []):
            event = Event(
                event_type=event_data["event_type"],
                timestamp=datetime.fromisoformat(event_data["timestamp"]),
                data=event_data.get("data", {})
            )
            self._events.append(event)
        
        # 恢复解锁历史（简化版，不包含完整的评估信息）
        self._unlock_history = []
        for history_data in state.get("unlock_history", []):
            # 注意：这里无法完全恢复 ConditionEvaluation，所以创建一个简化的版本
            simplified_evaluation = ConditionEvaluation(
                condition_id="restored",
                is_satisfied=True,
                reason="从状态恢复"
            )
            
            unlock_result = UnlockResult(
                achievement_id=history_data["achievement_id"],
                achievement_name=history_data["achievement_name"],
                unlocked_at=datetime.fromisoformat(history_data["unlocked_at"]),
                evaluation=simplified_evaluation,
                unlock_reason=history_data["unlock_reason"]
            )
            self._unlock_history.append(unlock_result)
