---
name: generate-website
description: Transform structured course curricula into beautiful, interactive learning websites following the OpenEDU design pattern. Use after organize-course-artifact creates structured curriculum, when generating deployable static websites with YouTube embeds and Coursera-style UI.
---

# Generate Website Skill

## ⚠️ CRITICAL: Template File Usage

**YOU MUST USE THE TEMPLATE FILES PROVIDED IN THIS SKILL DIRECTORY.**

**NEVER create your own CSS or JavaScript from scratch.**

If any Read operation fails on template files:
1. **RETRY** the Read operation (at least 2-3 times)
2. **CHECK** the file path is correct: `skills/generate-website/template-*.css|js`
3. **DO NOT** proceed without successfully reading the templates
4. **DO NOT** create alternative versions or write from memory
5. **STOP** and report the error if retries fail

The templates are production-ready and have been tested. Any deviation will result in broken styling and functionality.

## Load Structured Curriculum

Read the organized curriculum:
```
workspace/curricula/[topic]-structured.json
```

This contains all modules, lessons, and resources with metadata.

## Template Files Available

This skill includes reusable template files from the OpenEDU prototype:

- `template-styles.css` - Complete CSS styling (copy to output as `styles.css`)
- `template-script.js` - Module navigation JavaScript (copy to output as `script.js`)

**MANDATORY TEMPLATE USAGE RULES:**

1. ✅ **DO:** Read template files from `skills/generate-website/` directory
2. ✅ **DO:** Retry if Read fails (up to 3 attempts with different path variations)
3. ✅ **DO:** Copy templates byte-for-byte without modifications
4. ❌ **NEVER:** Create CSS/JS from scratch or memory
5. ❌ **NEVER:** Modify template content
6. ❌ **NEVER:** Skip template copying step
7. ❌ **NEVER:** Proceed if templates can't be read - STOP and report error

**Template Read Retry Strategy:**
```
Attempt 1: Read skills/generate-website/template-styles.css
Attempt 2: Read ./skills/generate-website/template-styles.css
Attempt 3: Read /home/vboxuser/projects/glmagent/main/backend/skills/generate-website/template-styles.css

If all fail: STOP execution and report error to user
```

### 2. Website Structure

Generate these files based on openedu-beta template:

```
workspace/websites/[topic]/
├── index.html          # Main course page
├── styles.css          # Styling (copy from template)
├── script.js           # Interactive functionality
└── README.md           # Deployment instructions
```

### 3. HTML Generation Pattern

Follow the openedu-beta/index.html structure:

**Header Section:**
```html
<header class="header">
    <div class="container">
        <div class="logo">
            <h1>OpenEDU</h1>
            <span class="beta">PROTOTYPE</span>
        </div>
        <nav class="nav">
            <a href="#overview">Overview</a>
            <a href="#curriculum">Curriculum</a>
        </nav>
    </div>
</header>
```

**Hero Section:**
```html
<section class="hero">
    <div class="container">
        <h1 class="hero-title">[Course Title]</h1>
        <p class="hero-subtitle">[Course Description]</p>
        <div class="hero-meta">
            <span>📚 [X] Modules</span>
            <span>⏱️ [Estimated Duration]</span>
            <span>🎯 [Difficulty Level]</span>
        </div>
    </div>
</section>
```

**Sidebar with Module Navigation:**
```html
<aside class="sidebar">
    <div class="module-list">
        <h3>Course Modules</h3>
        <!-- For each module -->
        <div class="module-item [active if first]" data-module="module-[N]">
            <div class="module-number">[N]</div>
            <div class="module-info">
                <h4>[Module Title]</h4>
                <span>[X] lessons</span>
            </div>
        </div>
    </div>
</aside>
```

### 4. Lesson Content Generation

For each lesson in the curriculum, generate HTML following these patterns:

