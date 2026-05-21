#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
汉字数据管理系统 - Web 可视化版本
基于 Flask 的交互式 Web 应用
"""

import os
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for

app = Flask(__name__)

# 数据库文件路径
DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'character_db.json')

def load_database():
    """加载数据库"""
    if not os.path.exists(DB_FILE):
        return {
            "units": [],
            "attribute_rules": {},
            "categories": ["默认分类"],
            "metadata": {
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            }
        }
    with open(DB_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_database(data):
    """保存数据库"""
    data["metadata"]["updated_at"] = datetime.now().isoformat()
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@app.route('/')
def index():
    """首页 - 显示统计信息和单位列表"""
    db = load_database()
    
    # 统计信息
    total = len(db["units"])
    processed = sum(1 for u in db["units"] if u.get("status") == "已完成")
    processing = sum(1 for u in db["units"] if u.get("status") == "处理中")
    unprocessed = sum(1 for u in db["units"] if u.get("status") == "未处理" or not u.get("status"))
    
    # 按分类统计
    category_stats = {}
    for cat in db["categories"]:
        cat_units = [u for u in db["units"] if u.get("category") == cat]
        category_stats[cat] = {
            "total": len(cat_units),
            "processed": sum(1 for u in cat_units if u.get("status") == "已完成"),
            "unprocessed": sum(1 for u in cat_units if u.get("status") != "已完成")
        }
    
    return render_template('index.html', 
                         db=db,
                         total=total,
                         processed=processed,
                         processing=processing,
                         unprocessed=unprocessed,
                         category_stats=category_stats)

@app.route('/units')
def units_list():
    """单位列表页面"""
    db = load_database()
    
    # 获取筛选参数
    category = request.args.get('category', '')
    status = request.args.get('status', '')
    search = request.args.get('search', '')
    
    filtered_units = db["units"]
    
    if category:
        filtered_units = [u for u in filtered_units if u.get("category") == category]
    if status:
        filtered_units = [u for u in filtered_units if u.get("status") == status]
    if search:
        filtered_units = [u for u in filtered_units if search in u.get("content", "")]
    
    return render_template('units.html', 
                         units=filtered_units,
                         categories=db["categories"],
                         attribute_rules=db["attribute_rules"],
                         current_category=category,
                         current_status=status,
                         current_search=search)

@app.route('/unit/add', methods=['GET', 'POST'])
def add_unit():
    """添加单位"""
    db = load_database()
    
    if request.method == 'POST':
        content = request.form.get('content', '').strip()
        unit_type = request.form.get('type', '汉字')
        category = request.form.get('category', '默认分类')
        
        if not content:
            return jsonify({"error": "内容不能为空"}), 400
        
        # 检查是否已存在
        existing = next((u for u in db["units"] if u["content"] == content and u["type"] == unit_type), None)
        if existing:
            return jsonify({"error": "该单位已存在"}), 400
        
        new_unit = {
            "id": datetime.now().strftime("%Y%m%d%H%M%S%f"),
            "content": content,
            "type": unit_type,
            "category": category,
            "status": "未处理",
            "attributes": {},
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        
        db["units"].append(new_unit)
        save_database(db)
        
        return jsonify({"success": True, "unit": new_unit})
    
    return render_template('add_unit.html', 
                         categories=db["categories"],
                         attribute_rules=db["attribute_rules"])

@app.route('/unit/<unit_id>', methods=['GET', 'POST'])
def edit_unit(unit_id):
    """编辑单位"""
    db = load_database()
    unit = next((u for u in db["units"] if u["id"] == unit_id), None)
    
    if not unit:
        return jsonify({"error": "单位不存在"}), 404
    
    if request.method == 'POST':
        # 更新基本信息
        unit["content"] = request.form.get('content', unit["content"])
        unit["category"] = request.form.get('category', unit["category"])
        unit["status"] = request.form.get('status', unit["status"])
        
        # 更新属性
        attributes = {}
        for key, value in request.form.items():
            if key.startswith('attr_') and value.strip():
                attr_name = key[5:]  # 去掉 'attr_' 前缀
                attributes[attr_name] = value.strip()
        
        unit["attributes"] = attributes
        unit["updated_at"] = datetime.now().isoformat()
        
        save_database(db)
        return jsonify({"success": True, "unit": unit})
    
    return render_template('edit_unit.html', 
                         unit=unit,
                         categories=db["categories"],
                         attribute_rules=db["attribute_rules"])

@app.route('/unit/<unit_id>/delete', methods=['POST'])
def delete_unit(unit_id):
    """删除单位"""
    db = load_database()
    db["units"] = [u for u in db["units"] if u["id"] != unit_id]
    save_database(db)
    return jsonify({"success": True})

@app.route('/units/batch_add', methods=['GET', 'POST'])
def batch_add_units():
    """批量添加单位"""
    db = load_database()
    
    if request.method == 'POST':
        content_list = request.form.get('content_list', '').strip()
        unit_type = request.form.get('type', '汉字')
        category = request.form.get('category', '默认分类')
        auto_fill_pinyin = request.form.get('auto_fill_pinyin') == 'on'
        
        if not content_list:
            return jsonify({"error": "内容不能为空"}), 400
        
        # 分割内容（支持换行、逗号、空格分隔）
        items = []
        for line in content_list.split('\n'):
            for item in line.replace(',', ' ').split():
                item = item.strip()
                if item:
                    items.append(item)
        
        added_count = 0
        skipped_count = 0
        
        for item in items:
            # 检查是否已存在
            existing = next((u for u in db["units"] if u["content"] == item and u["type"] == unit_type), None)
            if existing:
                skipped_count += 1
                continue
            
            new_unit = {
                "id": datetime.now().strftime("%Y%m%d%H%M%S%f") + str(added_count),
                "content": item,
                "type": unit_type,
                "category": category,
                "status": "未处理",
                "attributes": {},
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            }
            
            # 如果是汉字且启用自动填充拼音，可以在此处添加拼音逻辑
            # 这里简化处理，实际可以集成 pypinyin 库
            
            db["units"].append(new_unit)
            added_count += 1
        
        save_database(db)
        return jsonify({"success": True, "added": added_count, "skipped": skipped_count})
    
    return render_template('batch_add.html', 
                         categories=db["categories"],
                         attribute_rules=db["attribute_rules"])

@app.route('/rules')
def manage_rules():
    """管理属性规则"""
    db = load_database()
    return render_template('rules.html', attribute_rules=db["attribute_rules"])

@app.route('/rules/add', methods=['POST'])
def add_rule():
    """添加属性规则"""
    db = load_database()
    
    rule_name = request.form.get('rule_name', '').strip()
    rule_type = request.form.get('rule_type', 'text')
    description = request.form.get('description', '').strip()
    options = request.form.get('options', '').strip()
    
    if not rule_name:
        return jsonify({"error": "规则名称不能为空"}), 400
    
    if rule_name in db["attribute_rules"]:
        return jsonify({"error": "该规则已存在"}), 400
    
    rule_config = {
        "type": rule_type,
        "description": description,
        "options": [opt.strip() for opt in options.split(',')] if options else [],
        "created_at": datetime.now().isoformat()
    }
    
    db["attribute_rules"][rule_name] = rule_config
    save_database(db)
    
    return jsonify({"success": True})

@app.route('/rules/<rule_name>/delete', methods=['POST'])
def delete_rule(rule_name):
    """删除属性规则"""
    db = load_database()
    if rule_name in db["attribute_rules"]:
        del db["attribute_rules"][rule_name]
        save_database(db)
    return jsonify({"success": True})

@app.route('/categories')
def manage_categories():
    """管理分类"""
    db = load_database()
    return render_template('categories.html', categories=db["categories"])

@app.route('/categories/add', methods=['POST'])
def add_category():
    """添加分类"""
    db = load_database()
    
    category_name = request.form.get('category_name', '').strip()
    
    if not category_name:
        return jsonify({"error": "分类名称不能为空"}), 400
    
    if category_name in db["categories"]:
        return jsonify({"error": "该分类已存在"}), 400
    
    db["categories"].append(category_name)
    save_database(db)
    
    return jsonify({"success": True})

@app.route('/api/stats')
def get_stats():
    """获取统计信息 API"""
    db = load_database()
    
    total = len(db["units"])
    processed = sum(1 for u in db["units"] if u.get("status") == "已完成")
    processing = sum(1 for u in db["units"] if u.get("status") == "处理中")
    unprocessed = sum(1 for u in db["units"] if u.get("status") == "未处理" or not u.get("status"))
    
    # 按类型统计
    type_stats = {}
    for unit in db["units"]:
        t = unit.get("type", "未知")
        if t not in type_stats:
            type_stats[t] = {"total": 0, "processed": 0}
        type_stats[t]["total"] += 1
        if unit.get("status") == "已完成":
            type_stats[t]["processed"] += 1
    
    return jsonify({
        "total": total,
        "processed": processed,
        "processing": processing,
        "unprocessed": unprocessed,
        "remaining": unprocessed + processing,
        "type_stats": type_stats,
        "progress_percentage": round(processed / total * 100, 2) if total > 0 else 0
    })

if __name__ == '__main__':
    print("=" * 60)
    print("汉字数据管理系统 - Web 可视化版本")
    print("=" * 60)
    print("\n系统启动中...")
    print("\n访问地址：http://localhost:5000")
    print("\n功能说明:")
    print("  - 首页：查看整体统计和进度可视化")
    print("  - 单位管理：添加、编辑、删除汉字/单词等单位")
    print("  - 批量添加：一次性导入多个单位")
    print("  - 规则管理：自定义属性描述规则")
    print("  - 分类管理：创建和管理分类")
    print("\n按 Ctrl+C 停止服务")
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
