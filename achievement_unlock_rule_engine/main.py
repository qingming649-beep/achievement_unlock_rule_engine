"""
成就解锁规则引擎 - 主入口文件

本文件展示了如何使用成就解锁规则引擎的核心功能。
"""

from datetime import datetime, timedelta
import json
import tempfile
import os

from achievement_engine import (
    AchievementEngine, Event, Condition, ConditionType, 
    LogicOperator, ContextScope
)
from achievement_engine.models import Achievement
from examples.sample_achievements import create_sample_achievements


def demonstrate_basic_usage():
    """
    演示基本用法：注册成就、处理事件、查看解锁结果
    """
    print("=" * 60)
    print("成就解锁规则引擎 - 基本用法演示")
    print("=" * 60)
    
    # 1. 创建引擎实例
    engine = AchievementEngine()
    
    # 2. 注册示例成就
    sample_achievements = create_sample_achievements()
    engine.register_achievements(sample_achievements)
    
    print(f"\n已注册 {len(sample_achievements)} 个成就:")
    for achievement in sample_achievements:
        print(f"  - {achievement.id}: {achievement.name}")
    
    # 3. 模拟游戏事件 - 测试连击大师成就
    print("\n" + "=" * 60)
    print("测试 1: 连击大师成就（10秒内10连击）")
    print("=" * 60)
    
    base_time = datetime.now()
    
    # 发送 10 个连击事件，都在 10 秒内
    print("\n发送 10 个连击事件（在 10 秒内）:")
    for i in range(10):
        event_time = base_time + timedelta(seconds=i)
        event = Event(
            event_type="combo_hit",
            timestamp=event_time,
            data={"combo_count": i + 1}
        )
        results = engine.process_event(event)
        
        if results:
            for result in results:
                print(f"  ✓ 成就解锁: {result.achievement_name}")
                print(f"    解锁原因: {result.unlock_reason}")
    
    # 检查成就状态
    print(f"\n已解锁成就: {engine.get_unlocked_achievements()}")
    
    # 4. 测试一次性成就防重复解锁
    print("\n" + "=" * 60)
    print("测试 2: 一次性成就防重复解锁")
    print("=" * 60)
    
    # 再发送一个连击事件
    print("\n再发送一个连击事件（验证不会重复解锁）:")
    event = Event(
        event_type="combo_hit",
        timestamp=base_time + timedelta(seconds=15)
    )
    results = engine.process_event(event)
    
    if results:
        print(f"  ❌ 错误: 成就重复解锁了!")
    else:
        print(f"  ✓ 正确: 成就没有重复解锁（一次性成就防重复）")
    
    # 5. 测试收集所有神器成就
    print("\n" + "=" * 60)
    print("测试 3: 收藏家成就（收集所有 3 件神器）")
    print("=" * 60)
    
    # 重置引擎
    engine.reset()
    engine.register_achievements(sample_achievements)
    
    # 收集第一件神器
    print("\n收集火焰之心:")
    event1 = Event(
        event_type="item_collection",
        data={"item_collected": "fire_heart"}
    )
    results = engine.process_event(event1)
    print(f"  解锁成就: {len(results)} 个")
    
    # 收集第二件神器
    print("\n收集冰霜之泪:")
    event2 = Event(
        event_type="item_collection",
        data={"item_collected": "frost_tear"}
    )
    results = engine.process_event(event2)
    print(f"  解锁成就: {len(results)} 个")
    
    # 收集第三件神器 - 应该解锁成就
    print("\n收集雷电之矛:")
    event3 = Event(
        event_type="item_collection",
        data={"item_collected": "thunder_spear"}
    )
    results = engine.process_event(event3)
    
    if results:
        for result in results:
            print(f"  ✓ 成就解锁: {result.achievement_name}")
            print(f"    解锁原因: {result.unlock_reason}")
    
    # 6. 展示状态保存和恢复（用于跨设备同步）
    print("\n" + "=" * 60)
    print("测试 4: 状态保存和恢复（跨设备同步）")
    print("=" * 60)
    
    # 保存当前状态
    state = engine.get_state()
    print(f"\n保存的状态摘要:")
    print(f"  - 已解锁成就: {state['unlocked_achievements']}")
    print(f"  - 历史事件数: {len(state['events'])}")
    print(f"  - 解锁历史数: {len(state['unlock_history'])}")
    
    # 创建新引擎并恢复状态
    new_engine = AchievementEngine()
    new_engine.register_achievements(sample_achievements)
    new_engine.restore_state(state)
    
    print(f"\n恢复后新引擎的状态:")
    print(f"  - 已解锁成就: {new_engine.get_unlocked_achievements()}")
    print(f"  - 历史事件数: {len(new_engine.get_events())}")
    
    print("\n" + "=" * 60)
    print("基本用法演示完成!")
    print("=" * 60)
    
    return engine


