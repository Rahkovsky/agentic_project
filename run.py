import time
import logging
import os
import json
import hashlib
from dotenv import load_dotenv

load_dotenv()

from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from src.utils import _clean_site_name
from src.objects import ScrapeState
from scrape_firecrawl import firecrawl_map_urls, firecrawl_crawl_urls
os.makedirs('logs', exist_ok=True)
os.makedirs('data', exist_ok=True)
logging.basicConfig(level=logging.INFO, filename='logs/scrape.log')
langgraph_logger = logging.getLogger('langgraph')
langgraph_handler = logging.FileHandler('logs/langgraph.log')
langgraph_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
langgraph_logger.addHandler(langgraph_handler)
langgraph_logger.setLevel(logging.INFO)
scrape_logger = logging.getLogger('scrape')
scrape_logger.setLevel(logging.INFO)
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.0)  # start with small model to test

def _parse_llm_json(response_content: str, default: dict) -> dict:
    """Parse JSON from LLM response, handling markdown code blocks if present."""
    content = response_content.strip()
    try:
        return json.loads(content)
    except:
        langgraph_logger.error(f"NODE: _parse_llm_json Cannot parse JSON from response, use default: {response_content}")
    return default


def validate_and_save_content(state: ScrapeState) -> ScrapeState:
    """Validate Documents with LLM and save. Processes all Documents from FireCrawl."""
    langgraph_logger.info("NODE: validate_and_save_content - START")
    documents = state.get("scraped_documents", [])
    langgraph_logger.info(f"NODE: validate_and_save_content - Processing {len(documents)} documents")
    
    os.makedirs(os.path.dirname(state["out_path"]) or '.', exist_ok=True)
    
    for doc in documents:
        text = doc.page_content or ""
        url = doc.metadata.get("source", doc.metadata.get("url", "")) or ""
        if not text:
            langgraph_logger.warning(f"NODE: validate_and_save_content - Skipping document with empty content (URL: {url})")
            continue
        if not url:
            langgraph_logger.warning(f"NODE: validate_and_save_content - Skipping document with empty URL")
            continue
        word_count = len(text.split())
        if word_count < state["min_words"]:
            langgraph_logger.info(f"NODE: validate_and_save_content - Skipping {url} ({word_count} words < {state['min_words']})")
            continue
        langgraph_logger.info(f"NODE: validate_and_save_content - Processing {url} ({word_count} words)")
        score = None
        try:
            prompt = f"""Score this content quality on a scale of 0-10. It should contain real information about sales and marketing techniques that can be applied to the business.
URL: {url}
Content preview (first 1000 chars): {text[:1000]}

Scoring criteria:
- 8-10: Real article content, substantial text, informative
- 5-7: Some content but may be partial or mixed with navigation
- 0-4: Navigation, ads, paywall, or very little content

Return ONLY valid JSON in this exact format:
{{"score": 8}}

Example response:
{{"score": 8}}"""
            langgraph_logger.info(f"NODE: validate_and_save_content - LLM PROMPT: {prompt}")
            langgraph_logger.info(f"NODE: validate_and_save_content - Calling LLM for validation")
            response = llm.invoke(prompt)
            langgraph_logger.info(f"NODE: validate_and_save_content - LLM RESPONSE CONTENT (full): {response.content}")
            if hasattr(response, 'response_metadata'):
                langgraph_logger.info(f"NODE: validate_and_save_content - LLM RESPONSE METADATA: {response.response_metadata}")
            if hasattr(response, 'usage_metadata'):
                langgraph_logger.info(f"NODE: validate_and_save_content - LLM USAGE METADATA: {response.usage_metadata}")
            if hasattr(response, 'tool_calls') and response.tool_calls:
                langgraph_logger.info(f"NODE: validate_and_save_content - LLM TOOL CALLS: {response.tool_calls}")
            
            result = _parse_llm_json(response.content, {"score": None})
            score = result.get("score", None)
            langgraph_logger.info(f"NODE: validate_and_save_content - Parsed result: {result}, extracted score: {score}")
            
        except Exception as e:
            langgraph_logger.warning(f"NODE: validate_and_save_content - LLM ERROR: {e}", exc_info=True)
        
        with open(state["out_path"], "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "url": url,
                "base_url": state["base_url"],
                "base_url_hash": hashlib.md5(state["base_url"].encode()).hexdigest()[:8],
                "url_hash": hashlib.md5(url.encode()).hexdigest()[:8],
                "word_count": word_count,
                "text": text,
                "content_score": score or None,
                "metadata": doc.metadata,
            }, ensure_ascii=False) + "\n")
        
        langgraph_logger.info(f"NODE: validate_and_save_content - Saved {url} (score: {score or 'N/A'})")
        state["seen"].add(url)
    
    langgraph_logger.info("NODE: validate_and_save_content - END")
    return state


def build_graph():
    """Workflow: scrape URLs with FireCrawl -> validate and save Documents."""
    g = StateGraph(ScrapeState)
    g.add_node("map_urls", firecrawl_map_urls)
    g.add_node("crawl_urls", firecrawl_crawl_urls)
    g.add_node("validate_and_save", validate_and_save_content)
    g.set_entry_point("map_urls")
    g.add_edge("map_urls", "crawl_urls")
    g.add_edge("crawl_urls", "validate_and_save")
    g.add_edge("validate_and_save", END)
    return g.compile()


if __name__ == "__main__":
    base = "https://www.growth-memo.com"  # change if needed
    state: ScrapeState = {
        "base_url": base,
        "queue": [base],  # Start with base URL for FireCrawl
        "seen": set(),
        "urls_path": f"data/urls/urls_{time.strftime('%Y%m%d%H%M%S')}_{_clean_site_name(base)}.json",
        "out_path": f"data/text/scraped_{time.strftime('%Y%m%d%H%M%S')}_{_clean_site_name(base)}.jsonl",
        "max_posts": 3,
        "min_words": 400,
        "errors": [],
        "done": False,
        "scraped_documents": [],
    }

    langgraph_logger.info("="*60)
    langgraph_logger.info("LANGGRAPH WORKFLOW START")
    langgraph_logger.info(f"Base URL: {base}")
    langgraph_logger.info(f"Max posts: {state['max_posts']}")
    langgraph_logger.info(f"Output: {state['out_path']}")
    langgraph_logger.info("="*60)
    
    graph = build_graph()
    final = graph.invoke(state)
    
    langgraph_logger.info("="*60)
    langgraph_logger.info("LANGGRAPH WORKFLOW END")
    langgraph_logger.info(f"URLs scraped: {len(final['seen'])}")
    langgraph_logger.info(f"Errors: {len(final['errors'])}")
    langgraph_logger.info("="*60)

    scrape_logger.info(f"Completed: {len(final['seen']) - len(final['errors'])} scraped, {len(final['errors'])} errors -> {final['out_path']}")
    if final["errors"]:
        for e in final["errors"][:5]:
            scrape_logger.error(f"Error: {e}")
