from main import build_reply_text, search_knowledge


def run_case(query: str) -> None:
    results = search_knowledge(query)
    print("=" * 60)
    print(f"QUERY: {query}")
    print(build_reply_text(query, results))


if __name__ == "__main__":
    test_queries = [
        "PDF印刷のやり方を教えて",
        "レイヤの線色を変えたい",
        "A3で尺度が合わない",
        "文字化けして読めない",
        "線が印刷されない",
        "まったく関係ない質問",
    ]
    for q in test_queries:
        run_case(q)
