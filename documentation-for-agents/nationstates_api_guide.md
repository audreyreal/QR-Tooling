# NationStates API Guide for AI Agents

## Overview

The NationStates API provides a fast, reliable, and bot-friendly way to interact with NationStates programmatically. It is **strongly preferred** over HTML scraping for all use cases where an API endpoint exists.

**Key Benefits:**
- ✅ Faster than HTML scraping
- ✅ Easier on servers
- ✅ Guaranteed stable data format
- ✅ Only legal way to perform certain actions (telegrams, issues)
- ✅ Higher rate limits than HTML site

**Base URL:** `https://www.nationstates.net/cgi-bin/api.cgi`

## Critical Requirements

### 1. User-Agent (MANDATORY)

**Every API request MUST include an informative User-Agent** that allows contact if something goes wrong.

```bash
# Good examples:
User-Agent: MyNationStatesScript/1.0 (by:YourNation; contact@email.com)
User-Agent: RegionTracker (myregion.example.com; Nation:Testlandia)
User-Agent: https://mysite.com/nsstats (maintainer@example.com)
```

**Failure to set User-Agent → 403 Forbidden response**

### 2. Rate Limits

**API Rate Limit: 50 requests per 30 seconds**

The API uses a "flush bucket" system:
- First request starts a 30-second time window
- Maximum 50 requests in that window
- Exceeding limit → 429 "Too Many Requests" + lockout until window ends
- Repeated violations → 15+ minute lockouts

**Rate Limit Headers (Use These!):**

```
RateLimit-Policy: 50;w=30         # Policy description
RateLimit-Limit: 50               # Total requests available
RateLimit-Remaining: 42           # Requests left in current window
RateLimit-Reset: 18               # Seconds until window resets
Retry-After: 12                   # (When blocked) Seconds to wait
```

**Implementation Pattern:**

```python
# DO NOT hardcode rate limits - use headers instead
response = requests.get(url, headers={'User-Agent': 'MyScript/1.0'})

remaining = int(response.headers.get('RateLimit-Remaining', 50))
reset_time = int(response.headers.get('RateLimit-Reset', 30))

if remaining < 5:
    time.sleep(reset_time)
```

### 3. Additional Rate Limits: Telegrams API

When sending telegrams via API:

- **Recruitment TGs:** 1 per 180 seconds
- **Non-recruitment TGs:** 1 per 30 seconds

Failed attempts include `X-Retry-After` header with retry timing.

## Data Retrieval Strategies

### When to Use What

```
LARGE-SCALE DATA (thousands of nations/regions):
→ Use Daily Data Dumps

REAL-TIME INDIVIDUAL DATA (one nation/region):
→ Use API requests

HISTORICAL RMB / BULK REGIONAL DATA:
→ Use Daily Data Dumps + limited API calls

REAL-TIME HAPPENINGS STREAM:
→ Use Server-Sent Events (SSE)
```

### Daily Data Dumps

Updated once per day at ~22:30 PST. Do NOT download more frequently.

**Nations Dump (~40MB gzipped):**
```
https://www.nationstates.net/pages/nations.xml.gz
```

**Regions Dump (~7MB gzipped):**
```
https://www.nationstates.net/pages/regions.xml.gz
```

**Trading Cards Dump (per season, ~12MB gzipped):**
```
https://www.nationstates.net/pages/cardlist_S{season_number}.xml.gz
```

**Historical Archives:**
```
https://www.nationstates.net/pages/
```

**Advantages:**
- Complete dataset (all nations/regions)
- Single download
- No rate limit concerns

**Disadvantages:**
- Up to 24 hours old
- Limited shards (not all data available)
- Large file sizes

**Best Practice: Hybrid Approach**
1. Build baseline stats from daily dump
2. Use API only for real-time user-specific data

Example: To show a nation's population rank in their region:
- ❌ Wrong: API call for every nation in region (could be thousands)
- ✅ Right: Build region stats from dump, API call only for user's nation

## API Endpoints

### 1. Nation API

#### Public Shards (No Authentication)

