#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
汉字数据管理系统
一个可扩展的字符/单词数据管理工具，支持属性定义、分类管理、进度追踪等功能
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, field
from enum import Enum


class UnitType(Enum):
    """单位类型枚举"""
    CHINESE_CHAR = "汉字"
    ENGLISH_WORD = "英文单词"
    OTHER = "其他"


class ProcessingStatus(Enum):
    """处理状态枚举"""
    NOT_PROCESSED = "未处理"
    IN_PROGRESS = "处理中"
    COMPLETED = "已完成"


@dataclass
class AttributeRule:
    """属性规则定义"""
    name: str
    description_type: str
    required: bool = False
    options: List[str] = field(default_factory=list)
    editable: bool = True
    
    def to_dict(self) -> dict:
        return {"name": self.name, "description_type": self.description_type,
                "required": self.required, "options": self.options, "editable": self.editable}
    
    @classmethod
    def from_dict(cls, data: dict) -> 'AttributeRule':
        return cls(name=data["name"], description_type=data["description_type"],
                   required=data.get("required", False), options=data.get("options", []),
                   editable=data.get("editable", True))


@dataclass
class DataUnit:
    """数据单位（汉字、单词等）"""
    id: str
    content: str
    unit_type: str
    category: str = "默认分类"
    status: str = "未处理"
    attributes: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    notes: str = ""
    
    def to_dict(self) -> dict:
        return {"id": self.id, "content": self.content, "unit_type": self.unit_type,
                "category": self.category, "status": self.status, "attributes": self.attributes,
                "created_at": self.created_at, "updated_at": self.updated_at, "notes": self.notes}
    
    @classmethod
    def from_dict(cls, data: dict) -> 'DataUnit':
        return cls(id=data["id"], content=data["content"], unit_type=data["unit_type"],
                   category=data.get("category", "默认分类"), status=data.get("status", "未处理"),
                   attributes=data.get("attributes", {}), created_at=data.get("created_at", ""),
                   updated_at=data.get("updated_at", ""), notes=data.get("notes", ""))


