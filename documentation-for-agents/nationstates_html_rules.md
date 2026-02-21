# NationStates HTML Script Rules for AI Agents

## Overview

This document provides rules for creating tools that interact with the NationStates HTML site. These rules apply to browser extensions, userscripts, standalone applications, and any other tools that interact with NationStates outside of the official API.

**IMPORTANT**: If your script can use the NationStates API instead of the HTML site, you MUST use the API. The API is faster, simpler, more reliable, and has fewer restrictions.

## Deprecation Warning

⚠️ **Access to the HTML site by scripts is being increasingly restricted and may be blocked entirely in the future.**

- The NationStates API should be used whenever possible
- If an API endpoint exists for your use case, you MUST use it instead of the HTML site
- When new API endpoints are added, you have ONE MONTH to migrate your script
- Anti-bot measures may change without notice

## Required: Tool Identification

Every request and URL your tool creates MUST identify itself with:

1. **Tool name**
2. **Author contact** (email preferred, or main nation name, or website URL)
3. **Current user** (if possible)
4. **Tool version** (if possible)
5. **User click timestamp** (UNIX timestamp in seconds or milliseconds) for manual requests

### Identification Methods

**Method 1: User-Agent Header (Preferred)**
```
User-Agent: ExampleScript/1.2 (by:Testlandia; usedBy:Maxtopia)
```

**Method 2: URL Parameter (if User-Agent cannot be set)**
```
https://www.nationstates.net/page=un?script=ExampleScript_1_2__by_Testlandia__usedBy_Maxtopia&userclick=1658713900823
```

**Method 3: Generated Links Only**
```
https://www.nationstates.net/nation=testlandia?generated_by=ExampleScript_1_2__by_Testlandia__usedBy_Maxtopia
```

## Request Classification

### Manual vs Automatic Requests

**Manual Request:**
- Triggered by immediate, direct user input (click or keypress)
- ONE click = ONE request (1:1 ratio)
- Action must be performed IMMEDIATELY (no queuing or delays)
- Must include `userclick` parameter with timestamp
- Intercepting general device input (microphone, non-specific keys) does NOT count

**Automatic Request:**
- Any request not meeting manual criteria
- Any second request triggered by user input
- Subject to 10 requests/minute rate limit (one every 6 seconds)

### Action Categories

| Action Type | Automatic | Manual |
|------------|-----------|--------|
| Non-restricted | ✅ (with rate limit) | ✅ |
| Restricted | ❌ Illegal | ✅ (with simultaneity) |
| Prohibited | ❌ Illegal | ❌ Illegal |

## Prohibited Actions (NEVER ALLOWED)

Your script must NEVER perform these, even with user input:

- ❌ Creating a nation
- ❌ Answering or dismissing an issue
- ❌ Sending a telegram

*Note: Most of these CAN be done via the API instead.*

## Restricted Actions (Manual Only + Simultaneity)

These require manual user input AND must follow the simultaneity rule:

