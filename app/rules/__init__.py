"""SSD Inspector Pro rule engine."""

from __future__ import annotations

import importlib
import pkgutil
from abc import ABC, abstractmethod
from pathlib import Path
from typing import ClassVar, Dict, List, Optional, Type

from app.models import Evidence, SmartData


class RuleRegistry:
    _rules: Dict[str, List[Type["BaseRule"]]] = {"generic": []}
    _loaded = False

    @classmethod
    def register(cls, vendor: Optional[str] = None):
        def decorator(rule_cls: Type["BaseRule"]) -> Type["BaseRule"]:
            key = vendor if vendor else "generic"
            if key not in cls._rules:
                cls._rules[key] = []
            cls._rules[key].append(rule_cls)
            rule_cls.vendor = vendor
            return rule_cls
        return decorator

    @classmethod
    def get_rules(cls, vendor: Optional[str] = None) -> List[Type["BaseRule"]]:
        cls._ensure_discovered()
        rules: List[Type["BaseRule"]] = []
        rules.extend(cls._rules.get("generic", []))
        if vendor and vendor in cls._rules:
            rules.extend(cls._rules[vendor])
        return rules

    @classmethod
    def _ensure_discovered(cls):
        if cls._loaded:
            return
        cls._discover()
        cls._loaded = True

    @classmethod
    def _discover(cls):
        pkg_dir = Path(__file__).parent
        for importer, modname, ispkg in pkgutil.iter_modules([str(pkg_dir)]):
            if modname == "__init__":
                continue
            importlib.import_module(f"app.rules.{modname}")

    @classmethod
    def reset(cls):
        cls._rules = {"generic": []}
        cls._loaded = False

    @classmethod
    def registered_vendors(cls) -> List[str]:
        cls._ensure_discovered()
        return [k for k in cls._rules if k != "generic"]

    @classmethod
    def rule_count(cls) -> int:
        cls._ensure_discovered()
        return sum(len(rules) for rules in cls._rules.values())


class BaseRule(ABC):
    vendor: ClassVar[Optional[str]] = None

    @abstractmethod
    def evaluate(self, data: SmartData) -> List[Evidence]:
        ...

    @classmethod
    def matches(cls, data: SmartData) -> bool:
        return True

    @classmethod
    def rule_name(cls) -> str:
        return cls.__name__


__all__ = ["RuleRegistry", "BaseRule"]