class CharacterDatabase:
    """字符数据库管理类"""
    
    def __init__(self, db_file: str = "character_db.json"):
        self.db_file = db_file
        self.units: Dict[str, DataUnit] = {}
        self.attribute_rules: Dict[str, AttributeRule] = {}
        self.categories: Set[str] = {"默认分类"}
        self.type_mappings: Dict[str, List[str]] = {}
        self.load()
    
    def load(self):
        if os.path.exists(self.db_file):
            try:
                with open(self.db_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for unit_data in data.get("units", []):
                        unit = DataUnit.from_dict(unit_data)
                        self.units[unit.id] = unit
                    for rule_data in data.get("attribute_rules", []):
                        rule = AttributeRule.from_dict(rule_data)
                        self.attribute_rules[rule.name] = rule
                    self.categories = set(data.get("categories", ["默认分类"]))
                    self.type_mappings = data.get("type_mappings", {})
                print(f"成功加载数据库：{len(self.units)} 个单位")
            except Exception as e:
                print(f"加载失败：{e}")
                self._initialize_defaults()
        else:
            self._initialize_defaults()
    
    def _initialize_defaults(self):
        default_rules = [
            AttributeRule("字形", "汉字结构", options=["独体字", "左右结构", "上下结构", "包围结构"]),
            AttributeRule("部首", "汉字部首", editable=True),
            AttributeRule("笔画数", "数字"),
            AttributeRule("拼音", "汉语拼音", editable=True),
            AttributeRule("国际音标", "IPA", editable=True),
            AttributeRule("方言 - 上海话", "拼音变体", editable=True),
            AttributeRule("方言 - 粤语", "粤拼", editable=True),
            AttributeRule("释义", "文本", editable=True),
        ]
        for rule in default_rules:
            self.attribute_rules[rule.name] = rule
        self.save()
    
    def save(self):
        data = {"units": [u.to_dict() for u in self.units.values()],
                "attribute_rules": [r.to_dict() for r in self.attribute_rules.values()],
                "categories": list(self.categories), "type_mappings": self.type_mappings}
        with open(self.db_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def add_unit(self, content: str, unit_type: UnitType = UnitType.CHINESE_CHAR,
                 category: str = "默认分类") -> Optional[DataUnit]:
        if any(u.content == content and u.unit_type == unit_type.value for u in self.units.values()):
            return None
        unit_id = f"{unit_type.value}_{content}_{len(self.units)}"
        unit = DataUnit(id=unit_id, content=content, unit_type=unit_type.value, category=category)
        self.units[unit_id] = unit
        self.categories.add(category)
        self.save()
        return unit
    
    def batch_add_units(self, contents: List[str], unit_type: UnitType = UnitType.CHINESE_CHAR,
                        category: str = "默认分类") -> int:
        count = 0
        for content in contents:
            if self.add_unit(content, unit_type, category):
                count += 1
        return count
    
    def update_unit_attribute(self, unit_id: str, attr_name: str, value: Any):
        if unit_id in self.units:
            self.units[unit_id].attributes[attr_name] = value
            self.units[unit_id].updated_at = datetime.now().isoformat()
            self.save()
    
    def update_unit_status(self, unit_id: str, status: ProcessingStatus):
        if unit_id in self.units:
            self.units[unit_id].status = status.value
            self.save()
    
    def add_attribute_rule(self, rule: AttributeRule):
        self.attribute_rules[rule.name] = rule
        self.save()
    
    def remove_attribute_rule(self, name: str):
        if name in self.attribute_rules:
            del self.attribute_rules[name]
            self.save()
    
    def add_category(self, category: str):
        self.categories.add(category)
        self.save()
    
    def move_unit_to_category(self, unit_id: str, category: str):
        if unit_id in self.units:
            self.units[unit_id].category = category
            self.save()
    
    def get_units_by_status(self, status: ProcessingStatus) -> List[DataUnit]:
        return [u for u in self.units.values() if u.status == status.value]
    
    def get_units_by_category(self, category: str) -> List[DataUnit]:
        return [u for u in self.units.values() if u.category == category]
    
    def get_statistics(self) -> Dict[str, Any]:
        stats = {"total": len(self.units), "by_status": {}, "by_category": {}}
        for s in ProcessingStatus:
            stats["by_status"][s.value] = len(self.get_units_by_status(s))
        for c in self.categories:
            stats["by_category"][c] = len(self.get_units_by_category(c))
        stats["remaining_to_process"] = stats["by_status"].get("未处理", 0) + stats["by_status"].get("处理中", 0)
        stats["attribute_rules_count"] = len(self.attribute_rules)
        return stats
    
    def get_next_unprocessed(self, category: Optional[str] = None) -> Optional[DataUnit]:
        for unit in self.units.values():
            if unit.status == "未处理" and (category is None or unit.category == category):
                return unit
        return None


def run_cli():
    """运行命令行界面"""
    db = CharacterDatabase()
    
    while True:
        print("\n=== 汉字数据管理系统（命令行模式） ===")
        print("1. 查看统计  2. 添加单位  3. 批量添加  4. 列出所有  5. 未处理列表  6. 属性规则  7. 保存退出")
        choice = input("请选择 (1-7): ").strip()
        
        if choice == "1":
            stats = db.get_statistics()
            print(f"\n总数：{stats['total']} | 未处理：{stats['by_status'].get('未处理', 0)} | "
                  f"处理中：{stats['by_status'].get('处理中', 0)} | 已完成：{stats['by_status'].get('已完成', 0)}")
            print(f"剩余待处理：{stats['remaining_to_process']} | 属性规则：{stats['attribute_rules_count']}")
            print(f"分类：{list(db.categories)}")
            
        elif choice == "2":
            content = input("内容：").strip()
            utype = input("类型 (汉字/英文单词): ").strip() or "汉字"
            category = input("分类：").strip() or "默认分类"
            t = UnitType.CHINESE_CHAR if "汉字" in utype else UnitType.ENGLISH_WORD
            if db.add_unit(content, t, category):
                print(f"已添加：{content}")
                
        elif choice == "3":
            print("输入内容（每行一个，空行结束）:")
            contents = []
            while True:
                line = input().strip()
                if not line: break
                contents.append(line)
            if contents:
                print(f"已添加 {db.batch_add_units(contents)} 个单位")
                
        elif choice == "4":
            print(f"\n{'内容':<8} {'类型':<8} {'分类':<12} {'状态':<8}")
            print("-" * 40)
            for u in sorted(db.units.values(), key=lambda x: x.content):
                print(f"{u.content:<8} {u.unit_type:<8} {u.category:<12} {u.status:<8}")
                
        elif choice == "5":
            unprocessed = db.get_units_by_status(ProcessingStatus.NOT_PROCESSED)
            if unprocessed:
                print(f"\n未处理 ({len(unprocessed)} 个):")
                for u in unprocessed[:20]:
                    print(f"  - {u.content} [{u.category}]")
                if len(unprocessed) > 20:
                    print(f"  ... 还有 {len(unprocessed)-20} 个")
            else:
                print("全部完成！")
                
        elif choice == "6":
            print("\n属性规则:")
            for name, rule in db.attribute_rules.items():
                print(f"  {name}: {rule.description_type} (必填:{rule.required})")
                
        elif choice == "7":
            db.save()
            print("已保存，再见！")
            break


if __name__ == "__main__":
    print("=" * 50)
    print("汉字数据管理系统")
    print("=" * 50)
    print("\n功能：管理汉字/单词数据，自定义属性，分类追踪进度")
    print("-" * 50)
    run_cli()