def demonstrate_daily_streak():
    """
    演示连续登录条件（DAILY_STREAK）
    规则：按自然日去重，断签清零
    """
    print("\n" + "=" * 60)
    print("成就解锁规则引擎 - 连续登录条件演示")
    print("=" * 60)
    print("\n规则说明:")
    print("  1. 按自然日去重：同一天内多次登录只算 1 天")
    print("  2. 断签清零：如果中间有一天没有登录，连续天数重置为 0")
    print("  3. 从最后一次登录向前追溯计算连续天数")
    
    engine = AchievementEngine()
    
    # 创建一个需要连续登录 3 天的成就
    streak_achievement = Achievement(
        id="test_streak_3",
        name="坚持不懈",
        description="连续登录 3 天",
        condition=Condition(
            condition_type=ConditionType.DAILY_STREAK,
            event_type="player_login",
            target_days=3
        )
    )
    engine.register_achievement(streak_achievement)
    
    base_date = datetime(2026, 5, 1, 12, 0, 0)  # 2026-05-01 中午
    
    print("\n" + "-" * 60)
    print("场景 1: 第 1 天多次登录")
    print("-" * 60)
    
    # 第 1 天登录 3 次
    for i in range(3):
        login_time = base_date + timedelta(hours=i * 2)
        event = Event(
            event_type="player_login",
            timestamp=login_time
        )
        results = engine.process_event(event)
        
        if i == 0:
            print(f"\n第 1 天第 {i+1} 次登录:")
            print(f"  时间: {login_time}")
            print(f"  解锁成就: {len(results)} 个（同一天多次登录只算 1 天）")
    
    print("\n" + "-" * 60)
    print("场景 2: 第 2 天登录")
    print("-" * 60)
    
    event = Event(
        event_type="player_login",
        timestamp=base_date + timedelta(days=1)
    )
    results = engine.process_event(event)
    print(f"\n第 2 天登录:")
    print(f"  时间: {base_date + timedelta(days=1)}")
    print(f"  解锁成就: {len(results)} 个（连续 2 天，还不够 3 天）")
    
    print("\n" + "-" * 60)
    print("场景 3: 断签 1 天（第 3 天没有登录）")
    print("-" * 60)
    print(f"\n第 3 天: 没有登录（断签）")
    
    print("\n" + "-" * 60)
    print("场景 4: 第 4 天登录（连续天数重置）")
    print("-" * 60)
    
    event = Event(
        event_type="player_login",
        timestamp=base_date + timedelta(days=3)
    )
    results = engine.process_event(event)
    print(f"\n第 4 天登录:")
    print(f"  时间: {base_date + timedelta(days=3)}")
    print(f"  解锁成就: {len(results)} 个（断签后连续天数重置为 1）")
    
    print("\n" + "-" * 60)
    print("场景 5: 连续登录 3 天（第 4、5、6 天）")
    print("-" * 60)
    
    # 第 5 天登录
    event = Event(
        event_type="player_login",
        timestamp=base_date + timedelta(days=4)
    )
    results = engine.process_event(event)
    print(f"\n第 5 天登录:")
    print(f"  解锁成就: {len(results)} 个（连续 2 天）")
    
    # 第 6 天登录 - 应该解锁
    event = Event(
        event_type="player_login",
        timestamp=base_date + timedelta(days=5)
    )
    results = engine.process_event(event)
    
    print(f"\n第 6 天登录:")
    if results:
        for result in results:
            print(f"  ✓ 成就解锁: {result.achievement_name}")
            print(f"    解锁原因: {result.unlock_reason}")
    else:
        print(f"  ❌ 错误: 应该解锁!")
    
    print("\n" + "=" * 60)
    print("连续登录条件演示完成!")
    print("=" * 60)


