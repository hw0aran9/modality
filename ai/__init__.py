"""
AI подсистема для автономного поведения персонажей.
"""

from ai.goal import GoalNode
from ai.goal_tree import GoalTree
from ai.priority import PriorityCalculator
from ai.background_tasks import BackgroundTaskFactory
from ai.goal_templates import StalkerGoalTemplates, MutantGoalTemplates
from ai.field_of_view import FieldOfView
from ai.decision_engine import DecisionEngine

__all__ = [
    "GoalNode",
    "GoalTree",
    "PriorityCalculator",
    "BackgroundTaskFactory",
    "StalkerGoalTemplates",
    "MutantGoalTemplates",
    "FieldOfView",
    "DecisionEngine",
]
