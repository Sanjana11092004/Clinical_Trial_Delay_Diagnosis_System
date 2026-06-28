from typing import List, Dict, Any
from app.core.logger import get_logger

logger = get_logger(__name__)

class RecommendationEngine:
    def __init__(self):
        # A simple knowledge base mapping root causes to standard recommendations
        self.knowledge_base = {
            "Severe Site Activation Delays": {
                "Action": "Escalate contract negotiations and allocate dedicated activation staff.",
                "Priority": "High",
                "Timeline": "Immediate",
                "Impact": "Accelerates site initiation, preventing compounding enrollment delays.",
                "Rationale": "Activation delays over 30 days usually stem from bureaucratic bottlenecks that require executive escalation."
            },
            "Chronic Under-enrollment": {
                "Action": "Implement targeted digital recruitment campaigns for underperforming sites.",
                "Priority": "High",
                "Timeline": "Short-term",
                "Impact": "Increases patient funnel volume by addressing top-of-funnel shortage.",
                "Rationale": "Under-enrolling sites often lack patient awareness in their catchment area."
            },
            "High Screening Failure Rate": {
                "Action": "Review protocol inclusion/exclusion criteria with medical monitors.",
                "Priority": "Medium",
                "Timeline": "Short-term",
                "Impact": "Improves conversion rate from screened to eligible.",
                "Rationale": "A failure rate >= 40% suggests the protocol might be overly restrictive."
            },
            "High Dropout Rate": {
                "Action": "Introduce patient retention programs (e.g., travel stipends, better communication).",
                "Priority": "Medium",
                "Timeline": "Long-term",
                "Impact": "Retains enrolled patients through the duration of the trial.",
                "Rationale": "Dropouts > 10% indicate patient burden or adverse event management issues."
            },
            "Low Staffing or Junior Investigators": {
                "Action": "Deploy Clinical Research Associates (CRAs) to conduct on-site training.",
                "Priority": "Low",
                "Timeline": "Long-term",
                "Impact": "Improves site operational capacity and data quality.",
                "Rationale": "Junior staff often lack the experience to handle complex trial protocols efficiently."
            }
        }
        
    def generate_recommendations(
        self, 
        analytics_results: Dict[str, Any], 
        rca_results: List[Dict[str, Any]], 
        ai_insights: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        
        logger.info("Generating prioritized recommendations...")
        recommendations = []
        
        for rca in rca_results:
            root_cause = rca.get("Root Cause", "")
            severity = rca.get("Severity", "Low")
            
            # Lookup standard recommendation
            rec_template = self.knowledge_base.get(
                root_cause, 
                {
                    "Action": f"Investigate further into {root_cause}.",
                    "Priority": severity,
                    "Timeline": "Short-term",
                    "Impact": "Unknown",
                    "Rationale": "Standard remediation not defined for this issue."
                }
            )
            
            # We map AI insights if available as extra context, but rely on rules for the core logic
            ai_rationale = ""
            if ai_insights and "Explanations" in ai_insights:
                for expl in ai_insights["Explanations"]:
                    if expl.get("Root Cause") == root_cause:
                        ai_rationale = expl.get("Business-friendly Explanation", "")
            
            recommendation = {
                "Mapped Root Cause": root_cause,
                "Action": rec_template["Action"],
                "Priority": rec_template["Priority"],
                "Timeline": rec_template["Timeline"],
                "Expected Business Impact": rec_template["Impact"],
                "Rationale": rec_template["Rationale"] if not ai_rationale else f"{rec_template['Rationale']} (AI Note: {ai_rationale})"
            }
            recommendations.append(recommendation)
            
        # Sort recommendations by Priority (High > Medium > Low)
        priority_map = {"High": 3, "Medium": 2, "Low": 1}
        recommendations.sort(key=lambda x: priority_map.get(x["Priority"], 0), reverse=True)
        
        logger.info(f"Generated {len(recommendations)} recommendations.")
        return recommendations