**Standard (all common data):**
```
GET /cgi-bin/api.cgi?nation={name}
```

**Specific Shards (recommended - faster):**
```
GET /cgi-bin/api.cgi?nation={name}&q={shard1}+{shard2}+...
```

**Available Public Shards:**
```
admirable admirables animal animaltrait answered banner banners capital 
category census crime currency customleader customcapital customreligion 
dbid deaths demonym demonym2 demonym2plural dispatches dispatchlist 
endorsements factbooks factbooklist firstlogin flag founded foundedtime 
freedom fullname gavote gdp govt govtdesc govtpriority happenings income 
industrydesc influence influencenum lastactivity lastlogin leader 
legislation majorindustry motto name notable notables nstats policies 
poorest population publicsector rcensus region religion richest scvote 
sectors sensibilities tax tgcanrecruit tgcancampaign type wa wabadges 
wcensus zombie
```

**Important Shard Details:**

**census:** World Census data with optional parameters
```
# Today's featured scale
?nation=testlandia&q=census

# Specific scale(s)
?nation=testlandia&q=census;scale=65+66

# All scales
?nation=testlandia&q=census;scale=all

# Data modes (combinable with +)
;mode=score        # Raw value
;mode=rank         # World rank
;mode=rrank        # Region rank
;mode=prank        # World rank as percentage
;mode=prrank       # Region rank as percentage

# Historical data (scores only)
;mode=history;from=1609459200;to=1640995200
```

**Census Scale IDs:** Available at `/page=list_census` or in World Census page URLs

**WA Endorsements Count:** Use `census;scale=66;mode=score` or count `endorsements` shard entries

**banner vs banners:**
- `banner`: Single banner to display (primary or random eligible)
- `banners`: All eligible banners (primary first, then random order)
- Convert to image: `/images/banners/{code}.jpg`

**tgcanrecruit / tgcancampaign:**
```
# Basic check
?nation=testlandia&q=tgcanrecruit
# Returns: 1 (will receive) or 0 (blocked/Class nation)

# Region-specific check (recent TG from region)
?nation=testlandia&q=tgcanrecruit;from=the_pacific
```

#### Private Shards (Require Authentication)

**Available Private Shards:**
```
dossier issues issuesummary nextissue nextissuetime notices packs ping 
rdossier unread
```

**notices shard:**
```
# Default: New notices + notices < 48 hours old
?nation=testlandia&q=notices

# Older notices
?nation=testlandia&q=notices;from={unix_timestamp}
```

**ping shard:** Use to prevent nation deletion from inactivity (no other data needed)