**Reading Resource:**
```html
<div class="lesson">
    <div class="lesson-header">
        <h3>📖 Lesson [N]: [Title]</h3>
        <span class="lesson-type">Reading</span>
    </div>
    <div class="lesson-content">
        <p><strong>What you'll learn:</strong> [Description]</p>
        <div class="resource-card">
            <div class="resource-icon">🔗</div>
            <div class="resource-info">
                <h4>[Resource Title]</h4>
                <p class="resource-meta">Source: [Source]</p>
                <a href="[URL]" target="_blank" class="btn-primary">Open Resource</a>
            </div>
        </div>
        <div class="key-topics">
            <strong>Key Topics:</strong>
            <ul>
                <li>[Topic 1]</li>
                <li>[Topic 2]</li>
                <li>[Topic 3]</li>
            </ul>
        </div>
    </div>
</div>
```

**Video Resource (CRITICAL - YouTube Embed):**
```html
<div class="lesson">
    <div class="lesson-header">
        <h3>🎥 Lesson [N]: [Title]</h3>
        <span class="lesson-type">Video</span>
    </div>
    <div class="lesson-content">
        <p><strong>What you'll learn:</strong> [Description]</p>
        <div class="video-container">
            <iframe
                src="https://www.youtube-nocookie.com/embed/[VIDEO_ID]"
                title="[Video Title]"
                frameborder="0"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                allowfullscreen>
            </iframe>
        </div>
        <p class="resource-meta"><strong>Direct link:</strong> <a href="[Full YouTube URL]" target="_blank">Watch on YouTube</a></p>
        <div class="resource-meta">
            <p>📹 Source: [Channel Name]</p>
            <p>⏱️ Duration: [Duration]</p>
            <p>👁️ Views: [View Count]</p>
        </div>
        <div class="key-topics">
            <strong>Key Topics:</strong>
            <ul>
                <li>[Topic 1]</li>
                <li>[Topic 2]</li>
            </ul>
        </div>
    </div>
</div>
```

### 5. YouTube URL Processing

**CRITICAL:** Extract video ID correctly from YouTube URLs:

```
Input formats:
- https://www.youtube.com/watch?v=VIDEO_ID
- https://youtu.be/VIDEO_ID
- https://www.youtube.com/watch?v=VIDEO_ID&feature=...

Extract VIDEO_ID and create embed URL:
https://www.youtube-nocookie.com/embed/VIDEO_ID

Example:
URL: https://www.youtube.com/watch?v=qkHgWURmCfg
VIDEO_ID: qkHgWURmCfg
Embed: https://www.youtube-nocookie.com/embed/qkHgWURmCfg
```

### 6. Module Organization

Each module should be in a separate `<div class="module-content">`:

```html
<div class="module-content [active if first]" id="module-[N]">
    <h2 class="module-title">Module [N]: [Title]</h2>
    <p class="module-description">[Description]</p>

    <!-- All lessons for this module -->
    [Lesson 1 HTML]
    [Lesson 2 HTML]
    [Lesson 3 HTML]
</div>
```

### 7. Copy Template Files

**CRITICAL STEP - THIS IS MANDATORY:** Copy the template files to the output directory.

**Step-by-Step with Error Handling:**

```
STEP 1: Read CSS Template
---
Try Read: skills/generate-website/template-styles.css
If failed: Try Read: ./skills/generate-website/template-styles.css
If failed: Try Read: [absolute path]/skills/generate-website/template-styles.css
If all failed: STOP and report error - DO NOT CREATE YOUR OWN CSS

STEP 2: Read JavaScript Template
---
Try Read: skills/generate-website/template-script.js
If failed: Try Read: ./skills/generate-website/template-script.js
If failed: Try Read: [absolute path]/skills/generate-website/template-script.js
If all failed: STOP and report error - DO NOT CREATE YOUR OWN JS

STEP 3: Write Templates to Output (ONLY if reads succeeded)
---
Write: workspace/websites/[topic]/styles.css (exact byte-for-byte copy)
Write: workspace/websites/[topic]/script.js (exact byte-for-byte copy)
```

