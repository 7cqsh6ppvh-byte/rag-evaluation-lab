def test_health_endpoint():
    from unittest.mock import MagicMock, patch

    mock_db = MagicMock()
    mock_redis = MagicMock()
    mock_redis.ping.return_value = True

    with (
        patch("rag_lab.main.db_manager", mock_db),
        patch("rag_lab.main.redis_manager", mock_redis),
    ):
        from fastapi.testclient import TestClient
        from rag_lab.main import app

        with TestClient(app) as client:
            response = client.get("/health")
            assert response.status_code == 200
            assert response.json()["service"] == "rag-evaluation-lab"
            assert "dependencies" in response.json()
