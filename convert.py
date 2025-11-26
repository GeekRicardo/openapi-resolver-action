#!/usr/bin/env python3
"""
OpenAPI Resolver for FastMCP
Convert Swagger 2.0 to OpenAPI 3.0 and resolve all $ref references
"""
import json
import requests
import copy
import sys
import argparse
import os
from pathlib import Path
from typing import Any, Dict, Set

def load_document(file_path: str) -> Dict[str, Any]:
    """加载 JSON 或 YAML 文档"""
    print(f"📖 读取文档: {file_path}")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 尝试解析 JSON
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass
    
    # 尝试解析 YAML
    try:
        import yaml
        return yaml.safe_load(content)
    except Exception as e:
        raise ValueError(f"无法解析文件 {file_path}，既不是有效的 JSON 也不是 YAML: {e}")

def convert_swagger_to_openapi3(swagger_doc: Dict[str, Any]) -> Dict[str, Any]:
    """使用 Swagger Converter API 转换"""
    print(f"🔄 转换 Swagger 2.0 -> OpenAPI 3.0...")
    
    response = requests.post(
        "https://converter.swagger.io/api/convert",
        json=swagger_doc,
        headers={"Content-Type": "application/json"},
        timeout=30
    )
    response.raise_for_status()
    return response.json()

def resolve_all_refs(doc: Dict[str, Any]) -> Dict[str, Any]:
    """递归解析所有 $ref 引用，展开为内联定义"""
    print(f"🔄 递归展开所有 $ref 引用...")
    
    components = doc.get('components', {}).get('schemas', {})
    resolved_count = 0
    circular_refs = []
    
    def resolve_ref(obj: Any, visited: Set[str] = None, depth: int = 0, path: str = "") -> Any:
        nonlocal resolved_count
        
        if visited is None:
            visited = set()
        
        # 防止无限递归
        if depth > 50:
            print(f"   ⚠️  达到最大递归深度 at {path}")
            return obj
            
        if isinstance(obj, dict):
            if '$ref' in obj:
                ref_path = obj['$ref']
                
                # 只处理本地引用
                if not ref_path.startswith('#/'):
                    return obj
                
                schema_name = ref_path.split('/')[-1]
                
                # 检测循环引用
                if schema_name in visited:
                    if schema_name not in circular_refs:
                        circular_refs.append(schema_name)
                        print(f"   🔄 检测到循环引用: {schema_name} at {path}")
                    return obj
                
                if schema_name in components:
                    resolved_count += 1
                    visited_copy = visited.copy()
                    visited_copy.add(schema_name)
                    
                    # 深拷贝并递归解析
                    resolved = copy.deepcopy(components[schema_name])
                    return resolve_ref(resolved, visited_copy, depth + 1, f"{path}.{schema_name}")
                else:
                    print(f"   ⚠️  找不到引用: {ref_path} at {path}")
                    return obj
                    
            # 递归处理对象的所有属性
            return {k: resolve_ref(v, visited, depth, f"{path}.{k}") for k, v in obj.items()}
        
        elif isinstance(obj, list):
            return [resolve_ref(item, visited, depth, f"{path}[{i}]") for i, item in enumerate(obj)]
        
        return obj
    
    # 处理整个文档
    resolved_doc = resolve_ref(doc)
    
    print(f"   ✅ 共展开 {resolved_count} 个引用")
    if circular_refs:
        print(f"   🔄 保留了 {len(circular_refs)} 个循环引用: {', '.join(circular_refs[:5])}")
    
    return resolved_doc

def main():
    parser = argparse.ArgumentParser(description='OpenAPI Resolver for FastMCP')
    parser.add_argument('--input', required=True, help='Input Swagger/OpenAPI file path')
    parser.add_argument('--output', required=True, help='Output resolved OpenAPI file path')
    parser.add_argument('--convert-from-swagger', default='true', 
                       help='Convert from Swagger 2.0 to OpenAPI 3.0')
    
    args = parser.parse_args()
    
    try:
        # 确保输出目录存在
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        
        # 1. 加载文档
        doc = load_document(args.input)
        
        # 2. 转换（如果需要）
        if args.convert_from_swagger.lower() == 'true':
            # 检查是否是 Swagger 2.0
            if doc.get('swagger') == '2.0':
                doc = convert_swagger_to_openapi3(doc)
            else:
                print(f"ℹ️  文档已经是 OpenAPI 3.x，跳过转换")
        
        # 3. 展开引用
        resolved_doc = resolve_all_refs(doc)
        
        # 4. 保存
        print(f"💾 保存到 {args.output}...")
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(resolved_doc, f, indent=2, ensure_ascii=False)
        
        # 5. 验证并输出统计信息
        paths_count = len(resolved_doc.get('paths', {}))
        schemas_count = len(resolved_doc.get('components', {}).get('schemas', {}))
        
        print(f"\n✅ 完成！")
        print(f"   输入文件: {args.input}")
        print(f"   输出文件: {args.output}")
        print(f"   API 路径数: {paths_count}")
        print(f"   Schema 数: {schemas_count}")
        
        # 设置 GitHub Actions 输出
        if 'GITHUB_OUTPUT' in os.environ:
            with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
                f.write(f"paths-count={paths_count}\n")
                f.write(f"schemas-count={schemas_count}\n")
        
    except Exception as e:
        print(f"\n❌ 错误: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
