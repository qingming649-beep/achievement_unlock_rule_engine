from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set, Tuple

from achievement_engine.models import (
    Condition, ConditionEvaluation, ConditionType, Event, LogicOperator, ContextScope
)


class ConditionEvaluator:
    """
    条件评估器
    
    负责评估各种类型的条件是否满足，包括：
    - 计数型条件
    - 时间窗口型条件
    - 属性匹配条件
    - 连续登录条件（按自然日去重，断签清零）
    - 逻辑组合条件（AND/OR/NOT）
    
    支持上下文范围限定：
    - ALL_HISTORY: 基于全部历史事件判断（默认）
    - CURRENT_SESSION: 仅基于当前会话内的事件判断
    - CURRENT_CHALLENGE: 仅基于当前挑战/关卡内的事件判断
    """
    
    def __init__(self):
        """初始化条件评估器"""
        pass
    
    def evaluate(
        self,
        condition: Condition,
        events: List[Event],
        current_time: Optional[datetime] = None
    ) -> ConditionEvaluation:
        """
        评估一个条件是否满足
        
        Args:
            condition: 要评估的条件
            events: 相关的事件列表
            current_time: 当前时间（用于时间窗口计算）
            
        Returns:
            ConditionEvaluation: 条件评估结果
        """
        if current_time is None:
            current_time = datetime.now()
        
        # 根据 context_scope 过滤事件
        filtered_events = self._filter_events_by_context(condition, events, current_time)
        
        # 根据条件类型进行评估
        if condition.condition_type == ConditionType.COUNTER:
            return self._evaluate_counter_condition(condition, filtered_events, current_time)
        
        elif condition.condition_type == ConditionType.TIME_WINDOW:
            return self._evaluate_time_window_condition(condition, filtered_events, current_time)
        
        elif condition.condition_type == ConditionType.PROPERTY_MATCH:
            return self._evaluate_property_match_condition(condition, filtered_events)
        
        elif condition.condition_type == ConditionType.LOGIC_COMBINATION:
            return self._evaluate_logic_combination_condition(condition, filtered_events, current_time)
        
        elif condition.condition_type == ConditionType.DAILY_STREAK:
            return self._evaluate_daily_streak_condition(condition, filtered_events, current_time)
        
        else:
            return ConditionEvaluation(
                condition_id="unknown",
                is_satisfied=False,
                reason=f"未知的条件类型: {condition.condition_type}"
            )
    
    def _filter_events_by_context(
        self,
        condition: Condition,
        events: List[Event],
        current_time: datetime
    ) -> List[Event]:
        """
        根据条件的 context_scope 过滤事件
        
        Args:
            condition: 条件对象
            events: 原始事件列表
            current_time: 当前时间
            
        Returns:
            List[Event]: 过滤后的事件列表
        """
        # ALL_HISTORY: 不过滤，使用全部事件
        if condition.context_scope == ContextScope.ALL_HISTORY:
            return events
        
        # CURRENT_SESSION: 仅使用当前会话的事件
        elif condition.context_scope == ContextScope.CURRENT_SESSION:
            # 找到最后一个会话 ID（假设最近的事件属于当前会话）
            if not events:
                return []
            
            # 找到所有有 session_id 的事件
            events_with_session = [e for e in events if e.session_id is not None]
            if not events_with_session:
                # 没有会话 ID，返回所有事件（或空？需要明确语义）
                # 这里选择返回所有事件，因为没有会话限定的情况下都属于"当前会话"
                return events
            
            # 获取最新的会话 ID
            latest_session_id = events_with_session[-1].session_id
            
            # 筛选出属于当前会话的事件
            return [e for e in events if e.session_id == latest_session_id]
        
        # CURRENT_CHALLENGE: 仅使用当前挑战/关卡的事件
        elif condition.context_scope == ContextScope.CURRENT_CHALLENGE:
            if not events:
                return []
            
            # 找到所有有 challenge_id 的事件
            events_with_challenge = [e for e in events if e.challenge_id is not None]
            if not events_with_challenge:
                # 没有挑战 ID，返回所有事件
                return events
            
            # 获取最新的挑战 ID
            latest_challenge_id = events_with_challenge[-1].challenge_id
            
            # 筛选出属于当前挑战的事件
            return [e for e in events if e.challenge_id == latest_challenge_id]
        
        # 默认：不过滤
        return events
    
    def _evaluate_counter_condition(
        self,
        condition: Condition,
        events: List[Event],
        current_time: datetime
    ) -> ConditionEvaluation:
        """
        评估计数型条件
        
        统计相关事件的发生次数，判断是否达到目标计数。
        """
        # 筛选出匹配事件类型的事件
        matching_events = [e for e in events if e.event_type == condition.event_type]
        current_count = len(matching_events)
        target_count = condition.target_count
        
        is_satisfied = current_count >= target_count
        
        if is_satisfied:
            reason = f"已达到目标计数: 当前 {current_count} 次，目标 {target_count} 次"
        else:
            reason = f"未达到目标计数: 当前 {current_count} 次，目标 {target_count} 次"
        
        return ConditionEvaluation(
            condition_id=f"counter_{condition.event_type}",
            is_satisfied=is_satisfied,
            current_value=current_count,
            target_value=target_count,
            reason=reason
        )
    
    def _evaluate_time_window_condition(
        self,
        condition: Condition,
        events: List[Event],
        current_time: datetime
    ) -> ConditionEvaluation:
        """
        评估时间窗口型条件
        
        统计在指定时间窗口内相关事件的发生次数，判断是否达到目标计数。
        """
        # 计算时间窗口的起始时间
        time_window = timedelta(seconds=condition.time_window_seconds)
        window_start = current_time - time_window
        
        # 筛选出在时间窗口内且匹配事件类型的事件
        matching_events = [
            e for e in events 
            if e.event_type == condition.event_type and e.timestamp >= window_start
        ]
        
        current_count = len(matching_events)
        target_count = condition.target_count
        
        is_satisfied = current_count >= target_count
        
        if is_satisfied:
            reason = f"在时间窗口内达到目标计数: 当前 {current_count} 次，目标 {target_count} 次 (窗口: {condition.time_window_seconds}秒)"
        else:
            reason = f"在时间窗口内未达到目标计数: 当前 {current_count} 次，目标 {target_count} 次 (窗口: {condition.time_window_seconds}秒)"
        
        return ConditionEvaluation(
            condition_id=f"time_window_{condition.event_type}",
            is_satisfied=is_satisfied,
            current_value=current_count,
            target_value=target_count,
            reason=reason
        )
    
    def _evaluate_property_match_condition(
        self,
        condition: Condition,
        events: List[Event]
    ) -> ConditionEvaluation:
        """
        评估属性匹配条件
        
        检查是否有事件的指定属性匹配目标值。
        """
        # 检查是否有事件的属性匹配
        matching_events = []
        for event in events:
            value = event.get(condition.property_key)
            if value == condition.property_value:
                matching_events.append(event)
        
        # 对于属性匹配条件，至少有一个匹配即满足
        is_satisfied = len(matching_events) > 0
        
        if is_satisfied:
            reason = f"属性匹配: {condition.property_key} = {condition.property_value} (匹配 {len(matching_events)} 个事件)"
        else:
            reason = f"属性不匹配: 未找到 {condition.property_key} = {condition.property_value} 的事件"
        
        return ConditionEvaluation(
            condition_id=f"property_{condition.property_key}",
            is_satisfied=is_satisfied,
            current_value=len(matching_events),
            target_value=1,
            reason=reason
        )
    
    def _evaluate_daily_streak_condition(
        self,
        condition: Condition,
        events: List[Event],
        current_time: datetime
    ) -> ConditionEvaluation:
        """
        评估连续登录条件
        
        规则说明：
        1. 按自然日去重：同一天内多次登录只算 1 天
        2. 断签清零：如果中间有一天没有登录，连续天数重置为 0
        3. 从最后一次登录日期向前追溯，计算连续天数
        
        Args:
            condition: 条件对象
            events: 事件列表
            current_time: 当前时间
            
        Returns:
            ConditionEvaluation: 评估结果
        """
        # 筛选出匹配事件类型的事件
        matching_events = [e for e in events if e.event_type == condition.event_type]
        
        if not matching_events:
            return ConditionEvaluation(
                condition_id=f"daily_streak_{condition.event_type}",
                is_satisfied=False,
                current_value=0,
                target_value=condition.target_count,
                reason=f"没有登录记录，当前连续天数: 0 天，目标: {condition.target_count} 天"
            )
        
        # 提取所有登录日期（去重）
        login_dates: Set[datetime.date] = set()
        for event in matching_events:
            login_date = event.timestamp.date()
            login_dates.add(login_date)
        
        # 转换为排序后的列表
        sorted_dates = sorted(login_dates)
        
        # 计算当前连续天数
        # 从最后一次登录日期向前追溯
        current_streak = 0
        check_date = current_time.date()
        
        # 检查是否有今天的登录
        if check_date not in sorted_dates:
            # 如果今天没有登录，检查昨天
            check_date = check_date - timedelta(days=1)
        
        # 向前追溯计算连续天数
        while check_date in sorted_dates:
            current_streak += 1
            check_date = check_date - timedelta(days=1)
        
        target_days = condition.target_count
        is_satisfied = current_streak >= target_days
        
        # 构建详细原因
        if is_satisfied:
            reason = (
                f"已达到连续登录天数: 当前 {current_streak} 天，目标 {target_days} 天。"
                f" 登录日期: {', '.join(str(d) for d in sorted_dates[-current_streak:]) if current_streak > 0 else '无'}"
            )
        else:
            # 找出断签的位置
            break_info = ""
            if len(sorted_dates) >= 2:
                # 检查最近的登录是否连续
                for i in range(len(sorted_dates) - 1, 0, -1):
                    days_diff = (sorted_dates[i] - sorted_dates[i-1]).days
                    if days_diff > 1:
                        break_info = f" 在 {sorted_dates[i-1]} 和 {sorted_dates[i]} 之间断签了 {days_diff - 1} 天"
                        break
            
            reason = (
                f"未达到连续登录天数: 当前 {current_streak} 天，目标 {target_days} 天。"
                f"{break_info}"
                f" 所有登录日期: {', '.join(str(d) for d in sorted_dates)}"
            )
        
        return ConditionEvaluation(
            condition_id=f"daily_streak_{condition.event_type}",
            is_satisfied=is_satisfied,
            current_value=current_streak,
            target_value=target_days,
            reason=reason
        )
    
    def _evaluate_logic_combination_condition(
        self,
        condition: Condition,
        events: List[Event],
        current_time: datetime
    ) -> ConditionEvaluation:
        """
        评估逻辑组合条件
        
        支持 AND、OR、NOT 三种逻辑操作符组合多个子条件。
        
        重要：NOT 条件的语义由子条件的 context_scope 决定：
        - 如果子条件是 CURRENT_CHALLENGE 范围，则"没有治疗"指的是本次挑战中没有治疗
        - 如果子条件是 ALL_HISTORY 范围，则"没有治疗"指的是历史上从未治疗过
        """
        # 评估所有子条件
        sub_evaluations = [
            self.evaluate(sub_condition, events, current_time)
            for sub_condition in condition.conditions
        ]
        
        # 根据逻辑操作符判断结果
        if condition.logic_operator == LogicOperator.AND:
            # AND: 所有子条件都满足
            is_satisfied = all(eval.is_satisfied for eval in sub_evaluations)
            
            if is_satisfied:
                reason = "所有子条件都满足 (AND 逻辑)"
            else:
                unsatisfied_count = sum(1 for eval in sub_evaluations if not eval.is_satisfied)
                reason = f"有 {unsatisfied_count} 个子条件不满足 (AND 逻辑)"
        
        elif condition.logic_operator == LogicOperator.OR:
            # OR: 至少有一个子条件满足
            is_satisfied = any(eval.is_satisfied for eval in sub_evaluations)
            
            if is_satisfied:
                satisfied_count = sum(1 for eval in sub_evaluations if eval.is_satisfied)
                reason = f"有 {satisfied_count} 个子条件满足 (OR 逻辑)"
            else:
                reason = "所有子条件都不满足 (OR 逻辑)"
        
        elif condition.logic_operator == LogicOperator.NOT:
            # NOT: 子条件不满足
            if len(sub_evaluations) != 1:
                return ConditionEvaluation(
                    condition_id="logic_not",
                    is_satisfied=False,
                    reason="NOT 逻辑必须恰好有一个子条件"
                )
            
            sub_eval = sub_evaluations[0]
            is_satisfied = not sub_eval.is_satisfied
            
            # 获取子条件的上下文范围，用于解释原因
            sub_condition = condition.conditions[0]
            scope_desc = {
                ContextScope.ALL_HISTORY: "全部历史",
                ContextScope.CURRENT_SESSION: "当前会话",
                ContextScope.CURRENT_CHALLENGE: "当前挑战"
            }.get(sub_condition.context_scope, "未知范围")
            
            if is_satisfied:
                reason = f"子条件不满足 (NOT 逻辑, 范围: {scope_desc}): {sub_eval.reason}"
            else:
                reason = f"子条件满足 (NOT 逻辑取反, 范围: {scope_desc}): {sub_eval.reason}"
        
        else:
            return ConditionEvaluation(
                condition_id="logic_unknown",
                is_satisfied=False,
                reason=f"未知的逻辑操作符: {condition.logic_operator}"
            )
        
        return ConditionEvaluation(
            condition_id=f"logic_{condition.logic_operator.value}",
            is_satisfied=is_satisfied,
            reason=reason,
            sub_evaluations=sub_evaluations
        )
