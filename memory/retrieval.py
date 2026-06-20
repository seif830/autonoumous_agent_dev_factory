import logging
from typing import List, Dict, Any
from memory.store import MemoryStore

logger = logging.getLogger("MemoryRetrieval")

def retrieve_relevant_context(query: str, limit: int = 3) -> List[Dict[str, Any]]:
    """
    Scans persistent memory episodes to retrieve entries relevant to the active context.
    Uses keyword matching as a robust, zero-dependency search approach.
    """
    store = MemoryStore()
    episodes = store.load_all_episodes()
    
    if not episodes:
        logger.debug("Memory is currently empty. No context retrieved.")
        return []

    query_words = set(query.lower().split())
    scored_episodes = []
    
    for episode in episodes:
        # Score based on intersections with goals or outcomes
        score = 0
        goal_text = episode.get("goal", "").lower()
        outcome_text = episode.get("outcome", "").lower()
        
        for word in query_words:
            if len(word) > 3:  # skip short filler words
                if word in goal_text:
                    score += 2
                if word in outcome_text:
                    score += 1
                    
        if score > 0:
            scored_episodes.append((score, episode))

    # Sort by score descending and return the top matching episodes
    scored_episodes.sort(key=lambda x: x[0], reverse=True)
    results = [ep for score, ep in scored_episodes[:limit]]
    
    logger.info(f"Retrieved {len(results)} past memory context(s) matching current query.")
    return results
