import os
import json
import logging
from langchain_community.document_loaders import FireCrawlLoader
from firecrawl import  FirecrawlApp
from src.objects import ScrapeState

FIRECRAWL_API_KEY = os.environ.get("FIRECRAWL_API_KEY")
if not FIRECRAWL_API_KEY:
    raise ValueError("FIRECRAWL_API_KEY environment variable is not set")
app = FirecrawlApp(api_key=FIRECRAWL_API_KEY)
langgraph_logger = logging.getLogger('langgraph')


def firecrawl_map_urls(state: ScrapeState) -> ScrapeState:
    """Map website URLs and save to state urls_path."""
    langgraph_logger.info("NODE: firecrawl_map_urls - START")
    url = state["base_url"]
    map_result = app.map(url)
    all_urls = getattr(map_result, "links", [])
    langgraph_logger.info(f"Mapped {len(all_urls)} URLs from {url}")
    article_urls = [link.url for link in all_urls if "/p/" in link.url][:state.get("max_posts", 3)]
    langgraph_logger.info(f"Found {len(article_urls)} article URLs with /p/ in the URL (limited to {state.get('max_posts', 3)})")
    
    os.makedirs(os.path.dirname(state["urls_path"]) or '.', exist_ok=True)
    with open(state["urls_path"], "w", encoding="utf-8") as f:
        json.dump(article_urls, f, ensure_ascii=False, indent=2)
    langgraph_logger.info(f"Saved {len(article_urls)} URLs to {state['urls_path']}")
    langgraph_logger.info("NODE: firecrawl_map_urls - END")
    return state


def get_credit_usage():
    usage = app.get_credit_usage()
    used = usage.plan_credits - usage.remaining_credits
    langgraph_logger.info(f"Used: {used}")
    langgraph_logger.info(f"Remaining: {usage.remaining_credits}")
    langgraph_logger.info(f"Total: {usage.plan_credits}")
    return used


def firecrawl_crawl_urls(state: ScrapeState) -> ScrapeState:
    """Scrape URLs using FireCrawl and store Documents in state."""
    langgraph_logger.info("NODE: firecrawl_crawl_urls - START")
    get_credit_usage()
    with open(state["urls_path"], "r", encoding="utf-8") as f:
        urls = json.load(f)
    langgraph_logger.info(f"NODE: firecrawl_crawl_urls - Crawling {len(urls)} URLs")
    
    docs = []
    for url in urls:
        try:
            langgraph_logger.info(f"NODE: firecrawl_crawl_urls - Crawling {url}")
            loader = FireCrawlLoader(
                api_key=FIRECRAWL_API_KEY,
                url=url,
                mode="scrape",
                params={
                    "scrapeOptions": {
                        "formats": ["markdown"],
                        "onlyMainContent": True # Avoids scraping headers/footers 
                    },
                    "waitFor": 5000             # 5 seconds 
                },
            )
            url_docs = loader.load()
            docs.extend(url_docs)
            langgraph_logger.info(f"NODE: firecrawl_crawl_urls - Got {len(url_docs)} documents from {url}")
        except Exception as e:
            langgraph_logger.error(f"NODE: firecrawl_crawl_urls - ERROR crawling {url}: {e}", exc_info=True)
            if "errors" not in state:
                state["errors"] = []
            state["errors"].append({"url": url, "error": str(e)})
    
    state["scraped_documents"] = docs
    state["done"] = True
    langgraph_logger.info(f"NODE: firecrawl_crawl_urls - END (total documents: {len(docs)})")
    return state


