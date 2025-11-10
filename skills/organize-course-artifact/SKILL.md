---
name: organize-course-artifact
description: Transform raw research results into structured, high-quality course curricula by ranking, filtering, and organizing educational resources. Use after research skill has gathered learning resources, when creating structured learning paths with quality filtering based on view counts, technical depth, and source authority.
---

# Organize Course Artifact Skill

## Load Research Results

First, identify the latest research data:
```
Read from: workspace/search_results/[topic]-*.json
```

Parse the JSON to extract all discovered resources.

### 2. Content Quality Ranking System

Implement a 100-point scoring system:

#### Scoring Breakdown

**Source Authority (30 points):**
- Official documentation: 30 pts
- Major tech company blogs (Google, Microsoft, IBM, etc.): 25 pts
- Well-known tech platforms (Medium, Dev.to): 20 pts
- Established educational platforms (freeCodeCamp, etc.): 18 pts
- Personal blogs from recognized experts: 15 pts
- Unknown sources: 10 pts

**Content Metrics (30 points):**

For Videos:
- Views > 100K: 30 pts
- Views 50K-100K: 25 pts
- Views 10K-50K: 20 pts
- Views 5K-10K: 15 pts
- Views 1K-5K: 10 pts
- Views < 1K: 5 pts
- Adjust by channel authority (+5 for verified, +5 for official)

For Articles:
- Length > 5000 chars with code examples: 30 pts
- Length 3000-5000 chars with code: 25 pts
- Length 2000-3000 chars: 20 pts
- Length 1000-2000 chars: 15 pts
- Length < 1000 chars: 5 pts

**Relevance (20 points):**
- Title exact match to topic: 20 pts
- Title contains key terms: 15 pts
- Description mentions topic: 10 pts
- Tangentially related: 5 pts

**Recency (20 points):**
- < 3 months old: 20 pts
- 3-6 months: 18 pts
- 6-12 months: 15 pts
- 1-2 years: 10 pts
- 2+ years: 5 pts
- For foundational/stable topics, reduce recency weight by 50%

### 3. Filtering Criteria

**Minimum Thresholds:**
- Articles must score ≥ 50 points
- Videos must score ≥ 45 points
- Official docs always included regardless of score

**Diversity Requirements:**
- Include at least 1 video if available (score ≥ 45)
- Include at least 1 official doc if available
- Balance content types: aim for 60% reading, 30% video, 10% interactive

**Quality Flags - Auto-Reject:**
- ❌ Videos with < 100 views AND published > 6 months ago
- ❌ Articles < 500 characters
- ❌ Broken links or 404 errors
- ❌ Paywalled content (unless clearly high-value)
- ❌ Duplicate content (same URL or near-identical titles)

### 4. Course Structure Organization

Organize filtered resources into this hierarchy:

```
Course
├── Module 1: Introduction & Overview
│   ├── Lesson 1: [Title]
│   │   ├── Resource 1 (Article/Video)
│   │   └── Resource 2 (Article/Video)
│   └── Lesson 2: [Title]
├── Module 2: Core Concepts
├── Module 3: Technical Details
├── Module 4: Hands-On Practice
├── Module 5: Advanced Topics
└── Module 6: Real-World Applications
```

**Module Creation Logic:**

1. **Identify Learning Stages:**
   - Beginner content → Module 1-2
   - Intermediate content → Module 3-4
   - Advanced content → Module 5-6

2. **Group by Topic Similarity:**
   - Cluster resources by key_topics
   - Each module should have 3-5 lessons max
   - Each lesson should have 1-3 resources

3. **Learning Flow:**
   - Start with overview/introduction
   - Progress from concepts to implementation
   - End with advanced patterns and best practices

### 5. Lesson Structure Template

For each lesson:

```json
{
  "lesson_number": 1,
  "title": "Descriptive Title",
  "type": "reading|video|interactive|mixed",
  "what_you_will_learn": "1-2 sentence description",
  "resources": [
    {
      "resource_id": "unique-id",
      "type": "article|video|documentation",
      "title": "Resource Title",
      "url": "https://...",
      "source": "Platform/Author",
      "duration": "X minutes",
      "score": 85,
      "why_included": "This is the best introduction because...",
      "key_topics": ["topic1", "topic2"]
    }
  ],
  "order": 1
}
```

### 6. Quality Validation

Before finalizing, check:

✅ **Coverage:**
- Beginner content exists
- Intermediate bridge content exists
- Advanced content for depth

✅ **Diversity:**
- Multiple content types (article + video)
- Multiple sources (not all from one blog)
- Multiple perspectives on complex topics

✅ **Progression:**
- Logical learning order
- Prerequisites met before advanced topics
- No sudden difficulty jumps

✅ **Accessibility:**
- Free resources prioritized
- Paywalls clearly marked
- Alternative free options provided for paid content

### 7. Save Organized Curriculum

Output two files:

**1. Structured JSON:**
```
workspace/curricula/[topic]-structured.json
```

Contains full course structure with all metadata.

**2. Human-Readable Markdown:**
```
workspace/curricula/[topic]-curriculum.md
```

Formatted like openedu-beta/agent-to-agent-protocol-curriculum.md

### 8. Ranking Algorithm Example

```python
def calculate_score(resource):
    score = 0

    # Source Authority
    if resource['is_official']:
        score += 30
    elif resource['source'] in MAJOR_TECH_COMPANIES:
        score += 25
    elif resource['source'] in KNOWN_PLATFORMS:
        score += 20
    else:
        score += 10

    # Content Metrics
    if resource['type'] == 'video':
        views = resource['quality_signals']['views']
        if views > 100000:
            score += 30
        elif views > 50000:
            score += 25
        elif views > 10000:
            score += 20
        elif views > 5000:
            score += 15
        elif views > 1000:
            score += 10
        else:
            score += 5
    else:  # article
        length = len(resource.get('content', ''))
        has_code = resource['quality_signals']['has_code_examples']
        if length > 5000 and has_code:
            score += 30
        elif length > 3000 and has_code:
            score += 25
        elif length > 2000:
            score += 20
        elif length > 1000:
            score += 15
        else:
            score += 5

    # Relevance (simplified)
    if topic in resource['title'].lower():
        score += 20
    else:
        score += 10

    # Recency
    age_months = calculate_age_months(resource['publish_date'])
    if age_months < 3:
        score += 20
    elif age_months < 6:
        score += 18
    elif age_months < 12:
        score += 15
    elif age_months < 24:
        score += 10
    else:
        score += 5

    return score
```

## Tools Available

- `Read`: Load research results JSON
- `Write`: Save structured curriculum
- `Edit`: Update existing curricula

## Output Format

**JSON Structure:**
```json
{
  "course_title": "Learning [Topic]",
  "description": "Comprehensive guide to...",
  "total_modules": 6,
  "estimated_duration": "X weeks",
  "difficulty_level": "beginner-to-advanced",
  "generated_date": "YYYY-MM-DD",
  "modules": [
    {
      "module_number": 1,
      "title": "Introduction & Overview",
      "description": "...",
      "lessons": [...]
    }
  ],
  "metadata": {
    "total_resources": 28,
    "resources_by_type": {
      "articles": 18,
      "videos": 8,
      "docs": 2
    },
    "average_quality_score": 72.5
  }
}
```

## Quality Metrics to Report

After organization, report:
- Total resources processed
- Resources included (after filtering)
- Resources rejected (and why)
- Average quality score
- Coverage gaps (if any)
- Module/lesson breakdown
