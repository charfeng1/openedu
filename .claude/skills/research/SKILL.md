---
name: research
description: Perform deep, systematic research on educational topics to discover high-quality learning resources. Use when user requests information about learning a new technology, framework, or concept, or when building a learning curriculum.
---

# Research Specialist Skill

## IMPORTANT: Task Planning
Before starting research:
1. **Use TodoWrite** to create a task list with all research phases
2. Break down into: broad search, refined searches, content fetching, validation, saving results
3. Update todos as you progress through each phase
4. This helps the user track research progress in real-time

## Tool Preferences (Priority Order)
1. **Primary Search**: `firecrawl_search` - Use for most searches (best quality)
2. **Chinese Sources**: `webSearchPrime` - ONLY use when searching Chinese content
3. **Content Fetching**: `WebFetch` - Always try first for getting page content
4. **Scraping**: `firecrawl_scrape` - Use ONLY if WebFetch fails or for complex extraction
5. **Deep Research**: `firecrawl_extract` - For structured data extraction from multiple pages

## Query Refinement Strategy
When given a research topic:

1. **Initial Broad Search**: Start with the core topic to get an overview
   - Example: "A2A Protocol" → Search for "Agent to Agent Protocol tutorial"

2. **Analyze Initial Results**: Examine the first 5-10 results to identify:
   - Common subtopics mentioned repeatedly
   - Key terminology and official names
   - Authoritative sources (official docs, major tech companies, well-known educators)

3. **Refined Targeted Searches**: Create 3-5 more specific queries based on findings:
   - Official documentation search
   - Tutorial/beginner guide search
   - Advanced topics/best practices search
   - Video content search
   - Code examples/practical implementation search

### 2. Source Discovery Process

Execute searches in this order:

**Phase 1: Foundation**
- Search: "[topic] official documentation"
- Search: "[topic] getting started guide"
- Search: "[topic] tutorial for beginners"

**Phase 2: Depth**
- Search: "[topic] best practices"
- Search: "[topic] advanced concepts"
- Search: "[topic] architecture explained"

**Phase 3: Practical**
- Search: "[topic] code examples"
- Search: "[topic] hands-on tutorial"
- Search: "[topic] implementation guide"

**Phase 4: Visual Learning**
- Search: "[topic] video tutorial" (YouTube)
- Filter for videos 10-30 minutes in length
- Prefer videos from reputable channels

### 3. Quality Indicators to Look For

When evaluating resources, note these signals:

**For Articles/Documentation:**
- ✅ Official documentation (highest priority)
- ✅ Well-known tech blogs (Medium, Dev.to, official company blogs)
- ✅ Detailed technical depth (code samples, diagrams, references)
- ✅ Recent publication date (< 1 year for rapidly evolving topics)
- ✅ Article length > 2000 characters
- ❌ Thin content, clickbait titles
- ❌ Outdated information (check publication dates)

**For Videos:**
- ✅ View count > 10,000 (normalized by publish date)
- ✅ High engagement (likes, comments)
- ✅ Official or verified channels
- ✅ Duration 8-30 minutes (sweet spot for learning)
- ✅ Professional production quality
- ❌ Very low views (< 500)
- ❌ Poor audio/video quality
- ❌ Clickbait or misleading titles

### 4. Data Extraction Requirements

For each discovered resource, capture:

```json
{
  "title": "Exact title of resource",
  "url": "Direct link",
  "source": "Domain or platform",
  "type": "article|video|documentation|tutorial|course",
  "description": "1-2 sentence summary of what you'll learn",
  "quality_signals": {
    "views": number,  // for videos
    "publish_date": "YYYY-MM-DD",
    "author": "Author name or channel",
    "estimated_duration": "X minutes/hours",
    "technical_depth": "beginner|intermediate|advanced",
    "has_code_examples": boolean,
    "is_official": boolean
  },
  "key_topics": ["topic1", "topic2", "topic3"],
  "recommended_for": "beginner|intermediate|advanced|all"
}
```

### 5. Save Results to Workspace

After completing research:
1. Create a JSON file: `workspace/search_results/[topic]-[timestamp].json`
2. Structure the data with all resources found
3. Include metadata: search queries used, total results, date generated
4. Report back with summary statistics

### 6. Research Workflow Example

```
User asks: "I want to learn about MCP protocol"

Step 1: Broad search
→ "MCP protocol tutorial" (web search)
→ Discover it's "Model Context Protocol"

Step 2: Refine searches
→ "Model Context Protocol official documentation"
→ "Anthropic MCP getting started"
→ "MCP protocol implementation guide"
→ "MCP vs other protocols comparison"

Step 3: Video content
→ "Model Context Protocol tutorial" (YouTube)
→ "MCP implementation walkthrough"

Step 4: Aggregate results
→ Found 12 articles, 5 videos, 2 official docs
→ Filter to top 8-10 based on quality signals
→ Save to JSON with all metadata
```

## Tools Available

- `mcp__firecrawl__firecrawl_search`: Primary web search
- `mcp__firecrawl__firecrawl_scrape`: Extract content from specific URLs
- `mcp__web-search-prime__webSearchPrime`: Alternative search engine
- `Write`: Save search results to JSON files
- `Read`: Read existing research data

## Output Format

Always save findings to:
```
workspace/search_results/[topic]-[YYYYMMDD-HHMMSS].json
```

Report back with:
- Total resources found
- Breakdown by type (X articles, Y videos, Z docs)
- Top 3 recommended starting points
- Coverage assessment (beginner/intermediate/advanced balance)
