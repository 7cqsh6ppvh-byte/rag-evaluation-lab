"""Golden-question runner + strategy-comparison tests (deterministic, offline)."""

from shared_core.docparse import ChunkStrategy

from rag_lab.runner import (
    GoldenRunner,
    RetrievalConfig,
    compare_strategies,
    load_golden_questions,
    load_sample_corpus,
)


class TestDatasetLoaders:
    def test_load_goldens(self):
        questions = load_golden_questions()
        assert len(questions) == 10
        assert all("query" in q and "gold_contexts" in q for q in questions)

    def test_load_corpus(self):
        docs = load_sample_corpus()
        assert len(docs) >= 3
        assert all(d["content"] for d in docs)


class TestGoldenRunner:
    def test_run_self_contained(self, goldens):
        run = GoldenRunner().run(goldens, config=RetrievalConfig(name="self"))
        assert run.metrics["questions"] == 10
        assert 0.0 <= run.metrics["avg_hit_rate"] <= 1.0
        assert len(run.results) == 10

    def test_run_with_corpus(self, goldens, corpus):
        run = GoldenRunner().run(
            goldens, config=RetrievalConfig(name="semantic"), documents=corpus
        )
        assert run.strategy == "semantic"
        assert run.config["chunk_strategy"] == "semantic"

    def test_run_is_deterministic(self, goldens, corpus):
        m1 = GoldenRunner().run(goldens, documents=corpus).metrics
        m2 = GoldenRunner().run(goldens, documents=corpus).metrics
        assert m1 == m2

    def test_golden_output_corpus_metrics(self, goldens, corpus):
        # Pin the bundled-corpus aggregate so retrieval quality can't silently drift.
        run = GoldenRunner().run(
            goldens, config=RetrievalConfig(name="semantic"), documents=corpus
        )
        assert run.metrics["avg_hit_rate"] == 0.4
        assert run.metrics["avg_citation_coverage"] == 1.0

    def test_topk_increases_hit_rate(self, goldens):
        low = (
            GoldenRunner()
            .run(goldens, config=RetrievalConfig(name="k3", top_k=3))
            .metrics["avg_hit_rate"]
        )
        high = (
            GoldenRunner()
            .run(goldens, config=RetrievalConfig(name="k10", top_k=10))
            .metrics["avg_hit_rate"]
        )
        assert high >= low

    def test_run_with_mocked_llm_records_telemetry(self, goldens):
        mocked = {q["query"]: "A grounded answer [1]." for q in goldens}
        run = GoldenRunner().run(
            goldens, config=RetrievalConfig(name="llm"), mocked_answers=mocked
        )
        assert run.telemetry["total_requests"] == 10
        assert run.telemetry["estimated_cost"] >= 0.0

    def test_result_serialization(self, goldens):
        run = GoldenRunner().run([goldens[0]])
        d = run.to_dict()
        assert "results" in d and "metrics" in d and "telemetry" in d
        assert "judges" in d["results"][0]


class TestStrategyComparison:
    def test_compare_diffs_metrics(self, goldens, corpus):
        cmp = compare_strategies(
            goldens,
            RetrievalConfig(name="semantic", chunk_strategy=ChunkStrategy.SEMANTIC),
            RetrievalConfig(name="fixed", chunk_strategy=ChunkStrategy.FIXED),
            documents=corpus,
        )
        assert set(cmp.deltas) == {
            "avg_hit_rate",
            "avg_groundedness",
            "avg_citation_coverage",
        }
        assert cmp.winner in {"semantic", "fixed", "tie"}

    def test_compare_identical_configs_is_tie(self, goldens, corpus):
        cfg_a = RetrievalConfig(name="a", chunk_strategy=ChunkStrategy.SEMANTIC)
        cfg_b = RetrievalConfig(name="b", chunk_strategy=ChunkStrategy.SEMANTIC)
        cmp = compare_strategies(goldens, cfg_a, cfg_b, documents=corpus)
        assert cmp.deltas["avg_hit_rate"] == 0.0
        assert cmp.winner == "tie"

    def test_compare_serializes(self, goldens, corpus):
        cmp = compare_strategies(
            goldens,
            RetrievalConfig(name="a"),
            RetrievalConfig(name="b", chunk_size=128),
            documents=corpus,
        )
        d = cmp.to_dict()
        assert "baseline" in d and "candidate" in d and "deltas" in d