**Authentication Required:** See [Authentication](#authentication) section below.

#### Private Commands (Actions)

Use `c={command}` instead of `q={shard}` to perform actions.

**Available Commands:**

**1. issue - Answer/Dismiss Issues**
```bash
# Answer issue
curl -H "X-Password: hunter2" -A "UserAgent" \
  "https://www.nationstates.net/cgi-bin/api.cgi" \
  --data "nation=testlandia&c=issue&issue=111&option=2"

# Dismiss issue (option=-1)
curl -H "X-Password: hunter2" -A "UserAgent" \
  "https://www.nationstates.net/cgi-bin/api.cgi" \
  --data "nation=testlandia&c=issue&issue=111&option=-1"
```

Returns XML with: `OK`, `ERROR`, `DESC`, `RANKINGS`, `UNLOCKS`, `RECLASSIFICATIONS`, `NEW_POLICIES`, `REMOVED_POLICIES`

**Note:** Option IDs start at 0. Fetch issue text with `issues` shard.

**2. giftcard - Gift Trading Card (BETA)**

**Requires two-step process:**

```bash
# Step 1: Prepare
curl -H "X-Password: hunter2" -A "UserAgent" \
  "https://www.nationstates.net/cgi-bin/api.cgi" \
  --data "nation=testlandia&c=giftcard&cardid=159058&season=1&to=frisbeeteria&mode=prepare"
# Returns: token and pin

# Step 2: Execute (use X-Pin and token from step 1)
curl -H "X-Pin: 1234567890" -A "UserAgent" \
  "https://www.nationstates.net/cgi-bin/api.cgi" \
  --data "nation=testlandia&c=giftcard&cardid=159058&season=1&to=frisbeeteria&mode=execute&token={token_from_step1}"
```

**3. junkcard - Junk Trading Card (BETA)**

Same two-step process as giftcard:
```bash
# Prepare
--data "nation=testlandia&c=junkcard&cardid=159058&season=1&mode=prepare"

# Execute
--data "nation=testlandia&c=junkcard&cardid=159058&season=1&mode=execute&token={token}"
```

**4. dispatch - Create/Edit/Remove Dispatch (BETA)**

```bash
# ADD dispatch
# Prepare:
--data "nation=testlandia&c=dispatch&dispatch=add&title=Test&text=Hello&category=1&subcategory=105&mode=prepare"
# Execute:
--data "nation=testlandia&c=dispatch&dispatch=add&title=Test&text=Hello&category=1&subcategory=105&mode=execute&token={token}"

# EDIT dispatch (requires dispatchid)
--data "nation=testlandia&c=dispatch&dispatch=edit&dispatchid=123456&title=Edited&text=New&category=1&subcategory=105&mode=prepare"

# REMOVE dispatch
--data "nation=testlandia&c=dispatch&dispatch=remove&dispatchid=123456&mode=prepare"
```

**5. rmbpost - Post to Regional Message Board (BETA)**

```bash
# Prepare
--data "nation=testlandia&c=rmbpost&region=testregionia&text=Hello&mode=prepare"

# Execute
--data "nation=testlandia&c=rmbpost&region=testregionia&text=Hello&mode=execute&token={token}"
```

### 2. Region API

**Standard:**
```
GET /cgi-bin/api.cgi?region={name}
```

**Shards:**
```
GET /cgi-bin/api.cgi?region={name}&q={shard1}+{shard2}+...
```

**Available Shards:**
```
banlist banner bannerby bannerurl census censusranks dbid delegate 
delegateauth delegatevotes dispatches embassies embassyrmb factbook flag 
founded foundedtime founder frontier gavote governor governortitle 
happenings history lastupdate lastmajorupdate lastminorupdate magnetism 
messages name nations numnations wanations numwanations officers poll 
power recruiters scvote tags wabadges zombie
```

**delegateauth / officers Authorities (Letter Codes):**
```
X: Executive
W: World Assembly
A: Appearance
B: Border Control
C: Communications
E: Embassies
P: Polls
S: Succession
```

**embassyrmb Return Values:**
```
0:   No embassy posting allowed
con: Delegates & Founders of embassy regions
off: Officers of embassy regions
com: Officers with Communications authority
all: All residents of embassy regions
```

**messages Shard (Regional Message Board):**
```
# Default: 10 most recent messages (oldest to newest)
?region=testland&q=messages

# Parameters (optional):
;limit={1-100}          # Number of messages (max 100)
;offset={number}        # Skip most recent N messages
;fromid={post_id}       # Start from specific post ID
```

**Message STATUS Codes:**
```
0: Regular post
1: Suppressed but viewable (includes SUPPRESSOR field with nation name)
2: Deleted by author (not viewable)
9: Suppressed by moderator (not viewable)
```

### 3. World API

**Format:**
```
GET /cgi-bin/api.cgi?q={shard1}+{shard2}+...
```

**Available Shards:**
```
banner census censusid censusdesc censusname censusranks censusscale 
censustitle dispatch dispatchlist faction factions featuredregion 
happenings lasteventid nations newnations newnationdetails numnations 
numregions poll regions regionsbytag tgqueue
```

**Important Shard Details:**

**banner:** Requires comma-separated banner IDs
```
?q=banner&banner=123,456,789
```

**census:** Same options as Nation census shard

**censusranks:** Optional start parameter
```
?q=censusranks;start=100
```

**dispatchlist:** Configure with optional parameters
```
;dispatchauthor={nation}                    # By author
;dispatchcategory={category}                # e.g., "Factbook"
;dispatchcategory={category}:{subcategory}  # e.g., "Factbook:Geography"
;dispatchsort={new|best}                    # Sort type (default: new)

# Combine:
?q=dispatchlist;dispatchcategory=Factbook:History;dispatchsort=best
```

**happenings:** Configure with optional parameters
```
# View types:
;view=nation.{name}                      # Single nation
;view=nation.{name1},{name2},...         # Multiple nations
;view=region.{name}                      # Single region
;view=region.{name1},{name2},...         # Multiple regions

# Filters (combinable with +):
;filter=law+change+dispatch+rmb+embassy+eject+admin+move+founding+cte+vote+resolution+member+endo

# Limits:
;limit={number}                          # Max results
;sinceid={event_id}                      # Events after this ID
;beforeid={event_id}                     # Events before this ID
;sincetime={timestamp}                   # Events after timestamp
;beforetime={timestamp}                  # Events before timestamp

# Example:
?q=happenings;view=region.the_pacific;filter=move+endo;limit=50;sinceid=123456
```

**⚠️ Happenings Delay:** 28-second delay between action and API visibility. Use `lasteventid` to see the latest available event ID.

**regionsbytag:** Filter regions by tags
```
# Up to 10 tags (comma-separated)
?q=regionsbytag;tags=Large,Game Player

# Exclude tags (prefix with -)
?q=regionsbytag;tags=Large,-Password

# Tag list: /page=list_tags or Tag Cloud
```

**faction/factions:** Only available during N-Day

### 4. World Assembly API

**Format:**
```
GET /cgi-bin/api.cgi?wa={council_id}&q={shard1}+{shard2}+...
```

**Council IDs:**
- `1` = General Assembly
- `2` = Security Council

**Available Shards:**
```
numnations numdelegates delegates members happenings proposals resolution 
voters votetrack dellog delvotes lastresolution
```

**Resolution-Specific Shards:**
```
# Current at-vote resolution
?wa=1&q=resolution

# Specific resolution by ID
?wa=1&id={resolution_id}&q=resolution

# Shards only available with current at-vote resolution:
voters votetrack dellog delvotes
```

### 5. Telegrams API

**Purpose:** Send automated telegrams legally (HTML telegram page use is prohibited for scripts)

**Requirements:**
1. Obtain API Client Key from moderators (via Help Request)
2. Create telegram template in-game sent to `tag:api`
3. Use TGID and Secret Key from template

**Client Key Request Info:**
- Purpose of script (recruitment, welcome messages, etc.)
- Region script will serve
- Nation responsible for script
- One key per region (shared among scripts/users)
- Shared key = shared rate limit

**Sending Process:**

```bash
# 1. Compose telegram in-game to "tag:api"
# 2. Note TGID and Secret Key from confirmation
# 3. Make API calls:

GET /cgi-bin/api.cgi?a=sendTG&client={Client_Key}&tgid={TGID}&key={Secret_Key}&to={nation_name}
```

**Rate Limits:**
- Recruitment: 1 per 180 seconds
- Non-recruitment: 1 per 30 seconds
- Rate limit applies to entire Client Key (shared across users)
- Failed requests return `X-Retry-After` header

**Security:**
- Never share Secret Key
- Find keys again in Sent Items → Delivery Reports
- Responsible for all usage of your keys

**%NATION% Macro:** Use in telegram text for personalization

### 6. Trading Cards API (BETA)

**Individual Cards:**
```
GET /cgi-bin/api.cgi?q=card+{shard1}+{shard2}+...;cardid={id};season={season}
```

**Shards:** `(none)` `info` `markets` `owners` `trades`

**trades shard parameters:**
```
;limit={number}           # Default: 50
;sincetime={timestamp}    # Trades after timestamp
;beforetime={timestamp}   # Trades before timestamp
```

**Nation's Deck:**
```
# By name
?q=cards+deck;nationname={name}

# By ID
?q=cards+deck;nationid={number}
```

**Deck Owner Info:**
```
?q=cards+info;nationname={name}
?q=cards+info;nationid={number}
```

**Asks and Bids:**
```
?q=cards+asksbids;nationname={name}
?q=cards+asksbids;nationid={number}
```

**Collections:**
```
# Nation's collections
?q=cards+collections;nationname={name}

# Specific collection
?q=cards+collection;collectionid={number}
```

**All Auctions:**
```
?q=cards+auctions
```

**All Trades:**
```
?q=cards+trades
# Same optional parameters as individual card trades shard
```

**See also:** Nation Private Commands for gifting/junking cards

### 7. Verification API

**Purpose:** Verify user owns a nation on third-party sites (without password)

**Basic Process:**

1. User visits `https://www.nationstates.net/page=verify_login`
2. User enters code displayed into your website
3. Your site makes API call:
```
GET /cgi-bin/api.cgi?a=verify&nation={name}&checksum={code}
```
4. Returns `1` if valid, `0` if invalid/logged out/doesn't exist

**Code Expiration:**
- Nation logs out
- Significant action (move region, endorse)
- Successfully verified

**Site-Specific Token (Recommended):**

Prevents code reuse across different third-party sites.

```
# 1. Generate unique token for nation (e.g., MD5 hash with private key)
# 2. User visits:
https://www.nationstates.net/page=verify_login?token={Your_Token}

# 3. Your API call includes token:
GET /cgi-bin/api.cgi?a=verify&nation={name}&checksum={code}&token={Your_Token}
```

**Combine with Shards:**
```
GET /cgi-bin/api.cgi?a=verify&nation={name}&checksum={code}&q={shard1}+{shard2}
# Returns verification result in <VERIFY>1</VERIFY> XML tags
```

### 8. Server-Sent Events (SSE) (BETA)

**Purpose:** Real-time happenings stream (no polling needed)

**Benefits:**
- Real-time updates
- No API rate limits
- Reduced server load

**Format:**
```
GET /api/{bucket1}+{bucket2}+...
```

**Available Buckets:**
```
law change dispatch rmb embassy eject admin move founding cte vote 
resolution member endo nation:{name} region:{name}
```

**Multiple buckets return events from ANY bucket (OR logic)**

**Event Format (JSON):**
```json
{
  "id": "unique_event_id",
  "time": "event_timestamp",
  "str": "Full happening text with nation/region names"
}
```

**Connection Limits:**
- **Per IP:** 5 concurrent connections
- **Global:** Unpublished (high enough for normal use)
- Exceeding limits → 429 status
- Circumventing limits → harsh punishment

**Error Messages:**
```
429: Too Many Requests: Connection limit exceeded for your IP. Please try again later.
429: Too Many Requests: The SSE server is full. Please try again later.
```

If you encounter global limit, notify NationStates (GHR or forum).

**Connection Management:**
- Properly close connections (may stay "open" longer than expected)
- Avoid reconnection loops

## Authentication

Required for Private Shards and Private Commands.

### Authentication Headers

Use one or more:

```
X-Pin: 1234567890                           # Session ID (fastest)
X-Password: hunter2                          # Nation password
X-Autologin: rjK,CEu9b6T5A45zkvHtA          # Encrypted password
```

### Requirements

- **HTTPS only** (not HTTP)
- Must include authentication header(s)

### Authentication Flow

```
┌─────────────────────────────────────────────┐
│ Request has valid X-Pin?                    │
├─────────────────────────────────────────────┤
│ YES → Success (fast path)                   │
│ NO  → Check X-Password/X-Autologin          │
│       ├─ Valid → Success                    │
│       │         Return new X-Pin            │
│       │         Return X-Autologin          │
│       └─ Invalid → 403 Forbidden            │
└─────────────────────────────────────────────┘
```

### Header Lifecycle

**X-Password:**
- Use: Initial authentication
- Security: Plaintext (avoid storing)
- Returns: `X-Autologin` and `X-Pin` in response

**X-Autologin:**
- Use: Avoid storing plaintext password
- Source: Returned after X-Password auth
- Lifetime: Until password changes
- Returns: `X-Pin` in response

**X-Pin:**
- Use: Quick multiple requests
- Source: Returned after X-Password or X-Autologin auth
- Lifetime: Until logout or 2 hours idle
- Speed: Skips heavy authentication checks

### Best Practices for Multiple Requests

**Problem:** Logging in cancels existing session (invalidates Pin)

**Scenarios:**
1. Script + manual browsing = they fight (silent reauthentication)
2. Multiple scripts without shared Pins = they invalidate each other
3. Too-frequent logins = 409 Conflict error

**Solution:**

```python
# 1. Initial auth with password
response = requests.get(
    url,
    headers={
        'X-Password': 'hunter2',
        'User-Agent': 'MyScript/1.0'
    }
)

# 2. Extract and store Pin
pin = response.headers.get('X-Pin')
autologin = response.headers.get('X-Autologin')  # Optional: store instead of password

# 3. Use Pin for subsequent requests
for i in range(10):
    response = requests.get(
        url,
        headers={
            'X-Pin': pin,
            'User-Agent': 'MyScript/1.0'
        }
    )
```

### Two-Step Private Commands

All Private Commands except `issue` require prepare → execute:

```bash
# Step 1: Prepare (use X-Password/X-Autologin)
curl -H "X-Password: hunter2" -A "UserAgent" \
  "https://www.nationstates.net/cgi-bin/api.cgi" \
  --data "nation=testlandia&c={command}&{params}&mode=prepare"
# Response includes: token, X-Pin

# Step 2: Execute (use X-Pin from step 1)
curl -H "X-Pin: {pin_from_step1}" -A "UserAgent" \
  "https://www.nationstates.net/cgi-bin/api.cgi" \
  --data "nation=testlandia&c={command}&{params}&mode=execute&token={token_from_step1}"
```

**Important:**
- Cannot reuse tokens (no duplicate actions)
- Must prepare each time before executing
- Quick succession → use X-Pin, not X-Password (avoid 409 errors)

## API Versioning

### Version Parameter

Request specific API version to prevent breakage:

```
# Specify version
?nation=testlandia&v=2

# With shards
?nation=testlandia&q=motto+animal&v=2
```

**Behavior:**
- Omit `v` parameter → most recent version
- Specify `v` → receive that version format (if supported)

**Support Policy:**
- Two most recent versions supported (e.g., if current is v6, then v5 and v6 work)
- Older versions may stop working without notice
- Unsupported versions may default to latest
- Each version typically current for 6-12 months

**Check current version:**
```
https://www.nationstates.net/cgi-bin/api.cgi
```

**Daily Dumps:**
- Always use current API version
- No way to get older version dumps
- Check version number in XML: `<NATIONS api_version="2">`
- Script should abort if version unexpected

## Terms of Use

### Required Practices

**1. Set User-Agent (MANDATORY)**
```
Must be informative and allow contact:
✅ URL of your site
✅ Email address
✅ Nation name + purpose

Failure to set → 403 Forbidden
```

**Check your User-Agent:**
```
https://www.nationstates.net/cgi-bin/api.cgi
```

**2. No Rate Limit Circumvention**

❌ ILLEGAL:
- Splitting requests across IPs to appear as different people
- Using puppet nations for multiple Telegram API keys
- Any method to send faster than allowed

**3. Be Transparent**

❌ ILLEGAL:
- Spoofing IP addresses
- Misleading User-Agent
- False pretenses for API Client Key

### Allowed Behaviors

✅ Use API however you like (invalid requests simply denied)
✅ No penalty for accidentally exceeding rate limits (just blocked temporarily)
✅ Combine with Daily Dumps for efficiency

### Copyright and Scraping

**For Large-Scale Data:**
- ✅ Use Daily Data Dumps (once per 24 hours)
- ❌ Do NOT flood API for thousands of nations
- ❌ Do NOT download dumps more frequently than daily

**For Historical Data (not in dumps):**
- Use rate well below maximum (e.g., 1 request/second)
- Respect copyright

**Wrong Example:**
```python
# DON'T: Fetch every nation in large region via API
for nation in region_nations:  # Could be 1000+
    data = api.get_nation(nation)  # Rate limit exceeded!
```

**Right Example:**
```python
# DO: Use daily dump for region-wide stats
region_stats = build_from_daily_dump()
# Then API only for current user
user_data = api.get_nation(current_user)
```

## AI Agent Implementation Guide

### Request Construction Pattern

```python
import requests
import time

class NationStatesAPI:
    BASE_URL = "https://www.nationstates.net/cgi-bin/api.cgi"
    
    def __init__(self, user_agent):
        self.user_agent = user_agent
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': user_agent})
        self.last_request_time = 0
        self.min_interval = 0.6  # 600ms between requests
    
    def _rate_limit(self, response):
        """Use headers for intelligent rate limiting"""
        remaining = int(response.headers.get('RateLimit-Remaining', 50))
        reset = int(response.headers.get('RateLimit-Reset', 30))
        
        if remaining < 5:
            time.sleep(reset)
        else:
            # Ensure minimum interval between requests
            elapsed = time.time() - self.last_request_time
            if elapsed < self.min_interval:
                time.sleep(self.min_interval - elapsed)
        
        self.last_request_time = time.time()
    
    def get_nation(self, nation, shards=None, auth=None):
        """Fetch nation data"""
        params = {'nation': nation}
        if shards:
            params['q'] = '+'.join(shards)
        
        headers = {}
        if auth:
            if 'pin' in auth:
                headers['X-Pin'] = auth['pin']
            elif 'password' in auth:
                headers['X-Password'] = auth['password']
            elif 'autologin' in auth:
                headers['X-Autologin'] = auth['autologin']
        
        response = self.session.get(self.BASE_URL, params=params, headers=headers)
        self._rate_limit(response)
        
        # Store new pin/autologin if provided
        if 'X-Pin' in response.headers:
            auth['pin'] = response.headers['X-Pin']
        if 'X-Autologin' in response.headers:
            auth['autologin'] = response.headers['X-Autologin']
        
        return response
```

### Common Patterns

**1. Get Public Nation Data**
```python
api = NationStatesAPI('MyScript/1.0 (myemail@example.com)')
response = api.get_nation('testlandia', shards=['motto', 'animal', 'flag'])
```

**2. Authenticated Private Data**
```python
auth = {'password': 'hunter2'}
response = api.get_nation('testlandia', shards=['issues', 'notices'], auth=auth)
# auth dict now contains 'pin' and 'autologin' for future use
```

**3. Answer Issue**
```python
data = {
    'nation': 'testlandia',
    'c': 'issue',
    'issue': '111',
    'option': '2'
}
response = requests.post(
    api.BASE_URL,
    data=data,
    headers={'X-Password': 'hunter2', 'User-Agent': api.user_agent}
)
```

**4. Two-Step Command (Gift Card)**
```python
# Prepare
prepare_data = {
    'nation': 'testlandia',
    'c': 'giftcard',
    'cardid': '159058',
    'season': '1',
    'to': 'frisbeeteria',
    'mode': 'prepare'
}
response1 = requests.post(api.BASE_URL, data=prepare_data, 
                         headers={'X-Password': 'hunter2', 'User-Agent': api.user_agent})
token = parse_token(response1.text)
pin = response1.headers['X-Pin']

# Execute
execute_data = prepare_data.copy()
execute_data.update({'mode': 'execute', 'token': token})
response2 = requests.post(api.BASE_URL, data=execute_data,
                         headers={'X-Pin': pin, 'User-Agent': api.user_agent})
```

**5. SSE Stream**
```python
import requests

sse_url = "https://www.nationstates.net/api/move+endo+cte"
headers = {'User-Agent': 'MyScript/1.0'}

response = requests.get(sse_url, headers=headers, stream=True)
for line in response.iter_lines():
    if line.startswith(b'data: '):
        event_data = json.loads(line[6:])
        process_event(event_data)
```

### Decision Tree for AI Agents

```
┌─────────────────────────────────────────────────────────────┐
│ Does task involve NationStates data?                        │
└─────────────┬───────────────────────────────────────────────┘
              │
              ├─ Need 1000+ nations/regions?
              │  └─ Use Daily Data Dumps
              │
              ├─ Need real-time individual data?
              │  └─ Use API (check rate limits)
              │
              ├─ Need real-time stream?
              │  └─ Use SSE
              │
              ├─ Sending telegrams?
              │  ├─ Get API Client Key from mods
              │  └─ Use Telegrams API
              │
              ├─ Performing actions (issues, cards, dispatches)?
              │  ├─ Authenticate (X-Pin for multiple requests)
              │  └─ Use Private Commands
              │
              └─ Third-party verification?
                 └─ Use Verification API
```

### Critical Checklist

Before deploying NationStates API code:

- ✅ User-Agent is informative with contact info
- ✅ Using rate limit headers (not hardcoded values)
- ✅ Respecting 50 req/30sec limit
- ✅ For 1000+ nations: using Daily Dumps, not API
- ✅ For telegrams: have API Client Key
- ✅ For private data: proper authentication (X-Pin for multiple requests)
- ✅ For two-step commands: prepare → execute pattern
- ✅ HTTPS (not HTTP) for authenticated requests
- ✅ Not circumventing rate limits (no IP cycling, no puppet abuse)
- ✅ Handling 429 responses (check Retry-After header)
- ✅ Handling 409 Conflict (too-frequent logins)
- ✅ API version pinning (if stability critical)

### Common Errors and Solutions

**403 Forbidden:**
- Missing or invalid User-Agent
- Solution: Set informative User-Agent header

**429 Too Many Requests:**
- Exceeded rate limit
- Solution: Check Retry-After header, wait specified time
- Prevention: Use RateLimit-Remaining/Reset headers

**409 Conflict:**
- Login attempted too soon after previous login
- Solution: Use X-Pin for subsequent requests, not X-Password

**SSE 429:**
- Too many concurrent SSE connections
- Solution: Limit to 5 per IP, properly close connections

**Empty/Unexpected Response:**
- Wrong API version format changed
- Solution: Pin API version with `&v={number}`

## Quick Reference

### Essential URLs

```
API Base:           https://www.nationstates.net/cgi-bin/api.cgi
Nations Dump:       https://www.nationstates.net/pages/nations.xml.gz
Regions Dump:       https://www.nationstates.net/pages/regions.xml.gz
Cards Dump:         https://www.nationstates.net/pages/cardlist_S{season}.xml.gz
SSE Base:           https://www.nationstates.net/api/{buckets}
Verification:       https://www.nationstates.net/page=verify_login
Census IDs:         https://www.nationstates.net/page=list_census
Tag List:           https://www.nationstates.net/page=list_tags
```

### Essential Headers

```
User-Agent:         REQUIRED - your contact info
X-Password:         Nation password (authentication)
X-Autologin:        Encrypted password (returned by server)
X-Pin:              Session ID (returned by server, fastest auth)
RateLimit-Limit:    Total requests available (use this, don't hardcode)
RateLimit-Remaining: Requests left in window
RateLimit-Reset:    Seconds until window resets
Retry-After:        Seconds to wait when blocked
```

### Rate Limits Summary

```
API Requests:       50 per 30 seconds
Recruitment TGs:    1 per 180 seconds
Non-recruitment TGs: 1 per 30 seconds
SSE Connections:    5 concurrent per IP
Daily Dumps:        Once per 24 hours
```

### Authentication Quick Guide

```
First Request:      X-Password
→ Receive:          X-Pin, X-Autologin

Subsequent:         X-Pin (fastest)
OR:                 X-Autologin (no plaintext password)

Multiple Commands:  X-Password/X-Autologin → get Pin
                   Then X-Pin for rest

Never:             X-Password for rapid succession (409 error)
```

---

**Documentation Version:** Based on API as of February 2026

**For Updates:** Monitor official NationStates technical forums and API documentation

**Support:** Post in Technical Forum or file GHR (Getting Help Request)

**BETA Features:** Subject to change without warning:
- Server-Sent Events (SSE)
- Trading Cards API
- Private Commands (giftcard, junkcard, dispatch, rmbpost)
