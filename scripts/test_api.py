import requests


BASE_URL = "http://127.0.0.1:8000"


def test_health():
    response = requests.get(f"{BASE_URL}/health", timeout=30)
    response.raise_for_status()

    print("\nHEALTH:")
    print(response.json())


def test_ask():
    payload = {
        "question": "What are the Know Your Customer requirements for high risk customers?",
        "region_cluster": "india",
    }

    response = requests.post(
        f"{BASE_URL}/ask",
        json=payload,
        timeout=180,
    )
    response.raise_for_status()

    print("\nREGULATORY Q&A RESPONSE:")
    data = response.json()
    print(data.get("answer", ""))
    print("\nCITATIONS:")
    for citation in data.get("citations", []):
        print(
            f"- {citation.get('citation_id')} | "
            f"{citation.get('document_title')} | "
            f"Page {citation.get('page_number')}"
        )


def test_transaction_check():
    payload = {
        "transaction_description": (
            "Cross-border payment of $2M to a non-KYC verified entity "
            "in a high-risk jurisdiction"
        )
    }

    response = requests.post(
        f"{BASE_URL}/check-transaction",
        json=payload,
        timeout=300,
    )
    response.raise_for_status()

    print("\nTRANSACTION CHECK RESPONSE:")
    data = response.json()

    print("\nASSESSMENT:")
    print(data.get("assessment", ""))

    print("\nGUARDRAIL NOTES:")
    print(data.get("guardrail_notes", ""))

    print("\nCITATIONS:")
    for citation in data.get("citations", []):
        print(
            f"- {citation.get('citation_id')} | "
            f"{citation.get('document_title')} | "
            f"Page {citation.get('page_number')}"
        )


if __name__ == "__main__":
    test_health()
    test_ask()
    test_transaction_check()