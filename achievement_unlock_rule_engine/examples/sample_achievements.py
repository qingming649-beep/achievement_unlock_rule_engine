from typing import List

from achievement_engine.models import (
    Achievement, Condition, ConditionType, LogicOperator, ContextScope
)


# 1. 累计击杀成就 - 简单的计数型条件
KILL_100_ENEMIES = Achievement(
    id="kill_100_enemies",
    name="百人斩",
    description="累计击杀 100 个敌人",
    condition=Condition(
        condition_type=ConditionType.COUNTER,
        event_type="enemy_killed",
        target_count=100,
        description="累计击杀 100 个敌人"
    ),
    category="combat",
    points=50,
    icon="sword"
)


# 2. 连续登录成就 - 使用真正的连续登录条件（按自然日去重，断签清零）
LOGIN_7_DAYS_STREAK = Achievement(
    id="login_7_days_streak",
    name="坚持不懈",
    description="连续 7 天登录游戏",
    condition=Condition(
        condition_type=ConditionType.DAILY_STREAK,
        event_type="player_login",
        target_days=7,
        description="连续 7 天登录（按自然日去重，断签清零）"
    ),
    category="daily",
    points=30,
    icon="calendar"
)


# 3. 无伤通关成就 - 使用属性匹配 + 逻辑组合
# 重要：NOT 条件使用 CURRENT_CHALLENGE 范围，只在当前关卡内判断"没有受到伤害"
NO_DAMAGE_CLEAR = Achievement(
    id="no_damage_clear",
    name="完美主义者",
    description="在不受到任何伤害的情况下通关一个关卡",
    condition=Condition(
        condition_type=ConditionType.LOGIC_COMBINATION,
        logic_operator=LogicOperator.AND,
        conditions=[
            # 条件 1: 完成了关卡
            Condition(
                condition_type=ConditionType.PROPERTY_MATCH,
                property_key="level_completed",
                property_value=True,
                context_scope=ContextScope.CURRENT_CHALLENGE,
                description="完成关卡"
            ),
            # 条件 2: 没有受到伤害（只在当前挑战范围内判断）
            Condition(
                condition_type=ConditionType.LOGIC_COMBINATION,
                logic_operator=LogicOperator.NOT,
                conditions=[
                    Condition(
                        condition_type=ConditionType.PROPERTY_MATCH,
                        property_key="damage_taken",
                        property_value=True,
                        context_scope=ContextScope.CURRENT_CHALLENGE,
                        description="受到伤害"
                    )
                ],
                description="没有受到伤害（当前挑战范围内）"
            )
        ],
        description="完成关卡且没有受到伤害（当前挑战范围内）"
    ),
    category="skill",
    points=100,
    icon="shield"
)


# 4. 收集指定道具成就 - 使用多个属性匹配条件的 AND 组合
COLLECT_ALL_ARTIFACTS = Achievement(
    id="collect_all_artifacts",
    name="收藏家",
    description="收集所有 3 件神器：火焰之心、冰霜之泪、雷电之矛",
    condition=Condition(
        condition_type=ConditionType.LOGIC_COMBINATION,
        logic_operator=LogicOperator.AND,
        conditions=[
            Condition(
                condition_type=ConditionType.PROPERTY_MATCH,
                property_key="item_collected",
                property_value="fire_heart",
                description="收集火焰之心"
            ),
            Condition(
                condition_type=ConditionType.PROPERTY_MATCH,
                property_key="item_collected",
                property_value="frost_tear",
                description="收集冰霜之泪"
            ),
            Condition(
                condition_type=ConditionType.PROPERTY_MATCH,
                property_key="item_collected",
                property_value="thunder_spear",
                description="收集雷电之矛"
            )
        ],
        description="收集所有 3 件神器"
    ),
    category="exploration",
    points=80,
    icon="treasure"
)


# 5. 限定时间内完成任务成就 - 使用时间窗口条件
SPEED_RUN_CHAMPION = Achievement(
    id="speed_run_champion",
    name="疾风掠影",
    description="在 60 秒内完成 '暗影要塞' 关卡",
    condition=Condition(
        condition_type=ConditionType.LOGIC_COMBINATION,
        logic_operator=LogicOperator.AND,
        conditions=[
            # 条件 1: 完成了暗影要塞关卡
            Condition(
                condition_type=ConditionType.PROPERTY_MATCH,
                property_key="level_id",
                property_value="shadow_fortress",
                description="完成暗影要塞关卡"
            ),
            # 条件 2: 在 60 秒内完成
            Condition(
                condition_type=ConditionType.PROPERTY_MATCH,
                property_key="completion_time_seconds",
                property_value=lambda x: x <= 60,  # 这里使用了一个特殊的值，表示小于等于 60
                description="在 60 秒内完成"
            )
        ],
        description="在 60 秒内完成暗影要塞关卡"
    ),
    category="speed",
    points=150,
    icon="lightning"
)


# 6. 连击大师成就 - 时间窗口 + 计数型条件
COMBO_MASTER = Achievement(
    id="combo_master",
    name="连击大师",
    description="在 10 秒内达成 10 连击",
    condition=Condition(
        condition_type=ConditionType.TIME_WINDOW,
        event_type="combo_hit",
        target_count=10,
        time_window_seconds=10,
        description="在 10 秒内达成 10 连击"
    ),
    category="combat",
    points=60,
    icon="combo"
)


# 7. 幸存者成就 - 复杂逻辑组合
# 重要：NOT 条件使用 CURRENT_CHALLENGE 范围，只在当前挑战内判断"没有使用治疗"
SURVIVOR = Achievement(
    id="survivor",
    name="真正的勇士",
    description="在生命值低于 20% 的情况下击败 Boss，且没有使用任何治疗道具",
    condition=Condition(
        condition_type=ConditionType.LOGIC_COMBINATION,
        logic_operator=LogicOperator.AND,
        conditions=[
            # 条件 1: 击败了 Boss
            Condition(
                condition_type=ConditionType.PROPERTY_MATCH,
                property_key="enemy_type",
                property_value="boss",
                description="击败 Boss"
            ),
            # 条件 2: 生命值低于 20%
            Condition(
                condition_type=ConditionType.PROPERTY_MATCH,
                property_key="health_percent",
                property_value=lambda x: x < 20,
                description="生命值低于 20%"
            ),
            # 条件 3: 没有使用治疗道具（只在当前挑战范围内判断）
            Condition(
                condition_type=ConditionType.LOGIC_COMBINATION,
                logic_operator=LogicOperator.NOT,
                conditions=[
                    Condition(
                        condition_type=ConditionType.PROPERTY_MATCH,
                        property_key="item_used",
                        property_value="healing_potion",
                        context_scope=ContextScope.CURRENT_CHALLENGE,
                        description="使用治疗道具"
                    )
                ],
                description="没有使用治疗道具（当前挑战范围内）"
            )
        ],
        description="在低生命值下击败 Boss 且不使用治疗道具（当前挑战范围内）"
    ),
    category="skill",
    points=200,
    icon="warrior"
)


def create_sample_achievements() -> List[Achievement]:
    """
    创建所有示例成就的列表
    
    Returns:
        List[Achievement]: 示例成就列表
    """
    return [
        KILL_100_ENEMIES,
        LOGIN_7_DAYS_STREAK,
        NO_DAMAGE_CLEAR,
        COLLECT_ALL_ARTIFACTS,
        SPEED_RUN_CHAMPION,
        COMBO_MASTER,
        SURVIVOR
    ]
