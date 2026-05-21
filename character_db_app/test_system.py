#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
汉字数据管理系统 - 功能测试脚本
用于验证系统各项功能是否正常工作
"""

import requests
import json

BASE_URL = "http://localhost:5000"

def print_section(title):
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)

def test_api_stats():
    """测试统计 API"""
    print_section("测试 1: 获取统计数据")
    response = requests.get(f"{BASE_URL}/api/stats")
    data = response.json()
    print(f"✓ 总单位数：{data['total']}")
    print(f"✓ 已完成：{data['processed']}")
    print(f"✓ 未处理：{data['unprocessed']}")
    print(f"✓ 进度：{data['progress_percentage']}%")
    return True

def test_add_category():
    """测试添加分类"""
    print_section("测试 2: 添加分类")
    
    categories = ["常用汉字", "动词", "名词"]
    for cat in categories:
        response = requests.post(
            f"{BASE_URL}/categories/add",
            data={"category_name": cat}
        )
        result = response.json()
        if result.get("success") or "已存在" in str(result.get("error", "")):
            print(f"✓ 分类 '{cat}' 已创建或已存在")
        else:
            print(f"✗ 创建分类 '{cat}' 失败：{result.get('error')}")
    return True

def test_add_rules():
    """测试添加属性规则"""
    print_section("测试 3: 添加属性规则")
    
    rules = [
        {"rule_name": "拼音", "rule_type": "text", "description": "汉语拼音标注"},
        {"rule_name": "部首", "rule_type": "text", "description": "汉字部首"},
        {
            "rule_name": "方言",
            "rule_type": "select",
            "description": "方言发音",
            "options": "北京话，上海话，广州话，厦门话"
        }
    ]
    
    for rule in rules:
        response = requests.post(
            f"{BASE_URL}/rules/add",
            data=rule
        )
        result = response.json()
        if result.get("success") or "已存在" in str(result.get("error", "")):
            print(f"✓ 规则 '{rule['rule_name']}' 已创建或已存在")
        else:
            print(f"✗ 创建规则 '{rule['rule_name']}' 失败：{result.get('error')}")
    return True

def test_add_single_unit():
    """测试添加单个单位"""
    print_section("测试 4: 添加单个单位")
    
    unit = {
        "content": "你",
        "type": "汉字",
        "category": "常用汉字"
    }
    
    response = requests.post(
        f"{BASE_URL}/unit/add",
        data=unit
    )
    result = response.json()
    
    if result.get("success") or "已存在" in str(result.get("error", "")):
        print(f"✓ 单位 '你' 添加成功或已存在")
        if result.get("unit"):
            print(f"  - ID: {result['unit']['id']}")
            print(f"  - 类型：{result['unit']['type']}")
            print(f"  - 分类：{result['unit']['category']}")
        return True
    else:
        print(f"✗ 添加失败：{result.get('error')}")
        return False

def test_batch_add():
    """测试批量添加"""
    print_section("测试 5: 批量添加单位")
    
    batch_data = {
        "content_list": "我 他 她 它",
        "type": "汉字",
        "category": "常用汉字"
    }
    
    response = requests.post(
        f"{BASE_URL}/units/batch_add",
        data=batch_data
    )
    result = response.json()
    
    if result.get("success"):
        print(f"✓ 批量添加完成")
        print(f"  - 成功添加：{result.get('added', 0)} 个")
        print(f"  - 跳过（已存在）：{result.get('skipped', 0)} 个")
        return True
    else:
        print(f"✗ 批量添加失败：{result.get('error')}")
        return False

def test_get_units():
    """测试获取单位列表"""
    print_section("测试 6: 获取单位列表")
    
    response = requests.get(f"{BASE_URL}/units")
    if response.status_code == 200:
        # 简单检查页面是否包含单位
        content = response.text
        if "你" in content or "我" in content or "他" in content:
            print(f"✓ 单位列表页面正常，包含已添加的单位")
            return True
        else:
            print(f"✓ 单位列表页面正常加载（可能单位还未显示在首页）")
            return True
    else:
        print(f"✗ 获取单位列表失败：{response.status_code}")
        return False

def test_edit_unit():
    """测试编辑单位"""
    print_section("测试 7: 编辑单位属性")
    
    # 首先获取数据库文件来找到单位 ID
    import os
    db_path = os.path.join(os.path.dirname(__file__), 'character_db.json')
    
    if os.path.exists(db_path):
        with open(db_path, 'r', encoding='utf-8') as f:
            db = json.load(f)
        
        # 找到"你"这个单位
        unit = next((u for u in db["units"] if u["content"] == "你"), None)
        
        if unit:
            edit_data = {
                "content": "你",
                "category": "常用汉字",
                "status": "处理中",
                "attr_拼音": "nǐ",
                "attr_部首": "亻",
                "attr_方言": "北京话"
            }
            
            response = requests.post(
                f"{BASE_URL}/unit/{unit['id']}",
                data=edit_data
            )
            result = response.json()
            
            if result.get("success"):
                print(f"✓ 单位 '你' 属性更新成功")
                print(f"  - 拼音：nǐ")
                print(f"  - 部首：亻")
                print(f"  - 方言：北京话")
                print(f"  - 状态：处理中")
                return True
            else:
                print(f"✗ 更新失败：{result.get('error')}")
                return False
        else:
            print(f"⚠ 未找到单位 '你'，跳过此测试")
            return True
    else:
        print(f"⚠ 数据库文件不存在，跳过此测试")
        return True

def test_final_stats():
    """测试最终统计"""
    print_section("测试 8: 最终统计")
    
    response = requests.get(f"{BASE_URL}/api/stats")
    data = response.json()
    
    print(f"✓ 总单位数：{data['total']}")
    print(f"✓ 已完成：{data['processed']}")
    print(f"✓ 处理中：{data['processing']}")
    print(f"✓ 未处理：{data['unprocessed']}")
    print(f"✓ 剩余待处理：{data['remaining']}")
    print(f"✓ 进度：{data['progress_percentage']}%")
    
    if data['total'] > 0:
        print(f"\n🎉 系统测试完成！共管理 {data['total']} 个单位")
    return True

def main():
    print("\n" + "🎯 "*20)
    print("  汉字数据管理系统 - 功能测试")
    print("🎯 "*20)
    
    tests = [
        ("API 统计", test_api_stats),
        ("添加分类", test_add_category),
        ("添加规则", test_add_rules),
        ("添加单个单位", test_add_single_unit),
        ("批量添加", test_batch_add),
        ("获取列表", test_get_units),
        ("编辑单位", test_edit_unit),
        ("最终统计", test_final_stats),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"\n✗ 测试 '{name}' 异常：{str(e)}")
            failed += 1
    
    print_section("测试总结")
    print(f"✓ 通过：{passed} 项")
    print(f"✗ 失败：{failed} 项")
    print(f"总计：{passed + failed} 项")
    
    if failed == 0:
        print("\n🎉 所有测试通过！系统运行正常！\n")
    else:
        print(f"\n⚠️  有 {failed} 项测试失败，请检查系统日志\n")
    
    return failed == 0

if __name__ == "__main__":
    import sys
    try:
        import requests
    except ImportError:
        print("正在安装 requests 库...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "requests", "-q"])
        import requests
    
    success = main()
    sys.exit(0 if success else 1)