def demonstrate_context_scope():
    """
    演示上下文范围限定（CURRENT_CHALLENGE）
    展示 NOT 条件在不同上下文范围下的行为差异
    """
    print("\n" + "=" * 60)
    print("成就解锁规则引擎 - 上下文范围限定演示")
    print("=" * 60)
    print("\n规则说明:")
    print("  - ALL_HISTORY (默认): 基于全部历史事件判断")
    print("  - CURRENT_CHALLENGE: 仅基于当前挑战/关卡内的事件判断")
    print("  - CURRENT_SESSION: 仅基于当前会话内的事件判断")
    print("\n重要：'无伤通关'这类成就应该使用 CURRENT_CHALLENGE 范围，")
    print("     否则上一关受到的伤害会影响这一关的成就判断。")
    
    engine = AchievementEngine()
    
    # 创建两个成就进行对比：
    # 1. 历史上从未受伤（ALL_HISTORY）
    # 2. 本次挑战无伤（CURRENT_CHALLENGE）
    
    # 成就 1: 历史上从未受伤
    never_damaged = Achievement(
        id="never_damaged",
        name="金刚不坏",
        description="历史上从未受到伤害",
        condition=Condition(
            condition_type=ConditionType.LOGIC_COMBINATION,
            logic_operator=LogicOperator.AND,
            conditions=[
                Condition(
                    condition_type=ConditionType.PROPERTY_MATCH,
                    property_key="level_completed",
                    property_value=True
                ),
                Condition(
                    condition_type=ConditionType.LOGIC_COMBINATION,
                    logic_operator=LogicOperator.NOT,
                    conditions=[
                        Condition(
                            condition_type=ConditionType.PROPERTY_MATCH,
                            property_key="damage_taken",
                            property_value=True,
                            context_scope=ContextScope.ALL_HISTORY  # 全历史
                        )
                    ]
                )
            ]
        )
    )
    
    # 成就 2: 本次挑战无伤
    this_challenge_no_damage = Achievement(
        id="this_challenge_no_damage",
        name="完美主义者",
        description="本次挑战中没有受到伤害",
        condition=Condition(
            condition_type=ConditionType.LOGIC_COMBINATION,
            logic_operator=LogicOperator.AND,
            conditions=[
                Condition(
                    condition_type=ConditionType.PROPERTY_MATCH,
                    property_key="level_completed",
                    property_value=True,
                    context_scope=ContextScope.CURRENT_CHALLENGE  # 当前挑战
                ),
                Condition(
                    condition_type=ConditionType.LOGIC_COMBINATION,
                    logic_operator=LogicOperator.NOT,
                    conditions=[
                        Condition(
                            condition_type=ConditionType.PROPERTY_MATCH,
                            property_key="damage_taken",
                            property_value=True,
                            context_scope=ContextScope.CURRENT_CHALLENGE  # 当前挑战
                        )
                    ]
                )
            ]
        )
    )
    
    engine.register_achievements([never_damaged, this_challenge_no_damage])
    
    print("\n已注册成就:")
    print("  - never_damaged (金刚不坏): 历史上从未受到伤害 (ALL_HISTORY)")
    print("  - this_challenge_no_damage (完美主义者): 本次挑战无伤 (CURRENT_CHALLENGE)")
    
    print("\n" + "-" * 60)
    print("场景 1: 第 1 关受到伤害，完成关卡")
    print("-" * 60)
    
    # 第 1 关：受到伤害
    event1 = Event(
        event_type="game_event",
        challenge_id="level_1",  # 标识属于第 1 关
        data={"damage_taken": True}
    )
    engine.process_event(event1)
    
    # 第 1 关：完成关卡
    event2 = Event(
        event_type="game_event",
        challenge_id="level_1",
        data={"level_completed": True}
    )
    results = engine.process_event(event2)
    
    print(f"\n第 1 关完成后:")
    print(f"  解锁成就数: {len(results)} 个")
    if len(results) == 0:
        print(f"  ✓ 正确: 两个成就都不应该解锁")
        print(f"    - '金刚不坏' 不解锁：因为历史上受过伤")
        print(f"    - '完美主义者' 不解锁：因为第 1 关受过伤")
    
    print("\n" + "-" * 60)
    print("场景 2: 第 2 关没有受伤，完成关卡")
    print("-" * 60)
    
    # 第 2 关：没有受伤
    event3 = Event(
        event_type="game_event",
        challenge_id="level_2",  # 标识属于第 2 关
        data={}  # 没有伤害
    )
    engine.process_event(event3)
    
    # 第 2 关：完成关卡
    event4 = Event(
        event_type="game_event",
        challenge_id="level_2",
        data={"level_completed": True}
    )
    results = engine.process_event(event4)
    
    print(f"\n第 2 关完成后:")
    print(f"  解锁成就数: {len(results)} 个")
    
    if len(results) == 1:
        result = results[0]
        if result.achievement_id == "this_challenge_no_damage":
            print(f"  ✓ 正确: 只解锁了 '完美主义者'")
            print(f"    - '完美主义者' 解锁：第 2 关没有受伤")
            print(f"    - '金刚不坏' 不解锁：因为第 1 关受过伤（全历史范围）")
            print(f"    解锁原因: {result.unlock_reason}")
        else:
            print(f"  ❌ 错误: 解锁了错误的成就")
    elif len(results) == 0:
        print(f"  ❌ 错误: '完美主义者' 应该解锁")
    else:
        print(f"  ❌ 错误: 不应该解锁两个成就")
    
    print("\n" + "=" * 60)
    print("上下文范围限定演示完成!")
    print("=" * 60)


