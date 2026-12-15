from app.services.embeddings import create_embedding
from app.services.search import (
    _rank_search_results,
    has_exact_section_reference,
    search_documents,
)


def test_exact_section_reference_does_not_match_a_longer_section_number():
    question = "What does § 1 regulate?"

    assert has_exact_section_reference(question, "§ 1 Subject matter")
    assert not has_exact_section_reference(question, "§ 10 Other provisions")
    assert not has_exact_section_reference(question, "§ 175 Final provisions")
    assert not has_exact_section_reference(question, "§ 1a Special provisions")


def test_search_ranking_preserves_all_top_chunks_for_explicit_section_references():
    rows = [
        ("law.pdf", 18, chunk_id, content, distance)
        for chunk_id, content, distance in (
            (1, "§ 42a applicants spouse", 0.1),
            (2, "§ 42a applicants minor child", 0.2),
            (3, "§ 42a applicants guardian", 0.3),
            (4, "§ 42a additional conditions", 0.4),
            (5, "§ 42a other categories", 0.5),
        )
    ]

    for question in ("Who may apply under § 42a?", "Who may apply under Section 42a?"):
        assert _rank_search_results(rows, [], question, 5) == rows


def test_search_ranking_limits_same_page_chunks_and_backfills_from_other_pages():
    rows = [
        ("law.pdf", page, chunk_id, f"content {chunk_id}", distance)
        for page, chunk_id, distance in (
            (1, 1, 0.1),
            (1, 2, 0.2),
            (1, 3, 0.3),
            (2, 4, 0.4),
            (3, 5, 0.5),
        )
    ]

    results = _rank_search_results(rows, [], "Which conditions apply?", 5)

    assert [(row[1], row[2]) for row in results] == [
        (1, 1),
        (1, 2),
        (2, 4),
        (3, 5),
        (1, 3),
    ]


def test_search_documents_returns_list_of_results():
    question = "What skills are listed in the document?"
    query_vector = create_embedding(question)
    results = search_documents(query_vector)

    assert isinstance(results, list)
    assert all(len(item) >= 5 for item in results)
