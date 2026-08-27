from src.services.rag_engine import RAGEngine


def test_rag_loads_knowledge() -> None:
    rag = RAGEngine()
    assert len(rag.chunks) >= 1


def test_rag_generates_question() -> None:
    rag = RAGEngine()
    question = rag.generate_question("后端开发", "RAG知识库考察", ["MySQL", "Redis"])
    assert question.question
    assert question.reference_answer