def demonstrate_file_based_state_persistence():
    """
    演示文件级状态保存/加载（JSON 序列化）
    用于跨设备同步场景
    """
    print("\n" + "=" * 60)
    print("成就解锁规则引擎 - 文件级状态持久化演示")
    print("=" * 60)
    
    engine = AchievementEngine()
    
    # 创建一个成就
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
    engine.register_achievement(achievement)
    
    print("\n" + "-" * 60)
    print("场景: 击杀 5 个敌人后保存状态，换设备后继续")
    print("-" * 60)
    
    # 击杀 5 个敌人
    print("\n击杀 5 个敌人:")
    for i in range(5):
        event = Event(event_type="enemy_killed")
        results = engine.process_event(event)
        if i == 4:
            print(f"  已击杀 5 个敌人，成就进度: 5/10")
    
    # 保存状态到 JSON 文件
    state = engine.get_state()
    
    # 创建临时文件
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(state, f, indent=2, default=str)
        temp_file_path = f.name
    
    print(f"\n状态已保存到文件: {temp_file_path}")
    print(f"  - 已解锁成就: {state['unlocked_achievements']}")
    print(f"  - 历史事件数: {len(state['events'])}")
    
    # 模拟换设备：创建新引擎
    print("\n" + "模拟换设备场景:")
    print("-" * 40)
    
    new_engine = AchievementEngine()
    new_engine.register_achievement(achievement)
    
    # 从文件加载状态
    print(f"\n从文件加载状态...")
    with open(temp_file_path, 'r') as f:
        loaded_state = json.load(f)
    
    new_engine.restore_state(loaded_state)
    
    print(f"  加载成功!")
    print(f"  - 已解锁成就: {new_engine.get_unlocked_achievements()}")
    print(f"  - 历史事件数: {len(new_engine.get_events())}")
    
    # 继续击杀 5 个敌人（累计 10 个，应该解锁）
    print(f"\n继续击杀 5 个敌人（累计 10 个）:")
    for i in range(5):
        event = Event(event_type="enemy_killed")
        results = new_engine.process_event(event)
        
        if i == 4 and results:
            for result in results:
                print(f"  ✓ 成就解锁: {result.achievement_name}")
                print(f"    解锁原因: {result.unlock_reason}")
    
    # 验证：再触发事件，一次性成就不会重复解锁
    print(f"\n验证一次性成就防重复解锁:")
    event = Event(event_type="enemy_killed")
    results = new_engine.process_event(event)
    
    if len(results) == 0:
        print(f"  ✓ 正确: 成就没有重复解锁")
    else:
        print(f"  ❌ 错误: 成就重复解锁了!")
    
    # 清理临时文件
    os.unlink(temp_file_path)
    
    print("\n" + "=" * 60)
    print("文件级状态持久化演示完成!")
    print("=" * 60)