- Posting a message
- Suppressing/unsuppressing a message
- Moving regions
- Endorsing/unendorsing a nation
- Banning/ejecting a nation
- Any action generating a Happenings event
- Forum requests (https://forum.nationstates.net) as logged-in user
- Trading card actions (bids, asks, junking, opening packs)
- Special event mini-game commands (April Fools, N-Day, Z-Day, NS Challenge)
- Loading the Reports page

## Non-Restricted Actions

Actions affecting only your own nation (custom fields, etc.) or information scraping:

- ✅ Can be automatic or manual
- ✅ Subject to 10 req/min rate limit if automatic
- ✅ No simultaneity requirement

## The Simultaneity Rule

**Critical for Restricted Actions:**

Your tool must NOT execute restricted actions simultaneously. You must:

1. Wait for COMPLETE response from server before next request
2. Follow ALL redirects before considering response complete
3. Not spawn background processes for simultaneous restricted actions

**Server redirects (302, etc.) from a single user click count as ONE request.**

### Implementation in Asynchronous Code

Special care needed with:
- Multiple threads
- `async`/`await` (JavaScript, C#)
- `XMLHttpRequest` or `fetch()` in browsers
- Any asynchronous HTTP interfaces

**Testing**: Use Wireshark or similar network analysis tools to verify compliance.

### Browser Implementation Pattern

**Recommended approach for browser scripts:**

```javascript
// On button click - disable ALL form buttons
$('form input[type="submit"], form button')
  .attr("disabled", true)
  .addClass("disabledForSimultaneity");

// Re-enable when request FULLY completes:

// XMLHttpRequest: use loadend callback or readystatechange with readyState == 4
// jQuery: use complete callback in $.ajax or $.post
// Fetch API: re-enable after Response method promise resolves (e.g., text())
// Form submission: don't re-enable (page will reload)

$('.disabledForSimultaneity')
  .removeAttr("disabled")
  .removeClass("disabledForSimultaneity");
```

## Page Modification Rules

### Completely Prohibited Page Items

Your tool must NOT modify functionality of:

- ❌ Telegram UI (`page=telegram`, `page=compose_telegram`, `<div id="tgcompose">`)
- ❌ "Getting Help" interface
- ❌ NationStates Shop

*This list may expand - watch for announcements.*

### Allowed Modifications

**✅ Visual styling (look, not layout):**
- Fonts, colors, margins, paddings, borders
- Can apply to any page including prohibited items

**✅ Layout and augmentation (with restrictions):**
- Adjust layout of existing elements
- Add new elements to existing pages
- Auto-fill form elements
- EXCEPT: Cannot modify prohibited page items
- EXCEPT: Cannot relayout restricted action buttons for faster clicking unless following simultaneity

**✅ Alternate input methods:**
- Keybinds to existing page items (including prohibited ones)
- For prohibited items: Each input sequence = ONE unique click location per page
- OK: Keys 1-4 map to issue answers 1-4
- NOT OK: One button that programmatically decides which action to take

**✅ Add custom buttons/links:**
- Cannot perform prohibited actions
- If performing restricted actions: MUST follow simultaneity rule
- **All-or-nothing**: If you add ONE restricted action button, ALL restricted actions on the page (including NationStates' own buttons) must follow simultaneity

### Custom Pages

Use `https://www.nationstates.net/page=blank` for custom pages:
- Includes standard headers and sidebars
- Inject content into `<div id="content">`
- This URL is expected to remain stable
- NationStates ignores additional parameters, so you can use them freely
- Recommended: Include your script name in URL parameters

Example:
```
https://www.nationstates.net/page=blank&yourscript/settings
https://www.nationstates.net/page=blank&yourscript=something
```

Parse with `window.location.href` in JavaScript.

## Rate Limits

### Automatic Requests
- Maximum: 10 requests per minute
- Minimum interval: 6 seconds between requests

### Manual Requests
- No rate limit
- Must follow simultaneity for restricted actions

## Scope and Responsibility

Tools are only responsible within their operating domain:

- **Greasemonkey script / content-only browser extension / user stylesheet**: One tab only
  - Cannot control other tabs
  - Not responsible for other tabs

- **Browser extension with background script**: All tabs it operates in
  - Must enforce rate limits across all accessible tabs
  - Not responsible for other browsers or inaccessible tabs

- **Standalone tools**: Not responsible for other unrelated tools

**User Responsibility**: Users who abuse this (100 tabs, 100 instances) may face punishment.

## URL Generation Rules

You may generate clickable NationStates links that users could manually type, with restrictions:

✅ **Allowed:**
- URLs showing stats not reachable through normal clicking
- Any legitimate informational URLs

❌ **Prohibited:**
- URLs known to cause server load (DDoS)
- URLs that spam Regional Message Boards
- Deceptive URLs (e.g., "click to see puppies" → WA resignation link)

**Violation consequences**: Expect harsh punishment for abuse.

## Anti-Circumvention

You must NOT deliberately circumvent rate limits or throttling:

- ❌ Cycling requests across different IP addresses
- ❌ Switching between nations to bypass limits
- ❌ Any method to appear as different users

Applies to: nation creation, RMB suppression, all automated rate limits.

## Legal Distribution

It is ILLEGAL to distribute a tool that breaks game rules when used in its:
- Primary manner
- Default manner
- Intended manner

## API Recommendation

**Strongly prefer the NationStates API when possible:**

- ✅ Faster and more efficient
- ✅ Higher rate limits
- ✅ More bot-friendly
- ✅ Simpler rules
- ✅ More reliable
- ✅ Some actions ONLY legal via API

The API has its own rules (separate from this document).

## No Stability Guarantees

URLs and page markup can change without notice, except:
- Explicitly mentioned stable URLs (e.g., `page=blank`)
- API endpoints

## AI Agent Implementation Checklist

When creating a NationStates script, ensure:

1. ✅ Check if API endpoint exists first - use it if available
2. ✅ Add proper identification (User-Agent or URL parameters)
3. ✅ Classify all actions (prohibited/restricted/non-restricted)
4. ✅ Implement simultaneity for ALL restricted actions
5. ✅ Add userclick timestamp for manual requests
6. ✅ Respect 10 req/min rate limit for automatic requests
7. ✅ Never perform prohibited actions
8. ✅ Don't modify prohibited page items
9. ✅ Test with network analysis tools
10. ✅ Document primary/intended use to ensure legality

## Summary of Key Rules for AI Agents

```
IF API_endpoint_exists:
    USE API (not HTML site)
    
IF creating_HTML_script:
    ALWAYS identify_tool()
    
    IF action in PROHIBITED:
        NEVER do it
    
    IF action in RESTRICTED:
        REQUIRE manual_user_input()
        IMPLEMENT simultaneity_rule()
    
    IF action in NON_RESTRICTED and automatic:
        ENFORCE rate_limit(10_per_minute)
    
    NEVER modify_prohibited_pages()
    NEVER circumvent_rate_limits()
```

---

*For the most up-to-date rules and announcements, monitor official NationStates forums and documentation.*
