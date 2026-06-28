import os
import json
import time
from typing import Dict, Any, List
from groq import Groq
from dotenv import load_dotenv
from app.core.logger import get_logger

load_dotenv()

logger = get_logger(__name__)

class AIInsightEngine:
    def __init__(self):
        self.api_key = os.environ.get("GROQ_API_KEY")
        self.model_name = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
        
        if self.api_key:
            self.client = Groq(api_key=self.api_key)
        else:
            self.client = None
            logger.warning("GROQ_API_KEY is not set in environment variables. AI operations will return mock data or fail gracefully.")

    def _build_prompt(self, analytics_results: Dict[str, Any], rca_results: List[Dict[str, Any]]) -> str:
        prompt = f"""
You are an expert Clinical Trial Operations Consultant.
Analyze the following structured analytics and root cause data for a clinical trial and provide business insights.
Do NOT calculate new metrics or identify new root causes. Rely entirely on the provided data.

ANALYTICS DATA:
{json.dumps(analytics_results, indent=2)}

ROOT CAUSE DATA:
{json.dumps(rca_results, indent=2)}

Return your response ONLY as a valid JSON object matching the following structure exactly. Do not include markdown formatting like ```json in the output, just the raw JSON object.
{{
  "Executive Summary": "A concise 2-3 sentence overview of the trial's health based on the data.",
  "AI-generated Insights": [
    "Insight 1 (e.g., pointing out a correlation between low staff and severe delays)",
    "Insight 2"
  ],
  "Explanations": [
    {{
      "Root Cause": "The exact name of the root cause from the input data",
      "Business-friendly Explanation": "A plain-english explanation of why this is happening and what it means for the trial"
    }}
  ],
  "Recommendations": [
    {{
      "Action": "A specific, prioritized corrective action",
      "Rationale": "Why this action addresses the root cause",
      "Expected Business Impact": "The predicted outcome (e.g., 'Will increase monthly enrollment by 15%')"
    }}
  ]
}}
"""
        return prompt

    def generate_insights(self, analytics_results: Dict[str, Any], rca_results: List[Dict[str, Any]], max_retries: int = 3) -> Dict[str, Any]:
        logger.info("Generating AI insights...")
        
        if not self.client:
            logger.error("Groq client not initialized. Returning fallback payload.")
            return self._fallback_response(rca_results)
            
        prompt = self._build_prompt(analytics_results, rca_results)
        
        for attempt in range(max_retries):
            try:
                # Use the configured model
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant that strictly outputs JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.2
                )
                
                content = response.choices[0].message.content
                if not content:
                    raise ValueError("Empty response received from Groq.")
                
                result = json.loads(content)
                logger.info("Successfully generated AI insights.")
                return result
                
            except Exception as e:
                logger.warning(f"Attempt {attempt + 1} failed: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(2)
                else:
                    logger.error("Max retries exceeded for AI Insight Engine.")
                    return self._fallback_response(rca_results)
                    
        return self._fallback_response(rca_results)

    def _fallback_response(self, rca_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Provides a graceful fallback when the LLM API is unavailable."""
        explanations = []
        for rca in rca_results:
            explanations.append({
                "Root Cause": rca.get("Root Cause", "Unknown Issue"),
                "Business-friendly Explanation": f"The system detected {rca.get('Root Cause', 'an issue')} in the trial data. Please review the affected sites."
            })
            
        return {
            "Executive Summary": "The AI insight engine is currently operating in offline mode. Please refer to the raw analytics and RCA outputs.",
            "AI-generated Insights": ["AI processing is currently disabled or unreachable."],
            "Explanations": explanations,
            "Recommendations": [
                {
                    "Action": "Verify API Keys",
                    "Rationale": "The LLM could not be reached, indicating a missing API key or network failure.",
                    "Expected Business Impact": "Restores AI insights and automated recommendations."
                }
            ]
        }