**ERROR HANDLING:**
- If any template read fails after retries: **STOP execution**
- Report to user: "Failed to read template files. Cannot proceed without templates."
- Do NOT attempt to create replacement CSS/JS
- Do NOT use cached/memorized versions
- Do NOT skip this step

**Templates are NON-NEGOTIABLE production-ready OpenEDU components.**

### 9. Quality Checklist

Before saving, verify:

✅ **TEMPLATES COPIED:** styles.css and script.js are exact copies from templates (CRITICAL)
✅ **NO CUSTOM CSS/JS:** Zero modifications made to template files
✅ All YouTube videos use `youtube-nocookie.com/embed/`
✅ Video IDs extracted correctly
✅ All external links open in `target="_blank"`
✅ Module navigation works (data-module attributes match IDs)
✅ First module is active by default
✅ Key topics listed for each lesson
✅ Source attribution included
✅ Responsive design maintained
✅ No broken links

**STOP immediately if templates could not be read - do not proceed without them.**

### 10. README Generation

Create README.md with deployment instructions:

```markdown
# [Course Title] - OpenEDU

## Quick Start

### Local Development
1. Open `index.html` in a web browser
2. Or run a local server:
   ```bash
   python3 -m http.server 8000
   ```
3. Visit `http://localhost:8000`

### Deploy to Production

**Option 1: GitHub Pages**
1. Push to GitHub repository
2. Enable GitHub Pages in settings
3. Select main branch as source

**Option 2: Netlify**
1. Drag and drop folder to Netlify
2. Site will be live immediately

**Option 3: Vercel**
1. Import repository to Vercel
2. Deploy with one click

## Course Structure
- [X] Modules
- [Y] Lessons
- [Z] Total Resources

## Credits
- Content curated by OpenEDU AI
- Design based on Coursera-style layout
- Generated: [Date]
```

### 11. Output Files

Save generated website to:
```
workspace/websites/[topic]/
```

Report back with:
- Total modules generated
- Total lessons generated
- File sizes
- Preview URL (if using local server)

## Tools Available

- `Read`: Load structured curriculum JSON
- `Write`: Generate HTML, CSS, JS files
- `Bash`: Create directories, copy files

## Example Generation Flow

```
1. Read: workspace/curricula/a2a-protocol-structured.json
2. Parse JSON into modules and lessons

3. CRITICAL: Read template files with retry
   - Try Read: skills/generate-website/template-styles.css
   - If failed: Retry with different paths
   - If all fail: STOP and report error

4. CRITICAL: Read JS template with retry
   - Try Read: skills/generate-website/template-script.js
   - If failed: Retry with different paths
   - If all fail: STOP and report error

5. Generate index.html with all content (HTML only, not CSS/JS)

6. Write exact copy: workspace/websites/a2a-protocol/styles.css
   (from template-styles.css - NO modifications)

7. Write exact copy: workspace/websites/a2a-protocol/script.js
   (from template-script.js - NO modifications)

8. Create README.md with deployment instructions

9. Save to workspace/websites/a2a-protocol/

10. Report: "Generated 8 modules, 32 lessons, 4 files (HTML, CSS, JS, README)"
```

**If templates cannot be read at steps 3-4, execution MUST stop.**

## Video Embedding Best Practices

1. **Always use youtube-nocookie.com** for privacy
2. **Extract video ID** from any YouTube URL format
3. **Include fallback** direct YouTube link
4. **Show metadata**: duration, views, channel
5. **Responsive sizing**: video-container class handles this

## Critical Success Factors

🎯 **Matches openedu-beta structure exactly**
🎯 **All videos embed correctly**
🎯 **Mobile responsive**
🎯 **Professional design maintained**
🎯 **Navigation works smoothly**
🎯 **Fast load times (static files only)**