def demonstrate_edge_case_no_context_id():
    """
    演示边界情况：NOT 条件设置成当前挑战/会话，但事件没有 challenge_id/session_id
    """
    print("\n" + "=" * 60)
    print("成就解锁规则引擎 - 边界情况演示")
    print("=" * 60)
    print("\n边界情况:")
    print("  NOT 条件设置成 CURRENT_CHALLENGE 或 CURRENT_SESSION，")
    print("  但事件没有 challenge_id 或 session_id")
    
    print("\n" + "-" * 60)
    print("规则说明:")
    print("-" * 60)
    print("  如果条件使用 CURRENT_CHALLENGE 范围：")
    print("    - 如果事件有 challenge_id，只匹配相同 challenge_id 的事件")
    print("    - 如果事件没有 challenge_id，所有事件都被认为属于'当前挑战'")
    print("  同理适用于 CURRENT_SESSION 范围")
    
    engine = AchievementEngine()
    
    # 创建一个成就：本次挑战无伤
    achievement = Achievement(
        id="test_no_damage",
        name="无伤通关",
        description="本次挑战中没有受到伤害",
        condition=Condition(
            condition_type=ConditionType.LOGIC_COMBINATION,
            logic_operator=LogicOperator.AND,
            conditions=[
                Condition(
                    condition_type=ConditionType.PROPERTY_MATCH,
                    property_key="level_completed",
                    property_value=True,
                    context_scope=ContextScope.CURRENT_CHALLENGE
                ),
                Condition(
                    condition_type=ConditionType.LOGIC_COMBINATION,
                    logic_operator=LogicOperator.NOT,
                    conditions=[
                        Condition(
                            condition_type=ConditionType.PROPERTY_MATCH,
                            property_key="damage_taken",
                            property_value=True,
                            context_scope=ContextScope.CURRENT_CHALLENGE
                        )
                    ]
                )
            ]
        )
    )
    engine.register_achievement(achievement)
    
    print("\n" + "-" * 60)
    print("场景 1: 事件没有 challenge_id（所有事件属于同一'当前挑战'）")
    print("-" * 60)
    
    # 事件 1: 受到伤害（没有 challenge_id）
    event1 = Event(
        event_type="game_event",
        data={"damage_taken": True}  # 没有 challenge_id
    )
    engine.process_event(event1)
    
    # 事件 2: 完成关卡（没有 challenge_id）
    event2 = Event(
        event_type="game_event",
        data={"level_completed": True}  # 没有 challenge_id
    )
    results = engine.process_event(event2)
    
    print(f"\n完成关卡后:")
    print(f"  解锁成就数: {len(results)} 个")
    if len(results) == 0:
        print(f"  ✓ 正确: 不应该解锁（因为之前受过伤，所有事件属于同一'当前挑战'）")
    else:
        print(f"  ❌ 错误: 不应该解锁!")
    
    # 重置引擎
    engine.reset()
    engine.register_achievement(achievement)
    
    print("\n" + "-" * 60)
    print("场景 2: 事件没有 challenge_id，且没有受伤")
    print("-" * 60)
    
    # 事件: 完成关卡（没有 challenge_id，没有受伤）
    event = Event(
        event_type="game_event",
        data={"level_completed": True}  # 没有 challenge_id，没有 damage_taken
    )
    results = engine.process_event(event)
    
    print(f"\n完成关卡后:")
    print(f"  解锁成就数: {len(results)} 个")
    if len(results) == 1:
        print(f"  ✓ 正确: 应该解锁（没有受伤，所有事件属于同一'当前挑战'）")
        print(f"    解锁原因: {results[0].unlock_reason}")
    else:
        print(f"  ❌ 错误: 应该解锁!")
    
    print("\n" + "=" * 60)
    print("边界情况演示完成!")
    print("=" * 60)


if __name__ == "__main__":
    # 运行基本用法演示
    demonstrate_basic_usage()
    
    # 运行连续登录条件演示
    demonstrate_daily_streak()
    
    # 运行上下文范围限定演示
    demonstrate_context_scope()
    
    # 运行文件级状态持久化演示
    demonstrate_file_based_state_persistence()
    
    # 运行边界情况演示
    demonstrate_edge_case_no_context_id()
    
    print("\n" + "=" * 60)
    print("所有演示完成!")
    print("=" * 60)
