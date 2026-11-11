"""This script houses all the utility methods used for
trace classification and analysis.
"""

import re


# ==================== Global Variables ====================

# Custom regular expressions tailored to ATIF trace log
PATTERNS = {
    # Matches planning, investigative reads, searches, and "Wait, let me..." course-corrections
    'exploring': re.compile(
        r'\b(let\'s (start|read|check|create|refine|run)|plan:|need to (find|verify|check)|i\'ll (read|check|search|list)|now i will (read|examine)|search for|find (where|the)|see how|wait, (let me|i should|i see))\b', 
        re.IGNORECASE
    ),
    # Matches environment errors, truncation issues, or adjustments mid-stream
    'stalling': re.compile(
        r'\b(truncated|didn\'t read enough lines|has moved|i should adjust|wait, the output says)\b', 
        re.IGNORECASE
    ),
    # Matches root-cause identification, successful test passes, file updates, and final reporting
    'confident': re.compile(
        r'\b(confidence is high|found the root cause|successfully|correct and minimal|exactly as intended|now passes!|i will apply the changes|bug was caused by|i fixed this)\b', 
        re.IGNORECASE
    )
}


# ==================== Utility Methods ====================


def classify_agent_confidence(agent_message: str) -> str:
    """Classifies the agent message from a turn into: exploration, stalling and conifident modes."""
    if PATTERNS["stalling"].search(agent_message):
        return "stalling"
    elif PATTERNS["confident"].search(agent_message):
        return "confident"
    elif PATTERNS["exploring"].search(agent_message):
        return "exploring"
    else:
        return "undetected mode"