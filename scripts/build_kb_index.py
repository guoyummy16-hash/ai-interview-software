import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from src.services.rag_engine import RAGEngine
from config.settings import KNOWLEDGE_DIR


def main() -> None:
    rag = RAGEngine()
    print(f"知识库加载完成，共 {len(rag.chunks)} 条知识条目。")
    print(f"知识库目录：{KNOWLEDGE_DIR}")
    print()

    per_file: dict[str, int] = {}
    all_tags: set[str] = set()
    for chunk in rag.chunks:
        per_file[chunk.source] = per_file.get(chunk.source, 0) + 1
        all_tags.update(chunk.tags)

    print("各文件条目数：")
    for source, count in sorted(per_file.items()):
        print(f"  {source}: {count} 条")

    print(f"\n覆盖标签数：{len(all_tags)}")
    print(f"标签列表：{', '.join(sorted(all_tags))}")

    print("\n前 5 条条目预览：")
    for chunk in rag.chunks[:5]:
        print(f"  [{chunk.source}] {chunk.question}")
        print(f"    标签：{', '.join(chunk.tags)}")

    print(f"\n检索测试（查询 'Redis 缓存'）：")
    results = rag.retrieve("Redis 缓存", top_k=3)
    for r in results:
        print(f"  - {r.question}")


if __name__ == "__main__":
    main()
