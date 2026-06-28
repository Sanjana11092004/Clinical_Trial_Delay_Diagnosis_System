import pytest
import os
from unittest.mock import patch
from app.ai.llm_service import AIInsightEngine

@pytest.fixture
def mock_data():
    analytics = {"kpis": {"total_planned": 100}}
    rca = [{"Root Cause": "Test Issue"}]
    return analytics, rca

def test_prompt_generation(mock_data):
    engine = AIInsightEngine()
    analytics, rca = mock_data
    prompt = engine._build_prompt(analytics, rca)
    
    assert "Test Issue" in prompt
    assert "total_planned" in prompt
    assert "Executive Summary" in prompt

@patch.dict(os.environ, {}, clear=True)
def test_fallback_when_no_api_key(mock_data):
    engine = AIInsightEngine()
    analytics, rca = mock_data
    
    result = engine.generate_insights(analytics, rca)
    
    assert result["Executive Summary"].startswith("The AI insight engine is currently operating in offline mode")
    assert len(result["Explanations"]) == 1
    assert result["Explanations"][0]["Root Cause"] == "Test Issue"
    assert "Recommendations" in result

@patch('app.ai.llm_service.Groq')
def test_groq_api_failure_fallback(MockGroq, mock_data):
    # Initialize engine with a fake key
    with patch.dict(os.environ, {"GROQ_API_KEY": "fake_key"}):
        engine = AIInsightEngine()
        
    # Make the mock throw an exception when creating completion
    mock_client = MockGroq.return_value
    mock_client.chat.completions.create.side_effect = Exception("API Error")
    
    analytics, rca = mock_data
    # Set max_retries to 1 for faster test
    result = engine.generate_insights(analytics, rca, max_retries=1)
    
    assert result["Executive Summary"].startswith("The AI insight engine is currently operating in offline mode")
