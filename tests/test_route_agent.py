# tests/test_route_agent.py
from unittest.mock import patch, MagicMock
from agents.route_agent import classify

def test_classify_returns_chat_for_simple_query():
    mock_response = MagicMock()
    mock_response.content[0].text = "chat"
    with patch("agents.route_agent.client.messages.create", return_value=mock_response):
        result = classify("帮我翻译：Hello World")
    assert result == "chat"

def test_classify_returns_code_for_coding_task():
    mock_response = MagicMock()
    mock_response.content[0].text = "code"
    with patch("agents.route_agent.client.messages.create", return_value=mock_response):
        result = classify("写一个 FastAPI 的 /hello 接口")
    assert result == "code"

def test_classify_defaults_to_chat_on_unexpected_output():
    mock_response = MagicMock()
    mock_response.content[0].text = "  CODE  \n"
    with patch("agents.route_agent.client.messages.create", return_value=mock_response):
        result = classify("写一个接口")
    assert result == "code"

def test_classify_defaults_to_chat_on_unknown():
    mock_response = MagicMock()
    mock_response.content[0].text = "unknown_gibberish"
    with patch("agents.route_agent.client.messages.create", return_value=mock_response):
        result = classify("something")
    assert result == "chat"
