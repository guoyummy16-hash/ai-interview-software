"""从 CS-Notes GitHub 仓库的完整 markdown 笔记构建知识库。

来源仓库: https://github.com/CyC2018/CS-Notes (185k+ stars)
下载方式: gh-proxy.com 镜像下载 zip

用法:
    python scripts/build_kb_from_csnotes.py
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(override=True)

SOURCE_DIR = ROOT_DIR.parent / "github-kb-source" / "cs-notes" / "CS-Notes-master" / "notes"
KB_DIR = ROOT_DIR / "knowledge_base"

# 每个方向的文件选择和最大条目数
FILE_MAP = {
    "algorithms.md": [
        ("算法 - 排序.md", 5),
        ("算法 - 并查集.md", 3),
        ("Leetcode 题解 - 动态规划.md", 4),
        ("Leetcode 题解 - 二分查找.md", 3),
        ("Leetcode 题解 - 树.md", 3),
        ("Leetcode 题解 - 链表.md", 3),
        ("Leetcode 题解 - 哈希表.md", 3),
        ("Leetcode 题解 - 贪心思想.md", 3),
    ],
    "computer_network.md": [
        ("计算机网络 - 概述.md", 4),
        ("计算机网络 - 网络层.md", 5),
        ("计算机网络 - 传输层.md", 4),
        ("计算机网络 - 应用层.md", 4),
        ("计算机网络 - 链路层.md", 3),
        ("HTTP.md", 5),
        ("Socket.md", 3),
    ],
    "operating_system.md": [
        ("计算机操作系统 - 概述.md", 3),
        ("计算机操作系统 - 进程管理.md", 5),
        ("计算机操作系统 - 死锁.md", 4),
        ("计算机操作系统 - 内存管理.md", 4),
        ("计算机操作系统 - 链接.md", 2),
        ("Linux.md", 4),
    ],
    "database.md": [
        ("MySQL.md", 6),
        ("Redis.md", 5),
        ("数据库系统原理.md", 5),
        ("SQL.md", 3),
    ],
    "backend.md": [
        ("Java 并发.md", 6),
        ("Java 容器.md", 5),
        ("Java 虚拟机.md", 5),
        ("Java 基础.md", 4),
        ("分布式.md", 4),
        ("缓存.md", 3),
        ("消息队列.md", 2),
        ("集群.md", 3),
    ],
    "software_engineering.md": [
        ("设计模式.md", 6),
        ("面向对象思想.md", 4),
        ("代码可读性.md", 3),
        ("Git.md", 3),
    ],
}


def get_client() -> tuple[OpenAI, str]:
    api_key = os.getenv("OPENAI_API_KEY", "")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com")
    model = os.getenv("OPENAI_MODEL", "deepseek-chat")
    return OpenAI(api_key=api_key, base_url=base_url), model


def split_sections(markdown: str) -> list[tuple[str, str]]:
    parts = re.split(r"(?=^## )", markdown, flags=re.MULTILINE)
    sections = []
    for part in parts:
        part = part.strip()
        if not part.startswith("## "):
            continue
        lines = part.split("\n", 1)
        heading = lines[0].strip()
        body = lines[1].strip() if len(lines) > 1 else ""
        if len(body) >= 150:
            sections.append((heading, body))
    return sections


def convert_section(heading: str, body: str, topic: str, client: OpenAI, model: str) -> str | None:
    title = heading.replace("## ", "").strip()
    prompt = f"""你是一名面试题库编辑，请将以下计算机技术笔记转换为一个面试 Q&A 条目。

方向：{topic}
笔记标题：{title}
笔记内容（节选，最多2000字）：
{body[:2000]}

要求：
1. 问题要像面试官真实会问的，具体、有深度
2. 参考答案基于笔记内容整理，200-400字，涵盖关键原理
3. 标签3-5个，用顿号分隔

只输出以下格式，不要多余内容：
## {title}
问题：[面试问题]
参考答案：[参考答案]
标签：[标签1、标签2、标签3]
"""
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=800,
        )
        text = resp.choices[0].message.content or ""
        if "问题：" in text and "参考答案：" in text and "标签：" in text:
            if not text.startswith("## "):
                text = f"## {title}\n" + text
            return text
    except Exception as e:
        print(f"    API error: {e}")
    return None


def main() -> None:
    if not SOURCE_DIR.exists():
        print(f"错误: 源目录不存在 {SOURCE_DIR}")
        sys.exit(1)

    client, model = get_client()
    total_generated = 0
    stats: dict[str, int] = {}

    for kb_name, files in FILE_MAP.items():
        entries: list[str] = []
        print(f"\n=== {kb_name} ===")

        for src_name, max_sections in files:
            src_path = SOURCE_DIR / src_name
            if not src_path.exists():
                print(f"  跳过（不存在）: {src_name}")
                continue

            markdown = src_path.read_text(encoding="utf-8")
            sections = split_sections(markdown)
            print(f"  {src_name}: {len(sections)} 个有效章节, 取前 {max_sections}")

            count = 0
            for heading, body in sections:
                if count >= max_sections:
                    break
                result = convert_section(heading, body, kb_name.replace(".md", ""), client, model)
                if result:
                    entries.append(result)
                    count += 1
                    print(f"    OK: {heading.replace('## ', '')[:40]}")
                else:
                    print(f"    SKIP: {heading.replace('## ', '')[:40]}")

        # Write to knowledge base (completely replace)
        kb_path = KB_DIR / kb_name
        header = f"# {kb_name.replace('.md', '').replace('_', ' ')}\n\n"
        header += f"> 来源: [CyC2018/CS-Notes](https://github.com/CyC2018/CS-Notes) (GitHub 185k+ stars)\n"
        header += f"> 本文件由 DeepSeek API 从原始 Markdown 笔记自动转换为 Q&A 格式\n\n"
        kb_path.write_text(header + "\n\n".join(entries), encoding="utf-8")
        print(f"  -> 写入 {len(entries)} 条到 {kb_name}")
        stats[kb_name] = len(entries)
        total_generated += len(entries)

    print(f"\n=== 完成 ===")
    print(f"总计: {total_generated} 条")
    for name, count in stats.items():
        print(f"  {name}: {count} 条")
    print(f"\n运行 python scripts/build_kb_index.py 查看完整统计")


if __name__ == "__main__":
    main()
