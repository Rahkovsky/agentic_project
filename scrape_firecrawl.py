import os
import logging
from langchain_community.document_loaders import FireCrawlLoader
from src.objects import ScrapeState

FIRECRAWL_API_KEY = os.environ.get("FIRECRAWL_API_KEY")
if not FIRECRAWL_API_KEY:
    raise ValueError("FIRECRAWL_API_KEY environment variable is not set")

langgraph_logger = logging.getLogger('langgraph')

def firecrawl_scrape_urls(state: ScrapeState) -> ScrapeState:
    """Scrape URLs using FireCrawl and store Documents in state."""
    langgraph_logger.info("NODE: firecrawl_scrape_urls - START")
    urls = state.get("queue", [])[:state.get("max_posts", 3)]
    langgraph_logger.info(f"NODE: firecrawl_scrape_urls - Scraping {len(urls)} URLs")
    
    docs = []
    for url in urls:
        try:
            langgraph_logger.info(f"NODE: firecrawl_scrape_urls - Scraping {url}")
            loader = FireCrawlLoader(
                api_key=FIRECRAWL_API_KEY,
                url=url,
                mode="crawl",  # crawl mode to get multiple pages
                params={
                    "limit": state.get("max_posts", 3),  # Use max_posts from state
                    "sitemap": "include",
                    "includeSubdomains": True,
                    "ignoreQueryParameters": True,
                    "location": {
                        "country": "US",
                        "languages": ["en-US"]
                    },
                    "timeout": 60000
                },
            )
            url_docs = loader.load()
            docs.extend(url_docs)
            langgraph_logger.info(f"NODE: firecrawl_scrape_urls - Got {len(url_docs)} documents from {url}")
        except Exception as e:
            langgraph_logger.error(f"NODE: firecrawl_scrape_urls - ERROR scraping {url}: {e}", exc_info=True)
            if "errors" not in state:
                state["errors"] = []
            state["errors"].append({"url": url, "error": str(e)})
    
    state["scraped_documents"] = docs
    state["done"] = True
    langgraph_logger.info(f"NODE: firecrawl_scrape_urls - END (total documents: {len(docs)})")
    return state

