"""Chain of Responsibility: decide which ÜTS hareket bildirimi an ERPNext document produces.

Each handler looks at a MovementContext and either returns a MovementPlan or passes to its successor.
Chains are assembled in chains.py, one per document kind.
"""
